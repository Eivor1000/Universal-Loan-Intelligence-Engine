"""
Pipeline router — orchestrates the full analysis pipeline.

POST /api/pipeline/run
  Triggers the complete analysis for an uploaded session:
    1. Extract text from all PDFs
    2. Embed documents into vector store
    3. Extract financial metrics (Claude)
    4. Classify loan type (Claude)
    5. Compute financial ratios
    6. Run specialist modules (green/social verifier + contradiction detector)
    7. Generate credit risk memo (Claude)
  Returns the full RiskReport JSON.

GET /api/pipeline/status/{session_id}
  Returns a simple status object. The pipeline is synchronous in this
  implementation (suited to hackathon scale), so this endpoint mainly
  confirms whether a report already exists for the session.
"""

import json
import logging
import os
import time

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from models.loan_schema import LoanType
from services.pdf_extractor import extract_multiple_documents, get_combined_text
from services.vector_store import embed_documents
from services.financial_extractor import extract_financials
from services.loan_classifier import classify_loan
from services.ratio_engine import compute_ratios
from services.green_verifier import verify_green_claims
from services.social_verifier import verify_social_claims
from services.contradiction_detector import detect_contradictions
from services.report_generator import generate_report

logger = logging.getLogger(__name__)
router = APIRouter()


def _get_upload_dir() -> str:
    return os.environ.get(
        "UPLOAD_DIR",
        os.path.join(os.path.dirname(__file__), "..", "..", "tmp"),
    )


@router.post("/run")
def run_pipeline(body: dict) -> JSONResponse:
    """
    Run the full analysis pipeline for a session.

    Request body: { "session_id": "<uuid>" }

    Returns: full RiskReport JSON
    """
    session_id = body.get("session_id", "").strip()
    if not session_id:
        raise HTTPException(status_code=400, detail="session_id is required.")

    session_dir = os.path.join(_get_upload_dir(), session_id)
    if not os.path.isdir(session_dir):
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")

    # Collect uploaded files
    all_files = [
        os.path.join(session_dir, f)
        for f in os.listdir(session_dir)
        if os.path.isfile(os.path.join(session_dir, f)) and not f.startswith("_")
    ]
    pdf_files = {os.path.splitext(f)[0].split(os.sep)[-1]: f
                 for f in all_files if f.lower().endswith(".pdf")}

    # Read manifest to identify document categories
    manifest: dict[str, str] = {}
    manifest_path = os.path.join(session_dir, "_manifest.json")
    if os.path.isfile(manifest_path):
        with open(manifest_path) as mf:
            manifest = json.load(mf)

    # Identify loan agreement — prefer manifest, fall back to filename keywords
    loan_agreement_path = None
    supporting_doc_path = None
    for name, path in pdf_files.items():
        fname = os.path.basename(path)
        cat = manifest.get(fname, "")
        if cat == "loan_agreement":
            loan_agreement_path = path
        elif cat == "supporting_doc":
            supporting_doc_path = path

    if not loan_agreement_path:
        # Fallback: match by filename keywords
        loan_agreement_path = next(
            (p for name, p in pdf_files.items()
             if any(kw in name.lower() for kw in ("loan", "agreement", "facility", "term"))),
            next(iter(pdf_files.values()), None) if pdf_files else None,
        )

    if not pdf_files:
        raise HTTPException(status_code=422, detail="No PDF files found in session. Upload at least one PDF.")

    logger.info("Pipeline start: session=%s files=%d", session_id, len(pdf_files))

    # ── Step 1: Extract text ────────────────────────────────────────────────
    all_docs = extract_multiple_documents(pdf_files)
    combined_text = get_combined_text(all_docs)
    loan_text = ""
    if loan_agreement_path:
        loan_doc_name = os.path.splitext(os.path.basename(loan_agreement_path))[0]
        loan_pages = all_docs.get(loan_doc_name, [])
        loan_text = "\n\n".join(p.get("text", "") for p in loan_pages)
    if not loan_text:
        loan_text = combined_text[:40_000]

    # ── Step 2: Embed into vector store ────────────────────────────────────
    try:
        embed_documents(session_id, all_docs)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Vector store embedding failed (non-fatal): %s", exc)

    # ── Step 3: Extract financials (Groq LLM call) ──────────────────────
    financials = extract_financials(combined_text, list(pdf_files.keys()))

    # Pace Groq calls to stay within free-tier TPM limits
    time.sleep(3)

    # ── Step 4: Classify loan (Groq LLM call) ─────────────────────────
    classification = classify_loan(loan_text)

    # ── Step 5: Compute ratios ────────────────────────────────────────────
    ratios = compute_ratios(financials)

    # ── Step 6: Specialist modules ────────────────────────────────────────
    specialist_findings = None
    contradictions = []
    modules = classification.modules_to_activate

    # Build specialist text: supporting doc gets priority, then combined
    specialist_text = combined_text
    if supporting_doc_path:
        sup_doc_name = os.path.splitext(os.path.basename(supporting_doc_path))[0]
        sup_pages = all_docs.get(sup_doc_name, [])
        sup_text = "\n\n".join(p.get("text", "") for p in sup_pages)
        if sup_text.strip():
            specialist_text = sup_text + "\n\n" + combined_text

    if "green_verifier" in modules:
        time.sleep(3)
        specialist_findings = verify_green_claims(specialist_text, financials.sector)
    elif "social_verifier" in modules:
        time.sleep(3)
        specialist_findings = verify_social_claims(specialist_text, financials.sector)

    if "contradiction_detector" in modules and specialist_findings:
        time.sleep(3)
        contradictions = detect_contradictions(combined_text, ratios, specialist_findings)
        specialist_findings.contradictions = contradictions

    # ── Step 7: Generate report (Groq LLM call) ──────────────────────────
    time.sleep(3)
    report = generate_report(
        session_id=session_id,
        financials=financials,
        loan_classification=classification,
        ratios=ratios,
        specialist_findings=specialist_findings,
        contradictions=contradictions,
    )

    logger.info(
        "Pipeline complete: session=%s risk=%s recommendation=%s",
        session_id, report.overall_risk_rating.value, report.recommendation,
    )
    return JSONResponse(content=report.model_dump())


@router.get("/status/{session_id}")
def pipeline_status(session_id: str) -> JSONResponse:
    """Return whether a session directory exists and how many files it contains."""
    session_dir = os.path.join(_get_upload_dir(), session_id)
    if not os.path.isdir(session_dir):
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    files = [f for f in os.listdir(session_dir) if os.path.isfile(os.path.join(session_dir, f))]
    return JSONResponse(content={"session_id": session_id, "file_count": len(files), "status": "ready"})
