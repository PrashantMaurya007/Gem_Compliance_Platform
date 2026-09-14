import fitz  # PyMuPDF
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="session")
def client():
    return TestClient(app)


def _make_pdf(lines: list) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    y = 50
    for line in lines:
        page.insert_text((50, y), line)
        y += 20
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


@pytest.fixture
def gst_pdf_valid():
    return _make_pdf([
        "Government of India",
        "Form GST REG-06 Registration Certificate",
        "Registration Number: 33ABCDE1234F1Z5",
        "Legal Name: Super Mech Engineers Chennai Private Limited",
        "Trade Name: Super Mech Engineers",
        "Status: Active",
        "State: Tamil Nadu",
    ])


@pytest.fixture
def gst_pdf_suspended():
    return _make_pdf([
        "Government of India",
        "Form GST REG-06 Registration Certificate",
        "Registration Number: 33EFGHI9012J1Z0",
        "Legal Name: Apex Boiler Services Ltd",
        "Trade Name: Apex Boilers",
        "Status: Suspended",
    ])


@pytest.fixture
def udyam_pdf_valid():
    return _make_pdf([
        "UDYAM REGISTRATION CERTIFICATE",
        "UDYAM REGISTRATION NUMBER: UDYAM-TN-01-0012345",
        "NAME OF ENTERPRISE: Super Mech Engineers Chennai Private Limited",
        "MAJOR ACTIVITY: Manufacturing",
        "ENTERPRISE TYPE: Small",
    ])


@pytest.fixture
def epfo_pdf_valid():
    return _make_pdf([
        "EMPLOYEES' PROVIDENT FUND ORGANISATION",
        "Establishment ID: TNMAS0012345000",
        "Name of Establishment: Super Mech Engineers Chennai Private Limited",
        "Status: Active",
    ])


@pytest.fixture
def epfo_pdf_inactive():
    return _make_pdf([
        "EMPLOYEES' PROVIDENT FUND ORGANISATION",
        "Establishment ID: TNMAS0099999000",
        "Name of Establishment: Apex Boiler Services Ltd",
        "Status: Inactive",
    ])
