"""
Chat router — retrieval-augmented Q&A over uploaded documents.

POST /api/chat/query
  Accepts a natural-language question and a session_id.
  Retrieves the most relevant document chunks from ChromaDB,
  then asks Claude to answer the question using only those chunks.
  Returns the answer with source citations.

Design:
  - Retrieval is handled by vector_store.retrieve() (ChromaDB cosine similarity)
  - Claude is given retrieved context only — no document text is re-sent in full
  - Answers are grounded: if the retrieved context doesn't answer the question,
    Claude is instructed to say so rather than hallucinate
"""

import logging
import os
import re

from groq import Groq
import groq as groq_module
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from services.vector_store import retrieve

logger = logging.getLogger(__name__)
router = APIRouter()

_GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
_MAX_TOKENS_CHAT = 2000

_SYSTEM_PROMPT = (
    "You are a credit analyst assistant. You answer questions about loan documents "
    "and financial reports using ONLY the context passages provided below. "
    "If the answer is not contained in the context, say: "
    "'I cannot find this information in the provided documents.' "
    "Always cite the document name and page number when you reference specific data. "
    "Be concise and precise."
)

_USER_TEMPLATE = """\
CONTEXT PASSAGES (retrieved from uploaded documents):
{context}

---

QUESTION: {question}

Instructions:
- Answer using ONLY the context passages above.
- If the context does not contain sufficient information, say so explicitly.
- Cite the document and page number for every specific fact or figure you state.
- Do not make up figures or infer information not present in the context.
"""


@router.post("/query")
def chat_query(body: dict) -> JSONResponse:
    """
    Answer a natural-language question about the uploaded documents.

    Request body:
    {
      "session_id": "<uuid>",
      "question": "<natural language question>",
      "top_k": 5  // optional, default 5
    }

    Returns:
    {
      "answer": "<answer text>",
      "sources": [{"document": "...", "page": ..., "excerpt": "..."}, ...]
    }
    """
    session_id = body.get("session_id", "").strip()
    question   = body.get("question", "").strip()
    top_k      = int(body.get("top_k", 5))

    if not session_id:
        raise HTTPException(status_code=400, detail="session_id is required.")
    if not question:
        raise HTTPException(status_code=400, detail="question is required.")
    if len(question) > 2000:
        raise HTTPException(status_code=400, detail="question exceeds 2000 character limit.")

    # Retrieve relevant chunks
    try:
        chunks = retrieve(question, session_id, top_k=top_k)
    except Exception as exc:  # noqa: BLE001
        logger.error("Vector store retrieval error: %s", exc)
        raise HTTPException(status_code=500, detail=f"Retrieval failed: {exc}") from exc

    if not chunks:
        return JSONResponse(content={
            "answer": "No relevant content found in the uploaded documents for this question.",
            "sources": [],
        })

    # Build context for the prompt
    context_parts = []
    sources = []
    for i, chunk in enumerate(chunks):
        doc  = chunk.get("document", "Unknown document")
        page = chunk.get("page_number", "?")
        text = chunk.get("text", "")
        context_parts.append(f"[{i+1}] Source: {doc}, Page {page}\n{text}")
        sources.append({"document": doc, "page": page, "excerpt": text[:200]})

    context_str = "\n\n".join(context_parts)
    user_prompt = _USER_TEMPLATE.format(context=context_str, question=question)

    api_key = os.environ.get("GROQ_API_KEY", "")
    if not api_key:
        raise HTTPException(status_code=500, detail="GROQ_API_KEY is not configured.")

    try:
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model=_GROQ_MODEL,
            max_tokens=_MAX_TOKENS_CHAT,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        )
        answer = response.choices[0].message.content
    except groq_module.APIError as exc:
        logger.error("Groq API error in chat: %s", exc)
        raise HTTPException(status_code=502, detail=f"LLM API error: {exc}") from exc

    logger.info("Chat query answered: session=%s question_len=%d", session_id, len(question))
    return JSONResponse(content={"answer": answer, "sources": sources})
