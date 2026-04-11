"""
Upload router — handles document upload and session creation.

POST /api/upload
  Accepts multiple PDF files and an optional CSV file.
  Saves them to a UUID-keyed temporary session directory.
  Returns the session_id and a summary of uploaded documents.

Each session directory lives at: {UPLOAD_DIR}/{session_id}/
Files are named with a sanitised version of their original filename.
"""

import os
import re
import uuid
import logging
from typing import List

from fastapi import APIRouter, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

router = APIRouter()

# Allowed extensions
_ALLOWED_EXTENSIONS = {".pdf", ".csv"}
_MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB per file


def _get_upload_dir() -> str:
    """Read UPLOAD_DIR from environment, defaulting to a local tmp path."""
    return os.environ.get(
        "UPLOAD_DIR",
        os.path.join(os.path.dirname(__file__), "..", "..", "tmp"),
    )


def _sanitise_filename(filename: str) -> str:
    """
    Strip path components and replace any non-alphanumeric characters
    (except dot and hyphen) with underscores to prevent path traversal.
    """
    name = os.path.basename(filename)
    name = re.sub(r"[^\w.\-]", "_", name)
    return name


@router.post("")
async def upload_documents(files: List[UploadFile] = File(...)) -> JSONResponse:
    """
    Accept uploaded PDF/CSV files, save them to a new session directory,
    and return the session_id.

    Expects multipart/form-data with one or more files.
    At least one PDF is required (the loan agreement).

    Returns:
        {
          "session_id": "...",
          "documents": [{"name": "...", "size_bytes": ...}, ...]
        }
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded.")

    # Validate extensions before touching disk
    for f in files:
        ext = os.path.splitext(f.filename or "")[1].lower()
        if ext not in _ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"File '{f.filename}' has unsupported extension '{ext}'. "
                    "Only PDF and CSV files are accepted."
                ),
            )

    session_id = str(uuid.uuid4())
    session_dir = os.path.join(_get_upload_dir(), session_id)
    os.makedirs(session_dir, exist_ok=True)

    saved = []
    for upload in files:
        safe_name = _sanitise_filename(upload.filename or "upload")
        dest_path = os.path.join(session_dir, safe_name)

        content = await upload.read()

        if len(content) > _MAX_FILE_SIZE_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"File '{upload.filename}' exceeds the 50 MB size limit.",
            )

        with open(dest_path, "wb") as fh:
            fh.write(content)

        saved.append(
            {
                "name": safe_name,
                "original_name": upload.filename,
                "size_bytes": len(content),
            }
        )
        logger.info("Saved '%s' (%d bytes) to session %s", safe_name, len(content), session_id)

    return JSONResponse(
        content={
            "session_id": session_id,
            "documents": [
                {
                    "name": d["name"],
                    "original_name": d["original_name"],
                    "size_bytes": d["size_bytes"],
                }
                for d in saved
            ],
        }
    )


@router.get("/session/{session_id}")
def get_session_files(session_id: str) -> JSONResponse:
    """
    List all files saved in a session directory.
    Useful for confirming a successful upload before triggering the pipeline.
    """
    # Validate session_id is a UUID to prevent path traversal
    try:
        uuid.UUID(session_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session_id format.")

    session_dir = os.path.join(_get_upload_dir(), session_id)
    if not os.path.isdir(session_dir):
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")

    files = []
    for fname in os.listdir(session_dir):
        fpath = os.path.join(session_dir, fname)
        files.append({"name": fname, "size_bytes": os.path.getsize(fpath)})

    return JSONResponse(content={"session_id": session_id, "files": files})
