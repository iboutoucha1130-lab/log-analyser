"""Tests unitaires : détection automatique de format et moteur de parsing."""

from pathlib import Path
import pytest

from app.services.format_detector import FormatDetector
from app.services.log_parser import CustomFormatConfigError, LogParser


SAMPLES_DIR = Path(__file__).resolve().parent.parent.parent / "sample_logs"


def test_detect_apache_combined():
    lines = (SAMPLES_DIR / "apache_combined.log").read_text(encoding="utf-8").splitlines()
    result = FormatDetector().detect(lines, filename="apache_combined.log")
    assert result["detected_format"] == "apache_combined"
    assert result["confidence"] == 100.0
    assert result["reliable"] is True
    assert "user_agent" in result["detected_fields"]
    assert "referrer" in result["detected_fields"]


def test_detect_apache_common():
    lines = (SAMPLES_DIR / "apache_common.log").read_text(encoding="utf-8").splitlines()
    result = FormatDetector().detect(lines, filename="apache_common.log")
    assert result["detected_format"] == "apache_common"
    assert result["confidence"] == 100.0
    assert "user_agent" not in result["detected_fields"]


def test_detect_nginx_extended():
    lines = (SAMPLES_DIR / "nginx_access.log").read_text(encoding="utf-8").splitlines()
    result = FormatDetector().detect(lines, filename="nginx_access.log")
    assert result["detected_format"] == "nginx_combined"
    assert result["confidence"] == 100.0
    assert "request_time" in result["detected_fields"]


def test_detect_custom_pipe_delimited():
    lines = (SAMPLES_DIR / "custom_pipe.log").read_text(encoding="utf-8").splitlines()
    result = FormatDetector().detect(lines, filename="custom_pipe.log")
    assert result["detected_format"] == "custom_delimited"
    assert result["reliable"] is True
    assert result["custom_suggestion"]["delimiter"] == "|"
    assert result["custom_suggestion"]["has_header"] is True


def test_detect_unknown_format_returns_guidance():
    lines = [
        "ceci n'est pas un log http valide",
        "encore une ligne totalement libre sans structure",
        "troisième ligne sans motif",
    ]
    result = FormatDetector().detect(lines, filename="inconnu.log")
    assert result["detected_format"] == "unknown"
    assert result["reliable"] is False
    assert result["confidence"] == 0.0
    assert len(result["limitations"]) > 0


def test_parse_custom_regex_and_reject_redos():
    parser = LogParser()
    lines = [
        '10.0.0.1 [2026-12-03T10:00:00Z] GET /api/ping 200 128',
        '10.0.0.2 [2026-12-03T10:01:00Z] POST /api/data 404 64',
    ]
    parsed = parser.parse_lines(
        lines,
        "custom_regex",
        {
            "regex": r'^(?P<ip>\S+)\s+\[(?P<timestamp>[^\]]+)\]\s+(?P<method>\w+)\s+(?P<url>\S+)\s+(?P<status>\d{3})\s+(?P<size>\S+)$'
        },
    )
    assert len(parsed["records"]) == 2
    assert parsed["records"][0]["parsed_ok"] is True
    assert parsed["records"][1]["status_raw"] == "404"

    with pytest.raises(CustomFormatConfigError):
        parser.parse_lines(lines, "custom_regex", {"regex": r"^(a+)+$"})
