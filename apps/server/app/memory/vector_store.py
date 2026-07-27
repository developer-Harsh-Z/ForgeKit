import hashlib
import httpx
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)
from typing import Optional

QDRANT_URL = "http://localhost:6333"
OLLAMA_URL = "http://localhost:11434"
COLLECTION_CONVERSATIONS = "forgekit_conversations"
COLLECTION_KNOWLEDGE = "forgekit_knowledge"
EMBEDDING_DIM = 768
EMBEDDING_MODEL = "nomic-embed-text"
FALLBACK_EMBEDDING_MODEL = "tinyllama"


class VectorStore:
    def __init__(self):
        self._client = QdrantClient(url=QDRANT_URL)
        self._http = httpx.AsyncClient(timeout=30.0)
        self._ollama_available = False

    async def initialize(self):
        await self._check_ollama()
        self._ensure_collections()

    def _ensure_collections(self):
        existing = [c.name for c in self._client.get_collections().collections]
        for name in [COLLECTION_CONVERSATIONS, COLLECTION_KNOWLEDGE]:
            if name not in existing:
                self._client.create_collection(
                    collection_name=name,
                    vectors_config=VectorParams(
                        size=EMBEDDING_DIM,
                        distance=Distance.COSINE,
                    ),
                )

    async def _check_ollama(self):
        try:
            r = await self._http.get(f"{OLLAMA_URL}/api/tags", timeout=3.0)
            self._ollama_available = r.status_code == 200 and len(r.json().get("models", [])) > 0
        except Exception:
            self._ollama_available = False

    async def embed(self, text: str) -> list[float]:
        for model in [EMBEDDING_MODEL, FALLBACK_EMBEDDING_MODEL]:
            try:
                r = await self._http.post(
                    f"{OLLAMA_URL}/api/embeddings",
                    json={"model": model, "prompt": text},
                )
                if r.status_code == 200:
                    embedding = r.json().get("embedding", [])
                    if len(embedding) == EMBEDDING_DIM:
                        return embedding
                    if len(embedding) > EMBEDDING_DIM:
                        return embedding[:EMBEDDING_DIM]
                    return embedding + [0.0] * (EMBEDDING_DIM - len(embedding))
            except Exception:
                continue

        h = hashlib.sha512(text.encode()).digest()
        vec = []
        for i in range(0, min(len(h), EMBEDDING_DIM), 1):
            vec.append((h[i % len(h)] - 128) / 128.0)
        while len(vec) < EMBEDDING_DIM:
            vec.append(0.0)
        return vec[:EMBEDDING_DIM]

    async def store_conversation(
        self,
        session_id: str,
        role: str,
        content: str,
        agent: str,
        metadata: Optional[dict] = None,
    ):
        embedding = await self.embed(content)
        meta = {"session_id": session_id, "role": role, "agent": agent}
        if metadata:
            meta.update(metadata)

        self._client.upsert(
            collection_name=COLLECTION_CONVERSATIONS,
            points=[
                PointStruct(
                    id=abs(hash(f"{session_id}:{role}:{content[:100]}")) % (2**63),
                    vector=embedding,
                    payload={"text": content, **meta},
                )
            ],
        )

    async def search_conversations(
        self,
        query: str,
        session_id: Optional[str] = None,
        limit: int = 5,
    ) -> list[dict]:
        embedding = await self.embed(query)
        query_filter = None
        if session_id:
            query_filter = Filter(
                must=[FieldCondition(key="session_id", match=MatchValue(value=session_id))]
            )

        results = self._client.search(
            collection_name=COLLECTION_CONVERSATIONS,
            query_vector=embedding,
            limit=limit,
            query_filter=query_filter,
        )
        return [
            {"text": r.payload["text"], "score": r.score, **{k: v for k, v in r.payload.items() if k != "text"}}
            for r in results
        ]

    async def store_knowledge(
        self,
        entity: str,
        entity_type: str,
        content: str,
        source: str,
        metadata: Optional[dict] = None,
    ):
        embedding = await self.embed(f"{entity_type}: {entity} - {content}")
        meta = {"entity": entity, "entity_type": entity_type, "source": source}
        if metadata:
            meta.update(metadata)

        point_id = abs(hash(f"{entity}:{entity_type}:{content[:100]}")) % (2**63)
        self._client.upsert(
            collection_name=COLLECTION_KNOWLEDGE,
            points=[
                PointStruct(id=point_id, vector=embedding, payload={"text": content, **meta})
            ],
        )

    async def search_knowledge(
        self,
        query: str,
        entity_type: Optional[str] = None,
        limit: int = 5,
    ) -> list[dict]:
        embedding = await self.embed(query)
        query_filter = None
        if entity_type:
            query_filter = Filter(
                must=[FieldCondition(key="entity_type", match=MatchValue(value=entity_type))]
            )

        results = self._client.search(
            collection_name=COLLECTION_KNOWLEDGE,
            query_vector=embedding,
            limit=limit,
            query_filter=query_filter,
        )
        return [
            {"text": r.payload["text"], "score": r.score, **{k: v for k, v in r.payload.items() if k != "text"}}
            for r in results
        ]

    async def get_session_history(self, session_id: str, limit: int = 50) -> list[dict]:
        results = self._client.scroll(
            collection_name=COLLECTION_CONVERSATIONS,
            scroll_filter=Filter(
                must=[FieldCondition(key="session_id", match=MatchValue(value=session_id))]
            ),
            limit=limit,
        )
        return [
            {"text": p.payload["text"], **{k: v for k, v in p.payload.items() if k != "text"}}
            for p in results[0]
        ]

    def get_stats(self) -> dict:
        conv_info = self._client.get_collection(COLLECTION_CONVERSATIONS)
        know_info = self._client.get_collection(COLLECTION_KNOWLEDGE)
        return {
            "conversations": conv_info.points_count or 0,
            "knowledge": know_info.points_count or 0,
            "ollama_available": self._ollama_available,
        }


vector_store = VectorStore()
