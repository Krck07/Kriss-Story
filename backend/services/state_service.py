"""State Service - Hybrid memory system (structured world state + narrative memory)."""

import json
import logging
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID, uuid4

import chromadb
from chromadb.config import Settings as ChromaSettings

from backend.config import get_chromadb_path, get_data_dir, get_settings
from backend.models.story import (
    EntityType, RelationType, MemoryType, WorldEntity,
    Relationship, NarrativeMemory, MemoryMetadata, Scene
)

logger = logging.getLogger(__name__)


class SQLiteStore:
    """SQLite storage for structured world state."""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Initialize database schema."""
        with self._get_conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS entities (
                    id TEXT PRIMARY KEY,
                    story_id TEXT NOT NULL,
                    type TEXT NOT NULL,
                    name TEXT NOT NULL,
                    aliases TEXT DEFAULT '[]',
                    properties TEXT DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    source TEXT DEFAULT 'ai_generated'
                );

                CREATE TABLE IF NOT EXISTS relationships (
                    id TEXT PRIMARY KEY,
                    story_id TEXT NOT NULL,
                    source_id TEXT NOT NULL,
                    target_id TEXT NOT NULL,
                    type TEXT NOT NULL,
                    properties TEXT DEFAULT '{}',
                    confidence REAL DEFAULT 1.0,
                    established_at TEXT NOT NULL,
                    FOREIGN KEY (source_id) REFERENCES entities(id),
                    FOREIGN KEY (target_id) REFERENCES entities(id)
                );

                CREATE TABLE IF NOT EXISTS scenes (
                    id TEXT PRIMARY KEY,
                    location_id TEXT,
                    characters_present TEXT DEFAULT '[]',
                    description TEXT,
                    atmosphere TEXT,
                    time_of_day TEXT,
                    weather TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    story_id TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    ended_at TEXT,
                    turn_count INTEGER DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS turns (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    turn_number INTEGER NOT NULL,
                    player_input TEXT NOT NULL,
                    llm_response TEXT NOT NULL,
                    images_generated TEXT DEFAULT '[]',
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY (session_id) REFERENCES sessions(id),
                    UNIQUE(session_id, turn_number)
                );

                CREATE INDEX IF NOT EXISTS idx_entities_type ON entities(type);
                CREATE INDEX IF NOT EXISTS idx_entities_name ON entities(name);
                CREATE INDEX IF NOT EXISTS idx_entities_story ON entities(story_id);
                CREATE INDEX IF NOT EXISTS idx_relationships_source ON relationships(source_id);
                CREATE INDEX IF NOT EXISTS idx_relationships_target ON relationships(target_id);
                CREATE INDEX IF NOT EXISTS idx_relationships_story ON relationships(story_id);
                CREATE INDEX IF NOT EXISTS idx_turns_session ON turns(session_id);
            """)

    @contextmanager
    def _get_conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    # Entity operations
    def create_entity(self, entity: WorldEntity, story_id: str = "") -> WorldEntity:
        with self._get_conn() as conn:
            conn.execute("""
                INSERT INTO entities (id, story_id, type, name, aliases, properties, created_at, updated_at, source)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                str(entity.id), story_id, entity.type.value, entity.name,
                json.dumps(entity.aliases), json.dumps(entity.properties),
                entity.created_at.isoformat(), entity.updated_at.isoformat(),
                entity.source
            ))
            # Store relationships using the same connection
            for rel in entity.relationships:
                self._create_relationship_in_conn(conn, rel, story_id)
        return entity

    def _create_relationship_in_conn(self, conn: sqlite3.Connection, rel: Relationship, story_id: str = "") -> Relationship:
        """Create a relationship using an existing connection (for transaction atomicity)."""
        rel_id = uuid4()
        conn.execute("""
            INSERT INTO relationships (id, story_id, source_id, target_id, type, properties, confidence, established_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            str(rel_id), story_id, str(rel.source_id), str(rel.target_id),
            rel.type.value, json.dumps(rel.properties),
            rel.confidence, rel.established_at.isoformat()
        ))
        return rel

    def get_entity(self, entity_id: UUID, story_id: str = "") -> Optional[WorldEntity]:
        with self._get_conn() as conn:
            if story_id:
                row = conn.execute("SELECT * FROM entities WHERE id = ? AND story_id = ?", (str(entity_id), story_id)).fetchone()
            else:
                row = conn.execute("SELECT * FROM entities WHERE id = ?", (str(entity_id),)).fetchone()
            if not row:
                return None
            return self._row_to_entity(row)

    def update_entity(self, entity: WorldEntity) -> WorldEntity:
        entity.updated_at = datetime.utcnow()
        with self._get_conn() as conn:
            conn.execute("""
                UPDATE entities SET type=?, name=?, aliases=?, properties=?, updated_at=?, source=?
                WHERE id=?
            """, (
                entity.type.value, entity.name, json.dumps(entity.aliases),
                json.dumps(entity.properties), entity.updated_at.isoformat(),
                entity.source, str(entity.id)
            ))
        return entity

    def delete_entity(self, entity_id: UUID, story_id: str = "") -> bool:
        with self._get_conn() as conn:
            # Delete relationships first
            if story_id:
                conn.execute("DELETE FROM relationships WHERE (source_id = ? OR target_id = ?) AND story_id = ?", (str(entity_id), str(entity_id), story_id))
                cursor = conn.execute("DELETE FROM entities WHERE id = ? AND story_id = ?", (str(entity_id), story_id))
            else:
                conn.execute("DELETE FROM relationships WHERE source_id = ? OR target_id = ?", (str(entity_id), str(entity_id)))
                cursor = conn.execute("DELETE FROM entities WHERE id = ?", (str(entity_id),))
            return cursor.rowcount > 0

    def list_entities(self, entity_type: Optional[EntityType] = None, limit: int = 100, story_id: str = "") -> List[WorldEntity]:
        with self._get_conn() as conn:
            if story_id:
                if entity_type:
                    rows = conn.execute(
                        "SELECT * FROM entities WHERE type = ? AND story_id = ? ORDER BY updated_at DESC LIMIT ?",
                        (entity_type.value, story_id, limit)
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT * FROM entities WHERE story_id = ? ORDER BY updated_at DESC LIMIT ?", (story_id, limit)
                    ).fetchall()
            else:
                if entity_type:
                    rows = conn.execute(
                        "SELECT * FROM entities WHERE type = ? ORDER BY updated_at DESC LIMIT ?",
                        (entity_type.value, limit)
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT * FROM entities ORDER BY updated_at DESC LIMIT ?", (limit,)
                    ).fetchall()
            return [self._row_to_entity(row) for row in rows]

    def search_entities(self, query: str, entity_type: Optional[EntityType] = None, limit: int = 20, story_id: str = "") -> List[WorldEntity]:
        with self._get_conn() as conn:
            sql = "SELECT * FROM entities WHERE (name LIKE ? OR aliases LIKE ?)"
            params = [f"%{query}%", f"%{query}%"]
            if story_id:
                sql += " AND story_id = ?"
                params.append(story_id)
            if entity_type:
                sql += " AND type = ?"
                params.append(entity_type.value)
            sql += " ORDER BY updated_at DESC LIMIT ?"
            params.append(limit)
            rows = conn.execute(sql, params).fetchall()
            return [self._row_to_entity(row) for row in rows]

    def get_entities_at_location(self, location_id: UUID, story_id: str = "") -> List[WorldEntity]:
        """Get all entities located in a location."""
        with self._get_conn() as conn:
            if story_id:
                rows = conn.execute("""
                    SELECT e.* FROM entities e
                    JOIN relationships r ON e.id = r.source_id
                    WHERE r.target_id = ? AND r.type = ? AND e.story_id = ? AND r.story_id = ?
                """, (str(location_id), RelationType.LOCATED_IN.value, story_id, story_id)).fetchall()
            else:
                rows = conn.execute("""
                    SELECT e.* FROM entities e
                    JOIN relationships r ON e.id = r.source_id
                    WHERE r.target_id = ? AND r.type = ?
                """, (str(location_id), RelationType.LOCATED_IN.value)).fetchall()
            return [self._row_to_entity(row) for row in rows]

    def _row_to_entity(self, row: sqlite3.Row) -> WorldEntity:
        entity = WorldEntity(
            id=UUID(row["id"]),
            type=EntityType(row["type"]),
            name=row["name"],
            aliases=json.loads(row["aliases"]),
            properties=json.loads(row["properties"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
            source=row["source"]
        )
        # Load relationships
        story_id = row["story_id"] if "story_id" in row.keys() else ""
        with self._get_conn() as conn:
            if story_id:
                rel_rows = conn.execute(
                    "SELECT * FROM relationships WHERE (source_id = ? OR target_id = ?) AND story_id = ?",
                    (str(entity.id), str(entity.id), story_id)
                ).fetchall()
            else:
                rel_rows = conn.execute(
                    "SELECT * FROM relationships WHERE source_id = ? OR target_id = ?",
                    (str(entity.id), str(entity.id))
                ).fetchall()
            for rel_row in rel_rows:
                entity.relationships.append(self._row_to_relationship(rel_row))
        return entity

    # Relationship operations
    def create_relationship(self, rel: Relationship, story_id: str = "") -> Relationship:
        """Create a relationship in its own transaction."""
        with self._get_conn() as conn:
            return self._create_relationship_in_conn(conn, rel, story_id)

    def get_relationships(self, entity_id: UUID, story_id: str = "") -> List[Relationship]:
        with self._get_conn() as conn:
            if story_id:
                rows = conn.execute(
                    "SELECT * FROM relationships WHERE (source_id = ? OR target_id = ?) AND story_id = ?",
                    (str(entity_id), str(entity_id), story_id)
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM relationships WHERE source_id = ? OR target_id = ?",
                    (str(entity_id), str(entity_id))
                ).fetchall()
            return [self._row_to_relationship(row) for row in rows]

    def _row_to_relationship(self, row: sqlite3.Row) -> Relationship:
        return Relationship(
            source_id=UUID(row["source_id"]),
            target_id=UUID(row["target_id"]),
            type=RelationType(row["type"]),
            properties=json.loads(row["properties"]),
            confidence=row["confidence"],
            established_at=datetime.fromisoformat(row["established_at"])
        )

    # Scene operations
    def save_scene(self, scene: Scene) -> Scene:
        with self._get_conn() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO scenes (id, location_id, characters_present, description, atmosphere, time_of_day, weather, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                str(scene.id),
                str(scene.location_id) if scene.location_id else None,
                json.dumps([str(c) for c in scene.characters_present]),
                scene.description, scene.atmosphere,
                scene.time_of_day, scene.weather,
                datetime.utcnow().isoformat()
            ))
        return scene

    def get_scene(self, scene_id: UUID) -> Optional[Scene]:
        with self._get_conn() as conn:
            row = conn.execute("SELECT * FROM scenes WHERE id = ?", (str(scene_id),)).fetchone()
            if not row:
                return None
            return Scene(
                id=UUID(row["id"]),
                location_id=UUID(row["location_id"]) if row["location_id"] else None,
                characters_present=[UUID(c) for c in json.loads(row["characters_present"])],
                description=row["description"],
                atmosphere=row["atmosphere"],
                time_of_day=row["time_of_day"],
                weather=row["weather"]
            )

    # Session/Turn operations
    def create_session(self, story_id: str) -> str:
        session_id = str(uuid4())
        with self._get_conn() as conn:
            conn.execute("""
                INSERT INTO sessions (id, story_id, started_at, turn_count)
                VALUES (?, ?, ?, 0)
            """, (session_id, story_id, datetime.utcnow().isoformat()))
        return session_id

    def get_session(self, session_id: str, story_id: str = "") -> Optional[Dict]:
        """Get session by ID, optionally verifying story ownership."""
        with self._get_conn() as conn:
            if story_id:
                row = conn.execute("SELECT * FROM sessions WHERE id = ? AND story_id = ?", (session_id, story_id)).fetchone()
            else:
                row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
            if not row:
                return None
            return dict(row)

    def save_turn(self, session_id: str, player_input: str, llm_response: Dict, images: List[str]) -> tuple[str, int]:
        """Save a turn, atomically allocating the next turn number."""
        turn_id = str(uuid4())
        with self._get_conn() as conn:
            # Atomically get and increment turn count
            cursor = conn.execute("SELECT turn_count FROM sessions WHERE id = ?", (session_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError(f"Session not found: {session_id}")
            turn_number = row["turn_count"] + 1
            
            conn.execute("""
                INSERT INTO turns (id, session_id, turn_number, player_input, llm_response, images_generated, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (turn_id, session_id, turn_number, player_input, json.dumps(llm_response), json.dumps(images), datetime.utcnow().isoformat()))
            conn.execute("UPDATE sessions SET turn_count = ? WHERE id = ?", (turn_number, session_id))
        return turn_id, turn_number

    def get_turns(self, session_id: str, limit: int = 50) -> List[Dict]:
        with self._get_conn() as conn:
            rows = conn.execute("""
                SELECT * FROM turns WHERE session_id = ? ORDER BY turn_number DESC LIMIT ?
            """, (session_id, limit)).fetchall()
            turns = []
            for row in rows:
                turn = dict(row)
                # Parse JSON fields
                turn["llm_response"] = json.loads(turn["llm_response"])
                turn["images_generated"] = json.loads(turn["images_generated"])
                turns.append(turn)
            return turns


class VectorStore:
    """ChromaDB vector store for narrative memory."""

    def __init__(self, persist_path: Path, embedding_model: str = "nomic-embed-text"):
        self.persist_path = persist_path
        self.embedding_model = embedding_model
        self.client = chromadb.PersistentClient(
            path=str(persist_path),
            settings=ChromaSettings(anonymized_telemetry=False)
        )
        self._collections: Dict[str, chromadb.Collection] = {}

    def _get_collection(self, story_id: str) -> chromadb.Collection:
        """Get or create collection for a story."""
        if story_id not in self._collections:
            self._collections[story_id] = self.client.get_or_create_collection(
                name=f"story_{story_id}_memory",
                metadata={"hnsw:space": "cosine"}
            )
        return self._collections[story_id]

    def add_memory(self, story_id: str, memory: NarrativeMemory) -> str:
        """Add a memory to the vector store."""
        collection = self._get_collection(story_id)

        # Use the text for embedding (ChromaDB will embed automatically if we don't provide embeddings)
        # For now, we'll store without embeddings and let ChromaDB handle it
        # In production, you'd use an embedding function
        collection.add(
            ids=[str(memory.id)],
            documents=[memory.text],
            metadatas=[{
                "session_id": memory.metadata.session_id,
                "scene_id": str(memory.metadata.scene_id) if memory.metadata.scene_id else "",
                "characters_present": json.dumps([str(c) for c in memory.metadata.characters_present]),
                "location_id": str(memory.metadata.location_id) if memory.metadata.location_id else "",
                "timestamp": memory.metadata.timestamp.isoformat(),
                "type": memory.metadata.type.value,
                "importance": memory.metadata.importance,
                "tags": json.dumps(memory.metadata.tags),
            }]
        )
        return str(memory.id)

    def recall(
        self,
        story_id: str,
        query: str,
        k: int = 5,
        filters: Optional[Dict] = None,
        importance_threshold: float = 0.0
    ) -> List[NarrativeMemory]:
        """Semantic search for relevant memories."""
        collection = self._get_collection(story_id)

        where = {}
        if filters:
            where.update(filters)
        if importance_threshold > 0:
            where["importance"] = {"$gte": importance_threshold}

        results = collection.query(
            query_texts=[query],
            n_results=k,
            where=where if where else None,
        )

        memories = []
        if results["ids"] and results["ids"][0]:
            for i, mem_id in enumerate(results["ids"][0]):
                meta = results["metadatas"][0][i]
                memories.append(NarrativeMemory(
                    id=UUID(mem_id),
                    text=results["documents"][0][i],
                    metadata=MemoryMetadata(
                        session_id=meta["session_id"],
                        scene_id=UUID(meta["scene_id"]) if meta["scene_id"] else None,
                        characters_present=[UUID(c) for c in json.loads(meta["characters_present"])] if meta["characters_present"] else [],
                        location_id=UUID(meta["location_id"]) if meta["location_id"] else None,
                        timestamp=datetime.fromisoformat(meta["timestamp"]),
                        type=MemoryType(meta["type"]),
                        importance=meta["importance"],
                        tags=json.loads(meta["tags"]),
                    )
                ))
        return memories

    def get_recent(self, story_id: str, n: int = 10) -> List[NarrativeMemory]:
        """Get most recent memories (by timestamp)."""
        collection = self._get_collection(story_id)
        # Fetch more than needed since ChromaDB doesn't guarantee order
        # Use a reasonable multiplier to ensure we get the most recent n
        fetch_limit = max(n * 3, 50)
        results = collection.get(
            limit=fetch_limit,
            include=["documents", "metadatas"],
        )
        memories = []
        if results["ids"]:
            for i, mem_id in enumerate(results["ids"]):
                meta = results["metadatas"][i]
                memories.append(NarrativeMemory(
                    id=UUID(mem_id),
                    text=results["documents"][i],
                    metadata=MemoryMetadata(
                        session_id=meta["session_id"],
                        scene_id=UUID(meta["scene_id"]) if meta["scene_id"] else None,
                        characters_present=[UUID(c) for c in json.loads(meta["characters_present"])] if meta["characters_present"] else [],
                        location_id=UUID(meta["location_id"]) if meta["location_id"] else None,
                        timestamp=datetime.fromisoformat(meta["timestamp"]),
                        type=MemoryType(meta["type"]),
                        importance=meta["importance"],
                        tags=json.loads(meta["tags"]),
                    )
                ))
        # Sort by timestamp descending and take top n
        memories.sort(key=lambda m: m.metadata.timestamp, reverse=True)
        return memories[:n]

    def get_summary_context(self, story_id: str, max_tokens: int = 2000) -> str:
        """Get a summary of recent important memories for context."""
        memories = self.get_recent(story_id, n=20)
        # Filter by importance and take most relevant
        important = [m for m in memories if m.metadata.importance > 0.5]
        recent = [m for m in memories if m.metadata.importance <= 0.5]

        # Build context string
        parts = []
        token_count = 0

        for mem in important + recent:
            text = f"[{mem.metadata.type.value}] {mem.text}"
            est_tokens = len(text) // 4
            if token_count + est_tokens > max_tokens:
                break
            parts.append(text)
            token_count += est_tokens

        return "\n\n".join(reversed(parts))  # Chronological order


class StateService:
    """Main state service combining structured and narrative memory."""

    def __init__(self):
        self.settings = get_settings()
        self.data_dir = get_data_dir()
        self.db_path = self.data_dir / "stories.db"
        self.sqlite = SQLiteStore(self.db_path)
        self.vector = VectorStore(get_chromadb_path(), self.settings.memory.embedding_model)

    def get_sqlite(self) -> SQLiteStore:
        return self.sqlite

    def get_vector(self) -> VectorStore:
        return self.vector

    # High-level operations
    def create_story_world(self, story_id: str, entities: List[WorldEntity]) -> List[WorldEntity]:
        """Initialize world state from wizard."""
        created = []
        for entity in entities:
            created.append(self.sqlite.create_entity(entity, story_id))
        return created

    def apply_world_updates(self, story_id: str, updates: List) -> List[WorldEntity]:
        """Apply world updates from LLM response."""
        updated = []
        for update in updates:
            # Handle both Pydantic WorldUpdate models and plain dicts
            if hasattr(update, 'type'):
                utype = update.type
                data = update.data if hasattr(update, 'data') else {}
            else:
                utype = update.get("type")
                data = update.get("data", {})

            if utype == "entity_create":
                entity = WorldEntity(**data)
                self.sqlite.create_entity(entity, story_id)
                updated.append(entity)

            elif utype == "entity_update":
                entity_id = UUID(data.get("id"))
                entity = self.sqlite.get_entity(entity_id, story_id)
                if entity:
                    for key, value in data.items():
                        if key != "id" and hasattr(entity, key):
                            setattr(entity, key, value)
                    self.sqlite.update_entity(entity)
                    updated.append(entity)

            elif utype == "entity_delete":
                entity_id = UUID(data.get("id"))
                self.sqlite.delete_entity(entity_id, story_id)

            elif utype == "relationship_create":
                rel = Relationship(**data)
                self.sqlite.create_relationship(rel, story_id)

            elif utype == "relationship_update":
                # Not yet implemented
                pass

            elif utype == "relationship_delete":
                # Not yet implemented
                pass

            elif utype == "fact_establish":
                # Store as a concept entity
                entity = WorldEntity(
                    type=EntityType.CONCEPT,
                    name=data.get("fact", "Unknown Fact"),
                    properties={"fact": data.get("fact"), "confidence": data.get("confidence", 1.0)},
                    source="ai_generated"
                )
                self.sqlite.create_entity(entity, story_id)
                updated.append(entity)

            elif utype == "fact_retract":
                # Not yet implemented
                pass

        return updated

    def store_turn_memory(
        self,
        story_id: str,
        session_id: str,
        turn_number: int,
        player_input: str,
        llm_response: Dict,
        scene: Optional[Scene] = None
    ) -> List[NarrativeMemory]:
        """Store turn data in narrative memory."""
        memories = []

        # Store player input
        memories.append(NarrativeMemory(
            text=f"Player: {player_input}",
            metadata=MemoryMetadata(
                session_id=session_id,
                scene_id=scene.id if scene else None,
                characters_present=scene.characters_present if scene else [],
                location_id=scene.location_id if scene else None,
                type=MemoryType.CHOICE,
                importance=0.7,
                tags=["player_input", f"turn_{turn_number}"]
            )
        ))

        # Store narration
        if llm_response.get("narration"):
            memories.append(NarrativeMemory(
                text=llm_response["narration"],
                metadata=MemoryMetadata(
                    session_id=session_id,
                    scene_id=scene.id if scene else None,
                    characters_present=scene.characters_present if scene else [],
                    location_id=scene.location_id if scene else None,
                    type=MemoryType.NARRATION,
                    importance=0.8,
                    tags=["narration", f"turn_{turn_number}"]
                )
            ))

        # Store dialogue
        for line in llm_response.get("dialogue", []):
            memories.append(NarrativeMemory(
                text=f"{line.get('speaker', 'Unknown')}: {line.get('text', '')}",
                metadata=MemoryMetadata(
                    session_id=session_id,
                    scene_id=scene.id if scene else None,
                    characters_present=scene.characters_present if scene else [],
                    location_id=scene.location_id if scene else None,
                    type=MemoryType.DIALOGUE,
                    importance=0.6,
                    tags=["dialogue", f"turn_{turn_number}", line.get('speaker', '').lower()]
                )
            ))

        # Store choices
        for choice in llm_response.get("choices", []):
            memories.append(NarrativeMemory(
                text=f"Choice: {choice.get('text', '')}",
                metadata=MemoryMetadata(
                    session_id=session_id,
                    scene_id=scene.id if scene else None,
                    characters_present=scene.characters_present if scene else [],
                    location_id=scene.location_id if scene else None,
                    type=MemoryType.CHOICE,
                    importance=0.5,
                    tags=["choice", f"turn_{turn_number}"]
                )
            ))

        # Add to vector store
        for mem in memories:
            self.vector.add_memory(story_id, mem)

        return memories

    def get_context_for_llm(
        self,
        story_id: str,
        session_id: str,
        current_scene: Scene,
        player_input: str,
        max_tokens: int = 4000
    ) -> Dict[str, Any]:
        """Assemble context for LLM from both memory systems."""
        context = {
            "world_summary": "",
            "relevant_entities": [],
            "narrative_memory": "",
            "recent_turns": [],
        }

        # 1. Get relevant entities for current scene
        if current_scene.location_id:
            location_entities = self.sqlite.get_entities_at_location(current_scene.location_id, story_id)
            context["relevant_entities"].extend(location_entities)

        # Add characters present
        for char_id in current_scene.characters_present:
            entity = self.sqlite.get_entity(char_id, story_id)
            if entity:
                context["relevant_entities"].append(entity)

        # 2. Build world summary
        entity_summaries = []
        for entity in context["relevant_entities"][:10]:  # Limit
            rels = entity.relationships[:5]
            rel_str = ", ".join([f"{r.type.value} {r.target_id}" for r in rels])
            entity_summaries.append(f"- {entity.name} ({entity.type.value}): {entity.properties.get('description', '')}. Relations: {rel_str}")
        context["world_summary"] = "\n".join(entity_summaries)

        # 3. Get narrative memory
        # Semantic recall based on player input
        recalled = self.vector.recall(
            story_id,
            player_input,
            k=self.settings.memory.max_memories_per_recall,
            importance_threshold=self.settings.memory.importance_threshold
        )
        # Also get recent
        recent = self.vector.get_recent(story_id, n=5)

        # Combine and deduplicate
        all_memories = recalled + recent
        seen = set()
        unique_memories = []
        for mem in all_memories:
            if mem.id not in seen:
                seen.add(mem.id)
                unique_memories.append(mem)

        context["narrative_memory"] = "\n\n".join([f"[{m.metadata.type.value}] {m.text}" for m in unique_memories[:10]])

        return context


# Singleton
_state_service: Optional[StateService] = None


def get_state_service() -> StateService:
    global _state_service
    if _state_service is None:
        _state_service = StateService()
    return _state_service