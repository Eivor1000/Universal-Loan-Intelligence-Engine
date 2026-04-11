import os
import uuid
import shutil
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from typing import List

router = APIRouter()

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "/tmp/loan_engine_sessions")


def get_session_dir(session_id: str) -> Path:
    return Path(UPLOAD_DIR) / session_id


@router.post("/upload")
async def upload_documents(files: List[UploadFile] = File(...)):
    """
    Accept uploaded PDF files, create a UUID session, save files to a
    session-scoped temp directory, and return the session_id.
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded.")

    session_id = str(uuid.uuid4())
    session_dir = get_session_dir(session_id)
    session_dir.mkdir(parents=True, exist_ok=True)

    saved_files = []
    for upload in files:
        if not upload.filename:
            continue
        # Sanitise filename — no path traversal
        safe_name = Path(upload.filename).name
        dest = session_dir / safe_name
        with dest.open("wb") as f:
            shutil.copyfileobj(upload.file, f)
        saved_files.append(safe_name)

    if not saved_files:
        shutil.rmtree(session_dir, ignore_errors=True)
        raise HTTPException(status_code=400, detail="No valid files received.")

    return JSONResponse({"session_id": session_id, "files": saved_files})
