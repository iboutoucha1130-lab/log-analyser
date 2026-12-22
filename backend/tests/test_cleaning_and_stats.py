"""Tests unitaires : nettoyage, anonymisation, indicateurs statistiques et anomalies."""

from pathlib import Path

from app.services.data_cleaner import DataCleaner
from app.services.interpretation_engine import InterpretationEngine
from app.services.log_parser import LogParser
from app.services.resource_analyzer import ResourceAnalyzer
from app.services.stats_calculator import StatsCalculator
from app.services.status_analyzer import StatusAnalyzer
from app.services.traffic_analyzer import TrafficAnalyzer
from app.services.user_agent_analyzer import UserAgentAnalyzer
from app.utils.anonymizer import IpAnonymizer


SAMPLES_DIR = Path(__file__).resolve().parent.parent.parent / "sample_logs"


def test_cleaning_mixed_errors_and_anomalies(tmp_path):
    lines = (SAMPLES_DIR / "mixed_errors_anomalies.log").read_text(encoding="utf-8").splitlines()
    parsed = LogParser().parse_lines(lines, "apache_combined")
    anonymizer = IpAnonymizer(tmp_path)
    cleaned = DataCleaner(anonymizer).clean(parsed, deduplicate_exact_lines=True)

    q = cleaned["quality_summary"]
    df_valid = cleaned["df_valid"]

    # 22 lignes originales :
    # - 1 doublon exact (ligne 2)
    # - 1 ligne corrompue (ligne 3)
    # - 1 ligne vide (ligne 4)
    # - 1 timestamp invalide (ligne 5)
    # - 1 code statut hors plage 999 (ligne 6)
    # => 5 lignes écartées, 17 valides !
    assert q["total_original_lines"] == 22
    assert q["duplicates_detected"] == 1
    assert q["duplicates_removed"] == 1
    assert q["discarded_records"] == 5
    assert q["valid_records"] == 17
    assert q["invalid_records"] == 4
    assert q["anonymization_applied"] is True

    # Vérifie qu'aucune IP brute n'est stockée dans client_id et que le '-' en taille reste NaN
    assert all(str(cid).startswith("client_") for cid in df_valid["client_id"].dropna())
    assert not any("192.168." in str(cid) for cid in df_valid["client_id"].dropna())
    assert df_valid["size"].isna().sum() == 1

    # Vérifie les analyseurs et la détection d'anomalies
    stats = StatsCalculator().calculate(df_valid)
    traffic = TrafficAnalyzer().analyze(df_valid)
    status = StatusAnalyzer().analyze(df_valid)

    assert stats["total_requests"] == 17
    assert stats["client_error_requests"] == 11
    assert stats["server_error_requests"] == 4
    assert stats["successful_requests"] == 2

    # Seuls les codes présents (200, 404, 500, 502, 503) doivent apparaître
    present_codes = {item["code"] for item in status["status_distribution"]}
    assert present_codes == {200, 404, 500, 502, 503}

    anom_types = {a["type"] for a in traffic["anomalies"]}
    assert "server_error_burst" in anom_types
    assert "client_4xx_concentration" in anom_types


def test_common_log_format_has_no_fabricated_user_agents(tmp_path):
    lines = (SAMPLES_DIR / "apache_common.log").read_text(encoding="utf-8").splitlines()
    parsed = LogParser().parse_lines(lines, "apache_common")
    cleaned = DataCleaner(IpAnonymizer(tmp_path)).clean(parsed)
    df = cleaned["df_valid"]

    ua = UserAgentAnalyzer().analyze(df)
    assert ua["available"] is False
    assert ua["browsers"] == []

    stats = StatsCalculator().calculate(df)
    assert stats["referrers_summary"]["available"] is False
    assert stats["total_requests"] == 10

    # La ligne 10 a '-' en taille -> moyenne calculée sur 9 tailles valides uniquement
    assert stats["size_valid_count"] == 9


def test_large_dataset_performance_and_interpretations(tmp_path):
    # Génère 3 000 lignes synthétiques Apache Combined
    base_lines = [
        f'10.0.{i % 20}.{(i % 250) + 1} - - [04/Dec/2026:{(i % 24):02d}:{(i % 60):02d}:00 +0000] "GET /page-{i % 15} HTTP/1.1" {200 if i % 10 else 404} {1024 + (i % 5000)} "-" "Mozilla/5.0 (Windows NT 10.0) Chrome/131.0"'
        for i in range(3000)
    ]
    parsed = LogParser().parse_lines(base_lines, "apache_combined")
    cleaned = DataCleaner(IpAnonymizer(tmp_path)).clean(parsed, deduplicate_exact_lines=False)
    df = cleaned["df_valid"]

    assert len(df) == 3000
    stats = StatsCalculator().calculate(df)
    traffic = TrafficAnalyzer().analyze(df)
    status = StatusAnalyzer().analyze(df)
    resources = ResourceAnalyzer().analyze(df)
    ua = UserAgentAnalyzer().analyze(df)
    interp = InterpretationEngine().generate(
        stats, status, resources, traffic, ua, cleaned["quality_summary"], {"format_label": "Apache Combined"}
    )

    assert stats["total_requests"] == 3000
    assert stats["successful_requests"] == 2700
    assert stats["client_error_requests"] == 300
    assert len(interp["sections"]) == 9
    assert "3000" in interp["executive_summary"]


def test_dynamic_interpretations_and_missing_sizes_coherence(tmp_path):
    """Vérifie la cohérence entre calculs statistiques, tailles manquantes et interprétations dynamiques."""
    lines = (SAMPLES_DIR / "mixed_errors_anomalies.log").read_text(encoding="utf-8").splitlines()
    parsed = LogParser().parse_lines(lines, "apache_combined")
    cleaned = DataCleaner(IpAnonymizer(tmp_path)).clean(parsed, deduplicate_exact_lines=True)
    df = cleaned["df_valid"]

    stats = StatsCalculator().calculate(df)
    traffic = TrafficAnalyzer().analyze(df)
    status = StatusAnalyzer().analyze(df)
    resources = ResourceAnalyzer().analyze(df)
    ua = UserAgentAnalyzer().analyze(df)
    interp = InterpretationEngine().generate(
        stats, status, resources, traffic, ua, cleaned["quality_summary"], {"format_label": "Apache Combined"}
    )

    # Cohérence stricte du débit moyen entre StatsCalculator et TrafficAnalyzer
    assert stats["average_requests_per_interval"] == traffic["mean_requests_per_bucket"]
    assert traffic["timeline_continuous"] is True

    # La carte thermique doit être disponible même sur une journée partielle
    assert traffic["heatmap"]["available"] is True
    assert traffic["heatmap"]["max_value"] > 0
    assert traffic["heatmap"]["partial_coverage"] is True

    # Pas de faux slogan "fonctionnement nominal" lorsque le taux de succès est bas (~11.8 %)
    gen_sec = next(s for s in interp["sections"] if s["id"] == "general_traffic")
    assert "nominale" not in gen_sec["possible_explanations"].lower()

    # La ressource /accueil a une taille '-' uniquement -> Non disponible (et non 0 o)
    accueil = next(r for r in resources["all_resources"] if r["url"] == "/accueil")
    assert accueil["total_bytes_available"] is False
    assert accueil["total_bytes_human"] == "Non disponible"

    # Les périodes creuses ne doivent jamais contenir le pic maximal
    if traffic["peaks"] and traffic["low_periods"]:
        assert traffic["peaks"][0]["timestamp"] not in {lp["timestamp"] for lp in traffic["low_periods"]}
