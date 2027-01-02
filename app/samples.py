"""Sample certificates used by the public demo.

Recruiters opening the live demo will not have real GST, Udyam, or EPFO
PDFs. These fixtures match the mock registries so the UI can run a full
verification with one click. They are generated in memory with PyMuPDF.
"""
from typing import Dict, List, TypedDict

import pymupdf


class SampleDoc(TypedDict):
    id: str
    filename: str
    kind: str
    title: str
    lines: List[str]


class SampleScenario(TypedDict):
    id: str
    title: str
    summary: str
    expected_status: str
    files: Dict[str, str]


SAMPLE_DOCS: Dict[str, SampleDoc] = {
    "super-mech-gst": {
        "id": "super-mech-gst",
        "filename": "super-mech-gst.pdf",
        "kind": "gst",
        "title": "Super Mech GST certificate (Active)",
        "lines": [
            "Government of India",
            "Form GST REG-06 Registration Certificate",
            "Registration Number: 33ABCDE1234F1Z5",
            "Legal Name: Super Mech Engineers Chennai Private Limited",
            "Trade Name: Super Mech Engineers",
            "Status: Active",
            "State: Tamil Nadu",
        ],
    },
    "super-mech-udyam": {
        "id": "super-mech-udyam",
        "filename": "super-mech-udyam.pdf",
        "kind": "udyam",
        "title": "Super Mech Udyam certificate (Active)",
        "lines": [
            "UDYAM REGISTRATION CERTIFICATE",
            "UDYAM REGISTRATION NUMBER: UDYAM-TN-01-0012345",
            "NAME OF ENTERPRISE: Super Mech Engineers Chennai Private Limited",
            "MAJOR ACTIVITY: Manufacturing",
            "ENTERPRISE TYPE: Small",
        ],
    },
    "super-mech-epfo": {
        "id": "super-mech-epfo",
        "filename": "super-mech-epfo.pdf",
        "kind": "epfo",
        "title": "Super Mech EPFO certificate (Active)",
        "lines": [
            "EMPLOYEES' PROVIDENT FUND ORGANISATION",
            "Establishment ID: TNMAS0012345000",
            "Name of Establishment: Super Mech Engineers Chennai Private Limited",
            "Status: Active",
        ],
    },
    "apex-gst": {
        "id": "apex-gst",
        "filename": "apex-boiler-gst.pdf",
        "kind": "gst",
        "title": "Apex Boiler GST certificate (Suspended)",
        "lines": [
            "Government of India",
            "Form GST REG-06 Registration Certificate",
            "Registration Number: 33EFGHI9012J1Z0",
            "Legal Name: Apex Boiler Services Ltd",
            "Trade Name: Apex Boilers",
            "Status: Suspended",
            "State: Tamil Nadu",
        ],
    },
    "western-udyam": {
        "id": "western-udyam",
        "filename": "western-piping-udyam.pdf",
        "kind": "udyam",
        "title": "Western Piping Udyam certificate (Active)",
        "lines": [
            "UDYAM REGISTRATION CERTIFICATE",
            "UDYAM REGISTRATION NUMBER: UDYAM-MH-12-0054321",
            "NAME OF ENTERPRISE: Western Piping Solutions Private Limited",
            "MAJOR ACTIVITY: Manufacturing",
            "ENTERPRISE TYPE: Medium",
        ],
    },
}

SAMPLE_SCENARIOS: Dict[str, SampleScenario] = {
    "compliant": {
        "id": "compliant",
        "title": "Compliant bid",
        "summary": "GST, Udyam, and EPFO certificates for Super Mech Engineers, all active and matching.",
        "expected_status": "COMPLIANT",
        "files": {
            "gst": "super-mech-gst",
            "udyam": "super-mech-udyam",
            "epfo": "super-mech-epfo",
        },
    },
    "suspended": {
        "id": "suspended",
        "title": "Suspended GST registration",
        "summary": "Apex Boiler Services submits a GST certificate whose registry status is Suspended.",
        "expected_status": "NON_COMPLIANT",
        "files": {"gst": "apex-gst"},
    },
    "mismatch": {
        "id": "mismatch",
        "title": "Name mismatch across documents",
        "summary": "A Super Mech GST certificate is paired with a Western Piping Udyam certificate.",
        "expected_status": "NON_COMPLIANT",
        "files": {
            "gst": "super-mech-gst",
            "udyam": "western-udyam",
        },
    },
}


def render_sample_pdf(doc_id: str) -> bytes:
    sample = SAMPLE_DOCS[doc_id]
    doc = pymupdf.open()
    page = doc.new_page()
    y = 56
    for line in sample["lines"]:
        page.insert_text((50, y), line, fontsize=12)
        y += 22
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def list_sample_catalog() -> dict:
    return {
        "documents": [
            {
                "id": doc["id"],
                "filename": doc["filename"],
                "kind": doc["kind"],
                "title": doc["title"],
                "download_url": f"/demo/samples/{doc['id']}.pdf",
            }
            for doc in SAMPLE_DOCS.values()
        ],
        "scenarios": list(SAMPLE_SCENARIOS.values()),
        "note": "These certificates are synthetic demo documents. They are not government-issued records.",
    }
