"""
FastAPI application entry point.
Registers routes, middleware, and startup logic.
"""
import os
import uuid
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.models import ErrorResponse, ParsedResume, UploadResponse
#Anthropic LLM service
from app.services.llm_service import LLMService
#for testing I used GROQ API, so I changed the import to LLMServiceGroq
# from app.services.llm_service_groq import LLMServiceGroq as LLMService
from app.services.parser import ParserService
from app.utils.logger import setup_logger
from starlette import status

# ── Bootstrap ──────────────────────────────────────────────────────────────────
load_dotenv()
setup_logger()

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "data/uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# In-memory store  {document_id: ParsedResume}
# For production replace with a real database (PostgreSQL, MongoDB, etc.)
resume_store: dict[str, ParsedResume] = {}

# ── App ────────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Resume Parser API",
    description="Upload PDF/DOCX resumes and extract structured data using Claude AI.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Lazy-initialise services (so startup doesn't fail if .env isn't set yet)
_parser_service: ParserService | None = None
_llm_service: LLMService | None = None


def get_parser() -> ParserService:
    global _parser_service
    if _parser_service is None:
        _parser_service = ParserService()
    return _parser_service


def get_llm() -> LLMService:
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service


# ── Routes ─────────────────────────────────────────────────────────────────────

@app.get("/", tags=["Health"])
def health_check() -> dict:
    """Health check endpoint."""
    return {"status": "ok", "service": "resume-parser"}


@app.post(
    "/api/upload",
    response_model=UploadResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid file or extraction error"},
        422: {"model": ErrorResponse, "description": "Validation error"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
    tags=["Resume"],
    summary="Upload and parse a resume",
    status_code=status.HTTP_200_OK
)
async def upload_resume(file: UploadFile = File(...)) -> UploadResponse:
    """
    Accept a PDF or DOCX resume, extract text, run it through Claude,
    and return structured data along with a unique document ID.
    """
    document_id = str(uuid.uuid4())
    logger.info(f"[{document_id}] Received upload: '{file.filename}' ({file.content_type})")

    # ── 1. Validate file ───────────────────────────────────────────────────────
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided.")

    allowed_types = {"application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}
    if file.content_type and file.content_type not in allowed_types:
        logger.warning(f"[{document_id}] Rejected content-type: {file.content_type}")
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported content type '{file.content_type}'. Upload a PDF or DOCX.",
        )

    # ── 2. Read bytes ──────────────────────────────────────────────────────────
    file_bytes = await file.read()
    if len(file_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    max_size = 10 * 1024 * 1024  # 10 MB
    if len(file_bytes) > max_size:
        raise HTTPException(status_code=400, detail="File exceeds maximum size of 10 MB.")

    # ── 3. Save file ───────────────────────────────────────────────────────────
    save_path = UPLOAD_DIR / f"{document_id}_{file.filename}"
    save_path.write_bytes(file_bytes)
    logger.info(f"[{document_id}] Saved to {save_path}")

    # ── 4. Extract text ────────────────────────────────────────────────────────
    try:
        text = get_parser().extract_text(file_bytes, file.filename)
    except ValueError as e:
        logger.error(f"[{document_id}] Text extraction failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))

    # ── 5. LLM extraction ──────────────────────────────────────────────────────
    try:
        resume = get_llm().extract_resume_data(text, document_id, file.filename)
        # print(resume)
    except EnvironmentError as e:
        logger.error(f"[{document_id}] LLM config error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except ValueError as e:
        logger.error(f"[{document_id}] LLM parsing error: {e}")
        raise HTTPException(status_code=500, detail=f"LLM extraction failed: {e}")
    except Exception as e:
        logger.exception(f"[{document_id}] Unexpected LLM error")
        raise HTTPException(status_code=500, detail=f"Unexpected error during extraction: {e}")

    # ── 6. Store and return ────────────────────────────────────────────────────
    resume_store[document_id] = resume
    logger.info(f"[{document_id}] Stored. Returning response.")

    return UploadResponse(
        document_id=document_id,
        message="Resume parsed successfully.",
        resume=resume,
    )


@app.get(
    "/api/resume/{document_id}",
    response_model=ParsedResume,
    responses={
        404: {"model": ErrorResponse, "description": "Resume not found"},
    },
    tags=["Resume"],
    summary="Retrieve a previously parsed resume",
    status_code= status.HTTP_200_OK
)
def get_resume(document_id: str) -> ParsedResume:
    """
    Return the parsed resume data for a given document ID.
    Returns 404 if the ID is not found.
    """
    resume = resume_store.get(document_id)
    print(resume)
    
    if not resume:
        logger.warning(f"Document not found: {document_id}")
        raise HTTPException(status_code=404, detail=f"No resume found with ID '{document_id}'.")
    return resume


@app.get("/api/resumes", response_model=list[str], tags=["Resume"], summary="List all document IDs", status_code= status.HTTP_200_OK)
def list_resumes() -> list[str]:
    """Return a list of all stored document IDs."""
    return list(resume_store.keys())
