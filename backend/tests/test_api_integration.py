"""Tests d'intégration API Flask : upload, validation, analyse, filtres, explorateur et exports CSV/PDF."""

import io
from pathlib import Path

from app import create_app
from app.config import TestingConfig


SAMPLES_DIR = Path(__file__).resolve().parent.parent.parent / "sample_logs"


def _make_client(tmp_path):
    class LocalTestConfig(TestingConfig):
        UPLOAD_FOLDER = tmp_path / "uploads"
        PROCESSED_FOLDER = tmp_path / "processed"
        REPORTS_FOLDER = tmp_path / "reports"

    app = create_app(LocalTestConfig)
    return app.test_client()


def test_upload_validation_rejects_empty_binary_and_bad_extension(tmp_path):
    client = _make_client(tmp_path)

    # 1. Fichier vide
    empty_bytes = (SAMPLES_DIR / "empty.log").read_bytes()
    resp = client.post(
        "/api/upload",
        data={"file": (io.BytesIO(empty_bytes), "empty.log")},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 400
    assert "vide" in resp.get_json()["message"].lower()

    # 2. Extension interdite
    resp_ext = client.post(
        "/api/upload",
        data={"file": (io.BytesIO(b"hello"), "malware.exe")},
        content_type="multipart/form-data",
    )
    assert resp_ext.status_code == 400
    assert "extension" in resp_ext.get_json()["message"].lower()

    # 3. Fichier binaire déguisé en .log
    resp_bin = client.post(
        "/api/upload",
        data={"file": (io.BytesIO(b"\x00\x01\x02\xff\xfe\x00binary"), "bad.log")},
        content_type="multipart/form-data",
    )
    assert resp_bin.status_code == 400
    assert "binaires" in resp_bin.get_json()["message"].lower()


def test_full_end_to_end_pipeline_filter_explorer_and_exports(tmp_path):
    client = _make_client(tmp_path)

    # 1. Upload d'apache_combined.log
    raw_bytes = (SAMPLES_DIR / "apache_combined.log").read_bytes()
    up_resp = client.post(
        "/api/upload",
        data={"file": (io.BytesIO(raw_bytes), "apache_combined.log")},
        content_type="multipart/form-data",
    )
    assert up_resp.status_code == 201
    up_data = up_resp.get_json()
    file_id = up_data["metadata"]["file_id"]
    assert up_data["format_detection"]["detected_format"] == "apache_combined"

    # 2. Lancement de l'analyse
    run_resp = client.post("/api/analysis/run", json={"file_id": file_id})
    assert run_resp.status_code == 201
    analysis = run_resp.get_json()["analysis"]
    analysis_id = analysis["analysis_id"]
    assert analysis["general_stats"]["total_requests"] == 24
    assert analysis["user_agent_analysis"]["available"] is True

    # 3. Filtrage par code HTTP 404
    flt_resp = client.get(f"/api/analysis/{analysis_id}?status_codes=404")
    assert flt_resp.status_code == 200
    flt_analysis = flt_resp.get_json()["analysis"]
    assert flt_analysis["general_stats"]["total_requests"] == 2

    # 4. Explorateur de logs (recherche + pagination + tri)
    exp_resp = client.get(f"/api/analysis/{analysis_id}/logs?q=Googlebot&page=1&page_size=10")
    assert exp_resp.status_code == 200
    exp_data = exp_resp.get_json()
    assert exp_data["pagination"]["total_items"] == 3
    assert all(r["client_id"].startswith("client_") for r in exp_data["records"])

    # 5. Export CSV filtré (vérifie anonymisation et cohérence avec q=404)
    csv_resp = client.get(f"/api/export/{analysis_id}/csv?q=404")
    assert csv_resp.status_code == 200
    csv_text = csv_resp.data.decode("utf-8-sig")
    assert "identifiant_client_anonymise" in csv_text
    assert "/page-obsolete.html" in csv_text
    assert "/introuvable-123" in csv_text
    assert "192.168.10.14" not in csv_text
    assert "66.249.66.1" not in csv_text

    # 6. Export PDF complet
    pdf_resp = client.get(f"/api/export/{analysis_id}/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.data.startswith(b"%PDF")
    assert len(pdf_resp.data) > 5000


def test_samples_endpoints_and_custom_test_endpoint(tmp_path):
    client = _make_client(tmp_path)

    list_resp = client.get("/api/samples")
    assert list_resp.status_code == 200
    sample_names = {s["name"] for s in list_resp.get_json()["samples"]}
    assert "nginx_access.log" in sample_names
    assert "custom_pipe.log" in sample_names

    load_resp = client.post("/api/upload/sample/custom_pipe.log")
    assert load_resp.status_code == 201
    file_id = load_resp.get_json()["metadata"]["file_id"]

    test_custom = client.post(
        "/api/upload/test-custom",
        json={
            "file_id": file_id,
            "format_type": "custom_delimited",
            "custom_config": {
                "delimiter": "|",
                "has_header": True,
                "field_mapping": ["timestamp", "ip", "method", "url", "status", "size", "user_agent"],
            },
        },
    )
    assert test_custom.status_code == 200
    assert test_custom.get_json()["matched_lines"] == 6
