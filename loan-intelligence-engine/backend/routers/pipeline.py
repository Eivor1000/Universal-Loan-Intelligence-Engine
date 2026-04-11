import os
import json
import asyncio
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
from sse_starlette.sse import EventSourceResponse

from services.pdf_extractor import extract_all_documents
from services.financial_extractor import extract_financial_data
from services.loan_classifier import classify_loan
from services.ratio_engine import compute_ratios
from services.benchmark_loader import load_benchmarks
from services.green_verifier import verify_green_claims
from services.social_verifier import verify_social_claims
from services.report_generator import generate_credit_memo
from services.vector_store import build_vector_store
from services.contradiction_detector import detect_contradictions

router = APIRouter()

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "/tmp/loan_engine_sessions")


def get_session_dir(session_id: str) -> Path:
    return Path(UPLOAD_DIR) / session_id


@router.get("/pipeline/stream/{session_id}")
async def pipeline_stream(session_id: str):
    """
    SSE endpoint: runs the full analysis pipeline and streams stage
    updates to the frontend in real time.
    """
    session_dir = get_session_dir(session_id)
    if not session_dir.exists():
        raise HTTPException(status_code=404, detail="Session not found.")

    async def event_generator():
        try:
            # Stage 1 — PDF Extraction
            yield _event("stage", {"stage": 1, "name": "PDF Extraction", "status": "running"})
            pdf_files = list(session_dir.glob("*.pdf"))
            documents = extract_all_documents([str(p) for p in pdf_files])
            yield _event("stage", {"stage": 1, "name": "PDF Extraction", "status": "done"})

            # Stage 2 — Financial Data Extraction
            yield _event("stage", {"stage": 2, "name": "Financial Data Extraction", "status": "running"})
            financial_data = await extract_financial_data(documents)
            yield _event("stage", {"stage": 2, "name": "Financial Data Extraction", "status": "done"})

            # Stage 3 — Loan Classification
            yield _event("stage", {"stage": 3, "name": "Loan Classification", "status": "running"})
            loan_classification = await classify_loan(documents)
            yield _event("stage", {"stage": 3, "name": "Loan Classification", "status": "done"})

            # Stage 4 — Ratio Computation & Benchmarking
            yield _event("stage", {"stage": 4, "name": "Ratio Engine & Benchmarking", "status": "running"})
            benchmarks = load_benchmarks()
            ratios = compute_ratios(financial_data, benchmarks, loan_classification.sector)
            yield _event("stage", {"stage": 4, "name": "Ratio Engine & Benchmarking", "status": "done"})

            # Stage 5 — Specialist Verification
            yield _event("stage", {"stage": 5, "name": "Specialist Verification", "status": "running"})
            specialist_findings = {}
            loan_type = loan_classification.loan_type

            if loan_type == "Green Loan":
                contradictions = detect_contradictions(documents, financial_data)
                green_result = await verify_green_claims(documents, financial_data)
                specialist_findings = {
                    "type": "green",
                    "claims": [c.dict() for c in green_result.claims],
                    "greenwashing_risk": green_result.greenwashing_risk,
                    "contradictions": [c.dict() for c in contradictions],
                }
            elif loan_type == "Social Loan":
                social_result = await verify_social_claims(documents, financial_data)
                specialist_findings = {
                    "type": "social",
                    "claims": [c.dict() for c in social_result.claims],
                    "overall_assessment": social_result.overall_assessment,
                }

            yield _event("stage", {"stage": 5, "name": "Specialist Verification", "status": "done"})

            # Stage 6 — Report Generation
            yield _event("stage", {"stage": 6, "name": "Report Generation", "status": "running"})
            report = await generate_credit_memo(
                financial_data=financial_data,
                ratios=ratios,
                loan_classification=loan_classification,
                specialist_findings=specialist_findings,
                documents=documents,
            )

            # Build vector store for Q&A
            build_vector_store(session_id, documents)

            # Persist results
            results_path = session_dir / "results.json"
            results = {
                "financial_data": financial_data,
                "loan_classification": loan_classification.dict(),
                "ratios": [r.dict() for r in ratios],
                "specialist_findings": specialist_findings,
                "report": report.dict(),
            }
            results_path.write_text(json.dumps(results, default=str))

            yield _event("stage", {"stage": 6, "name": "Report Generation", "status": "done"})
            yield _event("complete", {"session_id": session_id})

        except Exception as exc:
            yield _event("error", {"message": str(exc)})

    return EventSourceResponse(event_generator())


@router.get("/pipeline/results/{session_id}")
async def get_results(session_id: str):
    session_dir = get_session_dir(session_id)
    results_path = session_dir / "results.json"
    if not results_path.exists():
        raise HTTPException(status_code=404, detail="Results not yet available.")
    return JSONResponse(json.loads(results_path.read_text()))


def _event(event_type: str, data: dict) -> dict:
    return {"event": event_type, "data": json.dumps(data)}
