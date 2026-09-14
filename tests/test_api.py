def test_root(client):
    res = client.get("/")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "Operational"
    assert "api_key_configured" in body


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["storage"]["gstn_db_loaded"] is True
    assert body["storage"]["udyam_db_loaded"] is True
    assert body["storage"]["epfo_db_loaded"] is True


def test_gst_verification_compliant(client, gst_pdf_valid):
    res = client.post("/verify/gst", files={"file": ("gst.pdf", gst_pdf_valid, "application/pdf")})
    assert res.status_code == 200
    assert res.json()["status"] == "COMPLIANT"


def test_gst_verification_suspended_is_non_compliant(client, gst_pdf_suspended):
    res = client.post("/verify/gst", files={"file": ("gst.pdf", gst_pdf_suspended, "application/pdf")})
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "NON_COMPLIANT"
    assert body["checks"]["status_active"] is False


def test_udyam_verification_compliant(client, udyam_pdf_valid):
    res = client.post("/verify/udyam", files={"file": ("udyam.pdf", udyam_pdf_valid, "application/pdf")})
    assert res.status_code == 200
    assert res.json()["status"] == "COMPLIANT"


def test_epfo_verification_compliant(client, epfo_pdf_valid):
    res = client.post("/verify/epfo", files={"file": ("epfo.pdf", epfo_pdf_valid, "application/pdf")})
    assert res.status_code == 200
    assert res.json()["status"] == "COMPLIANT"


def test_epfo_verification_inactive_is_non_compliant(client, epfo_pdf_inactive):
    """Regression test for the original bug: the regex fallback's status
    parser always returned 'Active' no matter what the certificate said,
    so a genuinely inactive EPFO establishment could never be flagged."""
    res = client.post("/verify/epfo", files={"file": ("epfo.pdf", epfo_pdf_inactive, "application/pdf")})
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "NON_COMPLIANT"
    assert body["checks"]["status_active"] is False


def test_reject_non_pdf(client):
    res = client.post("/verify/gst", files={"file": ("gst.txt", b"not a pdf", "text/plain")})
    assert res.status_code == 400


def test_reject_pdf_with_bad_content(client):
    res = client.post("/verify/gst", files={"file": ("gst.pdf", b"not really a pdf", "application/pdf")})
    assert res.status_code == 400


def test_unified_bid_all_valid_is_compliant(client, gst_pdf_valid, udyam_pdf_valid, epfo_pdf_valid):
    res = client.post(
        "/verify/bid",
        files={
            "gst_file": ("gst.pdf", gst_pdf_valid, "application/pdf"),
            "udyam_file": ("udyam.pdf", udyam_pdf_valid, "application/pdf"),
            "epfo_file": ("epfo.pdf", epfo_pdf_valid, "application/pdf"),
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["overall_status"] == "COMPLIANT"


def test_unified_bid_mismatched_names_is_non_compliant(client, gst_pdf_suspended, udyam_pdf_valid):
    res = client.post(
        "/verify/bid",
        files={
            "gst_file": ("gst.pdf", gst_pdf_suspended, "application/pdf"),
            "udyam_file": ("udyam.pdf", udyam_pdf_valid, "application/pdf"),
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["overall_status"] == "NON_COMPLIANT"
    assert len(body["reasons"]) > 0


def test_unified_bid_requires_at_least_one_file(client):
    res = client.post("/verify/bid", files={})
    assert res.status_code == 400


def test_mock_records_endpoint(client):
    res = client.get("/mock-records/gst")
    assert res.status_code == 200
    assert len(res.json()) > 0

    res = client.get("/mock-records/bogus")
    assert res.status_code == 404
