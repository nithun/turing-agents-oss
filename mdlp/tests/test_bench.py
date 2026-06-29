"""mdlp bench — algorithm metrics that are SAFE to share (no project data)."""
import json

from mdlp.bench import format_report, run_benchmark


def test_bench_reports_algorithm_metrics():
    r = run_benchmark()
    assert r["schema"] == "mdlp-bench/1"
    assert r["b7_margin"] > 0.20                                # learning beats the baseline
    assert r["gate_checks_passed"] == r["gate_checks_total"]    # every red-team defense fires
    assert 0.0 <= r["calibration_error"] <= 0.10               # measured base ≈ true rate


def test_bench_report_contains_no_project_data():
    r = run_benchmark()
    blob = json.dumps(r) + "\n" + format_report(r)
    # nothing private must reach the shareable report
    for leak in ("/Users/", "/home/", ".claude", "agent:", "golden-circle", "BOARD.md"):
        assert leak not in blob


def test_bench_is_deterministic():
    assert run_benchmark()["b7_margin"] == run_benchmark()["b7_margin"]
    assert run_benchmark()["gate"] == run_benchmark()["gate"]
