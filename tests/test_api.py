def test_root_redirects_to_demo_ui(client):
    res = client.get("/", follow_redirects=False)
    assert res.status_code in (302, 307)
    assert res.headers["location"] == "/ui/"


def test_api_info(client):
    res = client.get("/api")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "Operational"
    assert "api_key_configured" in body
    assert body["endpoints"]["demo_ui"] == "/ui/"


def test_demo_ui_loads(client):
    res = client.get("/ui/")
    assert res.status_code == 200
    assert "Bid Compliance Console" in res.text
    assert "SECRET_API_KEY_PLACEHOLDER" not in res.text


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["storage"]["gstn_db_loaded"] is True
    assert body["storage"]["udyam_db_loaded"] is True
    assert body["storage"]["epfo_db_loaded"] is True
    assert body["extraction_mode"] in {"gemini", "regex"}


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
    """Regression test: inactive EPFO establishments must be flagged."""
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


def test_sample_catalog_and_download(client):
    res = client.get("/demo/samples")
    assert res.status_code == 200
    body = res.json()
    assert len(body["documents"]) >= 3
    assert {scenario["id"] for scenario in body["scenarios"]} == {"compliant", "suspended", "mismatch"}

    pdf = client.get("/demo/samples/super-mech-gst.pdf")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"].startswith("application/pdf")
    assert pdf.content.startswith(b"%PDF")

    missing = client.get("/demo/samples/not-a-real-doc.pdf")
    assert missing.status_code == 404


def test_demo_scenarios(client):
    compliant = client.post("/demo/run/compliant")
    assert compliant.status_code == 200
    assert compliant.json()["overall_status"] == "COMPLIANT"

    suspended = client.post("/demo/run/suspended")
    assert suspended.status_code == 200
    suspended_body = suspended.json()
    assert suspended_body["overall_status"] == "NON_COMPLIANT"
    assert any("Suspended" in reason for reason in suspended_body["reasons"])

    mismatch = client.post("/demo/run/mismatch")
    assert mismatch.status_code == 200
    assert mismatch.json()["overall_status"] == "NON_COMPLIANT"

    unknown = client.post("/demo/run/does-not-exist")
    assert unknown.status_code == 404
