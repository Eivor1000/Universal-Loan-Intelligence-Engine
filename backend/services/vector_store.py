"""
Vector store service using ChromaDB in local persistent mode.

Each upload session gets its own ChromaDB collection (keyed by session_id)
to ensure complete session isolation — results from one session can never
bleed into another.

Embeddings are generated using sentence-transformers all-MiniLM-L6-v2,
which runs locally without any external API calls.

Chunking strategy:
  - Target chunk size: ~500 tokens (~2000 characters as a proxy)
  - Overlap: ~50 tokens (~200 characters)
  - Each chunk is stored with metadata: source_document, page_number, session_id
"""

import os
import re
import logging
from typing import Optional

import chromadb

logger = logging.getLogger(__name__)

# Local persistent ChromaDB storage — one directory for all sessions
_CHROMA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "chroma_db")

# Chunk sizing (character-based proxy for token count)
_CHUNK_SIZE = 2000
_CHUNK_OVERLAP = 200

# Sentence transformer model — runs locally, no API key needed
_EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"

# Module-level singletons (lazy-loaded)
_chroma_client: Optional[chromadb.PersistentClient] = None
_embedding_model: Optional[object] = None


def _get_client() -> chromadb.PersistentClient:
    """Return the shared ChromaDB persistent client, initialising it if needed."""
    global _chroma_client
    if _chroma_client is None:
        os.makedirs(_CHROMA_DIR, exist_ok=True)
        _chroma_client = chromadb.PersistentClient(
            path=_CHROMA_DIR,
            settings=chromadb.Settings(anonymized_telemetry=False),
        )
    return _chroma_client


def _get_embedding_model():
    """Return the shared SentenceTransformer model, loading it if needed."""
    global _embedding_model
    if _embedding_model is None:
        from sentence_transformers import SentenceTransformer  # lazy import — avoids slow PyTorch DLL load at startup
        logger.info("Loading embedding model '%s'...", _EMBEDDING_MODEL_NAME)
        try:
            _embedding_model = SentenceTransformer(_EMBEDDING_MODEL_NAME, device="cpu", model_kwargs={"low_cpu_mem_usage": False})
        except TypeError:
            _embedding_model = SentenceTransformer(_EMBEDDING_MODEL_NAME, device="cpu")
    return _embedding_model


def _chunk_text(text: str) -> list[str]:
    """
    Split text into overlapping chunks of approximately _CHUNK_SIZE characters.
    Splits at sentence or paragraph boundaries where possible.
    """
    if len(text) <= _CHUNK_SIZE:
        return [text]

    chunks = []
    start = 0

    while start < len(text):
        end = min(start + _CHUNK_SIZE, len(text))

        # Try to split at a sentence boundary (. ! ?) near the end of the window
        if end < len(text):
            boundary = max(
                text.rfind(". ", start, end),
                text.rfind(".\n", start, end),
                text.rfind("\n\n", start, end),
            )
            if boundary > start + _CHUNK_SIZE // 2:
                end = boundary + 1  # include the period

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        # Ensure start always advances to avoid infinite loop
        new_start = end - _CHUNK_OVERLAP
        if new_start <= start:
            new_start = end
        start = new_start

    return chunks


def _collection_name(session_id: str) -> str:
    """
    Produces a valid ChromaDB collection name from a session_id UUID.
    ChromaDB collection names must be 3-63 chars, alphanumeric + hyphens, no leading/trailing hyphens.
    """
    # Replace underscores and strip any non-alphanumeric chars except hyphens
    name = re.sub(r"[^a-zA-Z0-9\-]", "-", session_id)
    name = name.strip("-")
    return f"s-{name}"[:63]  # prefix 's-' ensures it never starts with a digit


def embed_documents(session_id: str, all_docs: dict) -> None:
    """
    Chunk and embed all extracted document content into the session's ChromaDB collection.

    Args:
        session_id: UUID string identifying this upload session.
        all_docs:   Output of pdf_extractor.extract_multiple_documents() —
                    dict of document_name -> list of page dicts.
    """
    client = _get_client()
    model = _get_embedding_model()
    col_name = _collection_name(session_id)

    # Delete existing collection for this session if it exists (idempotent re-runs)
    try:
        client.delete_collection(col_name)
    except Exception:
        pass

    collection = client.create_collection(
        name=col_name,
        metadata={"hnsw:space": "cosine"},
    )

    documents: list[str] = []
    metadatas: list[dict] = []
    ids: list[str] = []
    chunk_index = 0

    for doc_name, pages in all_docs.items():
        for page in pages:
            page_number = page.get("page_number", 0)
            page_text = page.get("text", "")

            # Include table text in the page content
            table_texts = []
            for table in page.get("tables", []):
                table_texts.append(
                    "\n".join(
                        "\t".join(str(c) if c is not None else "" for c in row)
                        for row in table
                    )
                )
            full_page_text = page_text
            if table_texts:
                full_page_text += "\n" + "\n".join(table_texts)

            if not full_page_text.strip():
                continue

            for chunk in _chunk_text(full_page_text):
                documents.append(chunk)
                metadatas.append(
                    {
                        "source_document": doc_name,
                        "page_number": page_number,
                        "session_id": session_id,
                    }
                )
                ids.append(f"{session_id}-chunk-{chunk_index}")
                chunk_index += 1

    if not documents:
        logger.warning("No text content found to embed for session %s", session_id)
        return

    # Embed in batches to avoid memory spikes
    batch_size = 64
    for i in range(0, len(documents), batch_size):
        batch_docs = documents[i : i + batch_size]
        batch_meta = metadatas[i : i + batch_size]
        batch_ids = ids[i : i + batch_size]
        embeddings = model.encode(batch_docs, show_progress_bar=False).tolist()
        collection.add(
            documents=batch_docs,
            embeddings=embeddings,
            metadatas=batch_meta,
            ids=batch_ids,
        )

    logger.info(
        "Embedded %d chunks across %d documents for session %s",
        chunk_index,
        len(all_docs),
        session_id,
    )


def retrieve(query: str, session_id: str, top_k: int = 5) -> list[dict]:
    """
    Retrieve the top-k most relevant document chunks for a query.

    Args:
        query:      The natural language question or search string.
        session_id: UUID identifying which session's collection to query.
        top_k:      Number of results to return (default 5).

    Returns:
        List of dicts: [{text, source_document, page_number, session_id, distance}, ...]
        Returns an empty list if the collection does not exist or has no content.
    """
    client = _get_client()
    model = _get_embedding_model()
    col_name = _collection_name(session_id)

    try:
        collection = client.get_collection(col_name)
    except Exception:
        logger.warning("No ChromaDB collection found for session %s", session_id)
        return []

    doc_count = collection.count()
    if doc_count == 0:
        logger.warning("ChromaDB collection for session %s is empty", session_id)
        return []

    query_embedding = model.encode([query], show_progress_bar=False).tolist()[0]

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, doc_count),
        include=["documents", "metadatas", "distances"],
    )

    chunks = []
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    dists = results.get("distances", [[]])[0]

    for text, meta, distance in zip(docs, metas, dists):
        chunks.append(
            {
                "text": text,
                "source_document": meta.get("source_document", "Unknown"),
                "page_number": meta.get("page_number", 0),
                "session_id": meta.get("session_id", session_id),
                "distance": round(distance, 4),
            }
        )

    return chunks


def delete_session(session_id: str) -> None:
    """Remove the ChromaDB collection for a session (cleanup after processing)."""
    client = _get_client()
    col_name = _collection_name(session_id)
    try:
        client.delete_collection(col_name)
        logger.info("Deleted ChromaDB collection for session %s", session_id)
    except Exception as exc:
        logger.warning("Could not delete collection for session %s: %s", session_id, exc)
