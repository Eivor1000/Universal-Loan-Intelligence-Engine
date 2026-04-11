from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any

from services.vector_store import query_vector_store
import anthropic
import os

router = APIRouter()

_client = None


def get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    return _client


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    session_id: str
    question: str
    conversation_history: List[ChatMessage] = []


@router.post("/chat")
async def chat(request: ChatRequest):
    """
    RAG-based Q&A: retrieve relevant document chunks from ChromaDB,
    then ask the LLM to answer using only the retrieved context.
    """
    chunks = query_vector_store(request.session_id, request.question, n_results=6)

    if not chunks:
        return {
            "answer": (
                "I could not find relevant information in the uploaded documents to answer "
                "this question. Please ensure the relevant document has been uploaded, or "
                "request the document from the borrower."
            ),
            "sources": [],
        }

    context_text = "\n\n---\n\n".join(
        f"[Source: {c['source']}, Page {c['page']}]\n{c['text']}" for c in chunks
    )

    system_prompt = (
        "You are a credit analyst assistant for NatWest. "
        "Answer questions ONLY using the document excerpts provided below. "
        "Do NOT use your general training knowledge. "
        "If the answer cannot be found in the excerpts, say exactly: "
        "'This information is not present in the uploaded documents. "
        "Please request the relevant document from the borrower.' "
        "Cite the source document and page number for every factual claim.\n\n"
        f"Document excerpts:\n{context_text}"
    )

    messages = [
        {"role": m.role, "content": m.content}
        for m in request.conversation_history
    ]
    messages.append({"role": "user", "content": request.question})

    client = get_client()
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        system=system_prompt,
        messages=messages,
    )

    answer = response.content[0].text
    sources = [{"source": c["source"], "page": c["page"]} for c in chunks]

    return {"answer": answer, "sources": sources}
