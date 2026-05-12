# ============================================================
#  vector_store.py  —  Base de données vectorielle (ChromaDB)
# ============================================================
#
#  Prérequis :
#    pip install chromadb
#    ollama pull nomic-embed-text
# ============================================================

import requests
import json
from datetime import datetime
import chromadb
from chromadb.config import Settings

from config.settings import (
    CHROMA_PERSIST_DIR,
    CHROMA_COLLECTION,
    OLLAMA_BASE_URL,
    OLLAMA_EMBED_MODEL,
    TOP_K_RESULTS,
)


class VectorStore:
    """
    Gère le stockage et la recherche sémantique des emails
    via ChromaDB + embeddings Ollama (nomic-embed-text).
    """

    def __init__(self):
        # ChromaDB persistant sur disque
        self.client = chromadb.PersistentClient(
            path=CHROMA_PERSIST_DIR,
            settings=Settings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name=CHROMA_COLLECTION,
            metadata={"hnsw:space": "cosine"},  # similarité cosinus
        )
        print(f"[VectorStore] Collection '{CHROMA_COLLECTION}' chargée "
              f"({self.collection.count()} documents)")

    # ----------------------------------------------------------
    # Embedding via Ollama
    # ----------------------------------------------------------
    def _embed(self, text: str) -> list[float]:
        """
        Génère un vecteur d'embedding pour un texte donné
        en appelant l'API locale Ollama.
        """
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/embeddings",
            json={"model": OLLAMA_EMBED_MODEL, "prompt": text},
        )
        response.raise_for_status()
        return response.json()["embedding"]

    # ----------------------------------------------------------
    # Indexation
    # ----------------------------------------------------------
    def add_email(self, email: dict, category: str, response_draft: str = ""):
        """
        Ajoute un email (avec sa catégorie et réponse) dans ChromaDB.
        Utilisé pour enrichir la base de connaissances au fil du temps.
        """
        embedding = self._embed(email["full_text"])

        self.collection.add(
            ids        = [email["id"]],
            embeddings = [embedding],
            documents  = [email["full_text"]],
            metadatas  = [{
                "subject":        email["subject"],
                "sender":         email["sender"],
                "date":           email["date"],
                "category":       category,
                "response_draft": response_draft,
                "indexed_at":     datetime.now().isoformat(),
            }],
        )
        print(f"[VectorStore] Email indexé — catégorie: {category}")

    def add_knowledge_base(self, entries: list[dict]):
        """
        Charge une base de connaissances initiale (FAQ, réponses types).
        Chaque entrée : {"id": str, "question": str, "answer": str, "category": str}
        """
        ids, embeddings, documents, metadatas = [], [], [], []

        for entry in entries:
            text = f"Question: {entry['question']}\nRéponse: {entry['answer']}"
            ids.append(entry["id"])
            embeddings.append(self._embed(text))
            documents.append(text)
            metadatas.append({
                "category":       entry["category"],
                "response_draft": entry["answer"],
                "type":           "knowledge_base",
            })

        self.collection.add(
            ids=ids, embeddings=embeddings,
            documents=documents, metadatas=metadatas,
        )
        print(f"[VectorStore] {len(entries)} entrées de knowledge base chargées")

    # ----------------------------------------------------------
    # Recherche sémantique
    # ----------------------------------------------------------
    def search_similar(self, query_text: str, n_results: int = TOP_K_RESULTS) -> list[dict]:
        """
        Recherche les N emails/entrées les plus similaires à query_text.
        Retourne une liste de dicts avec document, metadata, distance.
        """
        if self.collection.count() == 0:
            return []

        query_embedding = self._embed(query_text)

        results = self.collection.query(
            query_embeddings = [query_embedding],
            n_results        = min(n_results, self.collection.count()),
            include          = ["documents", "metadatas", "distances"],
        )

        output = []
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            output.append({
                "document":   doc,
                "metadata":   meta,
                "similarity": round(1 - dist, 4),  # cosine → similarité 0..1
            })

        return output

    # ----------------------------------------------------------
    # Stats
    # ----------------------------------------------------------
    def get_stats(self) -> dict:
        """Retourne des statistiques sur la collection."""
        count = self.collection.count()
        return {"total_documents": count, "collection": CHROMA_COLLECTION}
