from contextlib import asynccontextmanager
from pathlib import Path
from typing import Callable, Optional

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse, Response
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
from app.rate_limit import limit_public_requests
from app.samples import SAMPLE_DOCS, SAMPLE_SCENARIOS, list_sample_catalog, render_sample_pdf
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

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    if not is_api_key_valid():
        logger.warning(
            "GOOGLE_API_KEY is not set/valid — extraction will use the regex fallback parser only."
        )
    if not settings.REQUIRE_API_KEY:
        logger.warning(
            "REQUIRE_API_KEY is disabled — verification endpoints are open. Set API_KEY in the "
            "environment before deploying this anywhere that is not a public demo."
        )
    yield


app = FastAPI(
    title="CPCL GeM Bid Compliance Verification Platform",
    description=(
        "Automated GSTIN, Udyam, and EPFO verification platform for "
        "Chennai Petroleum Corporation Limited procurement."
    ),
    version="2.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.mount("/ui", StaticFiles(directory=str(STATIC_DIR), html=True), name="ui")


async def _read_upload_within_limit(file: UploadFile) -> bytes:
    """Read an upload while enforcing MAX_FILE_SIZE_MB without trusting Content-Length."""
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


async def _verify_uploaded_pdf(
    file: UploadFile,
    label: str,
    extractor: Callable,
    verifier: Callable,
) -> dict:
    _assert_pdf_filename(file, label)
    try:
        pdf_bytes = await _read_upload_within_limit(file)
        return verifier(extractor(pdf_bytes))
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"{label}: {e}") from e
    except Exception:
        logger.exception("Unexpected error verifying %s", label)
        raise HTTPException(status_code=500, detail=f"Failed to process {label}.") from None


@app.get("/", include_in_schema=False)
@app.head("/", include_in_schema=False)
def read_root():
    """Send visitors to the demo console."""
    return RedirectResponse(url="/ui/")


@app.api_route("/favicon.ico", methods=["GET", "HEAD"], include_in_schema=False)
@app.api_route("/favicon.svg", methods=["GET", "HEAD"], include_in_schema=False)
def favicon():
    return FileResponse(STATIC_DIR / "favicon.svg", media_type="image/svg+xml")


@app.api_route("/og.jpg", methods=["GET", "HEAD"], include_in_schema=False)
def open_graph_image():
    return FileResponse(STATIC_DIR / "og.jpg", media_type="image/jpeg")


@app.get("/api", response_model=RootResponse)
def api_info():
    """Return platform info, operational status, and available endpoints."""
    return {
        "platform": "Chennai Petroleum Corporation Limited (CPCL)",
        "system": "GeM Procurement Bid Compliance Verification Platform",
        "status": "Operational",
        "api_key_configured": is_api_key_valid(),
        "endpoints": {
            "individual_verification": ["/verify/gst", "/verify/udyam", "/verify/epfo"],
            "unified_verification": "/verify/bid",
            "mock_database": "/mock-records/{type}",
            "demo_ui": "/ui/",
            "sample_certificates": "/demo/samples",
            "docs": "/docs",
        },
    }


@app.get("/health", response_model=HealthResponse)
def health_check():
    """Liveness check plus dependency status."""
    gemini_active = is_api_key_valid()
    return {
        "status": "healthy",
        "gemini_api_active": gemini_active,
        "extraction_mode": "gemini" if gemini_active else "regex",
        "storage": {
            "gstn_db_loaded": len(load_json_db("gstn_records.json")) > 0,
            "udyam_db_loaded": len(load_json_db("udyam_records.json")) > 0,
            "epfo_db_loaded": len(load_json_db("epfo_records.json")) > 0,
        },
    }


@app.get("/demo/samples")
def demo_samples():
    """List synthetic certificates and one-click scenarios for the public demo."""
    return list_sample_catalog()


@app.get("/demo/samples/{doc_id}.pdf")
def download_sample_pdf(doc_id: str):
    if doc_id not in SAMPLE_DOCS:
        raise HTTPException(status_code=404, detail="Unknown sample certificate.")
    pdf_bytes = render_sample_pdf(doc_id)
    filename = SAMPLE_DOCS[doc_id]["filename"]
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post(
    "/demo/run/{scenario_id}",
    response_model=UnifiedBidReport,
    dependencies=[Depends(limit_public_requests)],
)
def run_demo_scenario(scenario_id: str):
    """Run a canned bid so the demo works without uploading real certificates."""
    scenario = SAMPLE_SCENARIOS.get(scenario_id)
    if not scenario:
        raise HTTPException(status_code=404, detail="Unknown demo scenario.")

    gst_res = udyam_res = epfo_res = None
    files = scenario["files"]
    if "gst" in files:
        gst_res = verify_gst_record(extract_gst_details(render_sample_pdf(files["gst"])))
    if "udyam" in files:
        udyam_res = verify_udyam_record(extract_udyam_details(render_sample_pdf(files["udyam"])))
    if "epfo" in files:
        epfo_res = verify_epfo_record(extract_epfo_details(render_sample_pdf(files["epfo"])))
    return generate_unified_bid_compliance_report(gst_res, udyam_res, epfo_res)


@app.post(
    "/verify/gst",
    response_model=VerificationResult,
    responses={400: {"model": ErrorResponse}, 413: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    dependencies=[Depends(require_api_key), Depends(limit_public_requests)],
)
async def verify_gst_endpoint(file: UploadFile = File(...)):
    """Verify a single GST Certificate PDF against the GSTN mock database."""
    return await _verify_uploaded_pdf(file, "GST Certificate", extract_gst_details, verify_gst_record)


@app.post(
    "/verify/udyam",
    response_model=VerificationResult,
    responses={400: {"model": ErrorResponse}, 413: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    dependencies=[Depends(require_api_key), Depends(limit_public_requests)],
)
async def verify_udyam_endpoint(file: UploadFile = File(...)):
    """Verify a single Udyam Registration Certificate PDF against the Udyam mock database."""
    return await _verify_uploaded_pdf(file, "Udyam Certificate", extract_udyam_details, verify_udyam_record)


@app.post(
    "/verify/epfo",
    response_model=VerificationResult,
    responses={400: {"model": ErrorResponse}, 413: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    dependencies=[Depends(require_api_key), Depends(limit_public_requests)],
)
async def verify_epfo_endpoint(file: UploadFile = File(...)):
    """Verify a single EPFO Establishment Certificate PDF against the EPFO mock database."""
    return await _verify_uploaded_pdf(file, "EPFO Certificate", extract_epfo_details, verify_epfo_record)


@app.post(
    "/verify/bid",
    response_model=UnifiedBidReport,
    responses={400: {"model": ErrorResponse}, 413: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    dependencies=[Depends(require_api_key), Depends(limit_public_requests)],
)
async def verify_unified_bid_endpoint(
    gst_file: Optional[UploadFile] = File(None),
    udyam_file: Optional[UploadFile] = File(None),
    epfo_file: Optional[UploadFile] = File(None),
):
    """Verify up to three certificates and return a unified compliance report."""
    if not gst_file and not udyam_file and not epfo_file:
        raise HTTPException(
            status_code=400,
            detail="At least one compliance document (GST, Udyam, or EPFO) must be uploaded.",
        )

    gst_res = udyam_res = epfo_res = None
    if gst_file and gst_file.filename:
        gst_res = await _verify_uploaded_pdf(gst_file, "GST Certificate", extract_gst_details, verify_gst_record)
    if udyam_file and udyam_file.filename:
        udyam_res = await _verify_uploaded_pdf(
            udyam_file, "Udyam Certificate", extract_udyam_details, verify_udyam_record
        )
    if epfo_file and epfo_file.filename:
        epfo_res = await _verify_uploaded_pdf(epfo_file, "EPFO Certificate", extract_epfo_details, verify_epfo_record)

    if not gst_res and not udyam_res and not epfo_res:
        raise HTTPException(
            status_code=400,
            detail="At least one compliance document (GST, Udyam, or EPFO) must be uploaded.",
        )

    return generate_unified_bid_compliance_report(gst_res, udyam_res, epfo_res)


@app.get("/mock-records/{record_type}", dependencies=[Depends(require_api_key)])
def get_mock_records(record_type: str):
    """Retrieve mock portal records for reference and testing."""
    files = {"gst": "gstn_records.json", "udyam": "udyam_records.json", "epfo": "epfo_records.json"}
    if record_type not in files:
        raise HTTPException(status_code=404, detail="Invalid record type. Must be one of 'gst', 'udyam', or 'epfo'.")
    return load_json_db(files[record_type])
