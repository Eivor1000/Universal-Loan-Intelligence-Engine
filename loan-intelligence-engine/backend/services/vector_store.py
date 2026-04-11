"""
ChromaDB-based vector store for session-scoped RAG Q&A.
Each session gets its own collection keyed by session_id.
"""
import os
from pathlib import Path
from typing import List, Dict, Any

import chromadb
from sentence_transformers import SentenceTransformer

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "/tmp/loan_engine_sessions")
_CHROMA_DIR = Path(UPLOAD_DIR) / "_chromadb"

_embedding_model = None
_chroma_client = None


def _get_embedding_model() -> SentenceTransformer:
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
    return _embedding_model


def _get_chroma_client() -> chromadb.PersistentClient:
    global _chroma_client
    if _chroma_client is None:
        _CHROMA_DIR.mkdir(parents=True, exist_ok=True)
        _chroma_client = chromadb.PersistentClient(path=str(_CHROMA_DIR))
    return _chroma_client


def _chunk_text(text: str, chunk_size: int = 500, overlap: int = 100) -> List[str]:
    """Split text into overlapping chunks."""
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i: i + chunk_size])
        chunks.append(chunk)
        i += chunk_size - overlap
    return chunks


def build_vector_store(session_id: str, documents: List[Dict[str, Any]]) -> None:
    """Embed all document chunks and store in a session-scoped ChromaDB collection."""
    client = _get_chroma_client()
    model = _get_embedding_model()

    # Use a sanitised collection name (ChromaDB requires alphanumeric + hyphens)
    collection_name = f"session-{session_id.replace('_', '-')}"

    # Delete existing collection if it exists (re-indexing)
    try:
        client.delete_collection(collection_name)
    except Exception:
        pass

    collection = client.create_collection(collection_name)

    ids = []
    texts = []
    metadatas = []

    for doc in documents:
        for page in doc.get("pages", []):
            page_text = page.get("text", "").strip()
            if not page_text:
                continue
            chunks = _chunk_text(page_text)
            for j, chunk in enumerate(chunks):
                chunk_id = f"{doc['filename']}_p{page['page_num']}_c{j}"
                ids.append(chunk_id)
                texts.append(chunk)
                metadatas.append({
                    "source": doc["filename"],
                    "page": page["page_num"],
                })

    if not ids:
        return

    embeddings = model.encode(texts).tolist()
    collection.add(ids=ids, documents=texts, embeddings=embeddings, metadatas=metadatas)


def query_vector_store(
    session_id: str,
    query: str,
    n_results: int = 6,
) -> List[Dict[str, Any]]:
    """Retrieve the most relevant chunks for a query from the session collection."""
    client = _get_chroma_client()
    model = _get_embedding_model()

    collection_name = f"session-{session_id.replace('_', '-')}"

    try:
        collection = client.get_collection(collection_name)
    except Exception:
        return []

    query_embedding = model.encode([query]).tolist()
    results = collection.query(
        query_embeddings=query_embedding,
        n_results=min(n_results, collection.count()),
    )

    chunks = []
    documents_list = results.get("documents", [[]])[0]
    metadatas_list = results.get("metadatas", [[]])[0]
    for text, meta in zip(documents_list, metadatas_list):
        chunks.append({
            "text": text,
            "source": meta.get("source", "Unknown"),
            "page": meta.get("page", "?"),
        })
    return chunks
