from contextlib import asynccontextmanager
from typing import Optional

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.auth import require_api_key
from app.config import settings
from app.extractor import (
    extract_epfo_details,
    extract_gst_details,
    extract_udyam_details,
    is_api_key_valid,
)
from app.logging_config import get_logger, setup_logging
from app.schemas import (
    ErrorResponse,
    HealthResponse,
    RootResponse,
    UnifiedBidReport,
    VerificationResult,
)
from app.verifier import (
    generate_unified_bid_compliance_report,
    load_json_db,
    verify_epfo_record,
    verify_gst_record,
    verify_udyam_record,
)

setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    if not is_api_key_valid():
        logger.warning(
            "GOOGLE_API_KEY is not set/valid — extraction will use the regex fallback parser only."
        )
    if not settings.REQUIRE_API_KEY:
        logger.warning(
            "REQUIRE_API_KEY is disabled — all endpoints are open. Set API_KEY in the "
            "environment before deploying this anywhere but localhost."
        )
    yield


app = FastAPI(
    title="CPCL GeM Bid Compliance Verification Platform",
    description="Automated GSTIN, Udyam, and EPFO verification platform for Chennai Petroleum Corporation Limited procurement.",
    version="2.0.0",
    lifespan=lifespan,
)

# --- CORS ---
# NOTE: allow_credentials=True with allow_origins=["*"] is rejected by browsers
# (and is a security smell even when they don't reject it), so origins now
# come from the ALLOWED_ORIGINS env var and default to an explicit local list
# instead of a wildcard.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# --- Static demo frontend (simple upload UI at "/ui") ---
app.mount("/ui", StaticFiles(directory="static", html=True), name="ui")


async def _read_upload_within_limit(file: UploadFile) -> bytes:
    """Reads an UploadFile while enforcing MAX_FILE_SIZE_MB, without trusting
    the client-supplied Content-Length header."""
    chunks = []
    total = 0
    limit = settings.max_file_size_bytes
    while True:
        chunk = await file.read(1024 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > limit:
            raise HTTPException(
                status_code=413,
                detail=f"File exceeds the {settings.MAX_FILE_SIZE_MB}MB upload limit.",
            )
        chunks.append(chunk)
    return b"".join(chunks)


def _assert_pdf_filename(file: UploadFile, label: str) -> None:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail=f"{label} must be a PDF file.")


@app.get("/", response_model=RootResponse)
def read_root():
    """Welcome/Landing API endpoint."""
    return {
        "platform": "Chennai Petroleum Corporation Limited (CPCL)",
        "system": "GeM Procurement Bid Compliance Verification Platform",
        "status": "Operational",
        "api_key_configured": is_api_key_valid(),
        "endpoints": {
            "individual_verification": ["/verify/gst", "/verify/udyam", "/verify/epfo"],
            "unified_verification": "/verify/bid",
            "mock_database": "/mock-records/{type}",
            "demo_ui": "/ui",
            "docs": "/docs",
        },
    }


@app.get("/health", response_model=HealthResponse)
def health_check():
    """Performs health check on service and API dependencies."""
    return {
        "status": "healthy",
        "gemini_api_active": is_api_key_valid(),
        "storage": {
            "gstn_db_loaded": len(load_json_db("gstn_records.json")) > 0,
            "udyam_db_loaded": len(load_json_db("udyam_records.json")) > 0,
            "epfo_db_loaded": len(load_json_db("epfo_records.json")) > 0,
        },
    }


@app.post(
    "/verify/gst",
    response_model=VerificationResult,
    responses={400: {"model": ErrorResponse}, 413: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    dependencies=[Depends(require_api_key)],
)
async def verify_gst_endpoint(file: UploadFile = File(...)):
    """Verifies a single GST Certificate PDF file against the GSTN database."""
    _assert_pdf_filename(file, "GST Certificate")
    try:
        pdf_bytes = await _read_upload_within_limit(file)
        extracted = extract_gst_details(pdf_bytes)
        return verify_gst_record(extracted)
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Unexpected error verifying GST certificate")
        raise HTTPException(status_code=500, detail=f"Failed to process GST Certificate: {str(e)}")


@app.post(
    "/verify/udyam",
    response_model=VerificationResult,
    responses={400: {"model": ErrorResponse}, 413: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    dependencies=[Depends(require_api_key)],
)
async def verify_udyam_endpoint(file: UploadFile = File(...)):
    """Verifies a single Udyam Registration Certificate PDF file against the Udyam database."""
    _assert_pdf_filename(file, "Udyam Certificate")
    try:
        pdf_bytes = await _read_upload_within_limit(file)
        extracted = extract_udyam_details(pdf_bytes)
        return verify_udyam_record(extracted)
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Unexpected error verifying Udyam certificate")
        raise HTTPException(status_code=500, detail=f"Failed to process Udyam Certificate: {str(e)}")


@app.post(
    "/verify/epfo",
    response_model=VerificationResult,
    responses={400: {"model": ErrorResponse}, 413: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    dependencies=[Depends(require_api_key)],
)
async def verify_epfo_endpoint(file: UploadFile = File(...)):
    """Verifies a single EPFO Establishment Certificate PDF file against the EPFO database."""
    _assert_pdf_filename(file, "EPFO Certificate")
    try:
        pdf_bytes = await _read_upload_within_limit(file)
        extracted = extract_epfo_details(pdf_bytes)
        return verify_epfo_record(extracted)
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Unexpected error verifying EPFO certificate")
        raise HTTPException(status_code=500, detail=f"Failed to process EPFO Certificate: {str(e)}")


@app.post(
    "/verify/bid",
    response_model=UnifiedBidReport,
    responses={400: {"model": ErrorResponse}, 413: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    dependencies=[Depends(require_api_key)],
)
async def verify_unified_bid_endpoint(
    gst_file: Optional[UploadFile] = File(None),
    udyam_file: Optional[UploadFile] = File(None),
    epfo_file: Optional[UploadFile] = File(None),
):
    """
    Unified Endpoint for GeM compliance checks.
    Accepts up to three PDF files (GST, Udyam, EPFO), extracts details from each,
    cross-references names across files, checks statuses against mock databases,
    and returns a definitive compliance certificate.
    """
    if not gst_file and not udyam_file and not epfo_file:
        raise HTTPException(
            status_code=400,
            detail="At least one compliance document (GST, Udyam, or EPFO) must be uploaded.",
        )

    gst_res = udyam_res = epfo_res = None

    if gst_file:
        _assert_pdf_filename(gst_file, "GST Certificate")
        try:
            pdf_bytes = await _read_upload_within_limit(gst_file)
            gst_res = verify_gst_record(extract_gst_details(pdf_bytes))
        except HTTPException:
            raise
        except ValueError as e:
            raise HTTPException(status_code=400, detail=f"GST Certificate: {str(e)}")
        except Exception as e:
            logger.exception("Unexpected error verifying GST certificate")
            raise HTTPException(status_code=500, detail=f"Failed to process GST Certificate: {str(e)}")

    if udyam_file:
        _assert_pdf_filename(udyam_file, "Udyam Certificate")
        try:
            pdf_bytes = await _read_upload_within_limit(udyam_file)
            udyam_res = verify_udyam_record(extract_udyam_details(pdf_bytes))
        except HTTPException:
            raise
        except ValueError as e:
            raise HTTPException(status_code=400, detail=f"Udyam Certificate: {str(e)}")
        except Exception as e:
            logger.exception("Unexpected error verifying Udyam certificate")
            raise HTTPException(status_code=500, detail=f"Failed to process Udyam Certificate: {str(e)}")

    if epfo_file:
        _assert_pdf_filename(epfo_file, "EPFO Certificate")
        try:
            pdf_bytes = await _read_upload_within_limit(epfo_file)
            epfo_res = verify_epfo_record(extract_epfo_details(pdf_bytes))
        except HTTPException:
            raise
        except ValueError as e:
            raise HTTPException(status_code=400, detail=f"EPFO Certificate: {str(e)}")
        except Exception as e:
            logger.exception("Unexpected error verifying EPFO certificate")
            raise HTTPException(status_code=500, detail=f"Failed to process EPFO Certificate: {str(e)}")

    return generate_unified_bid_compliance_report(gst_res, udyam_res, epfo_res)


@app.get("/mock-records/{type}", dependencies=[Depends(require_api_key)])
def get_mock_records(type: str):
    """Retrieve dummy/mock portal records for reference/testing."""
    files = {"gst": "gstn_records.json", "udyam": "udyam_records.json", "epfo": "epfo_records.json"}
    if type not in files:
        raise HTTPException(status_code=404, detail="Invalid record type. Must be one of 'gst', 'udyam', or 'epfo'.")
    return load_json_db(files[type])
