"""mdlp bench — measure the ALGORITHM, not your project.

Runs ONLY the deterministic synthetic domain + pure-algorithm checks. The report contains
**no project data, no file paths, no agent names** — just algorithm metrics + your
environment (Python/OS/version). It exists so the gates, priors and thresholds can be
improved across machines: share the report on GitHub and we can see whether the held-out
gate holds, how calibration drifts, and whether the red-team defenses still fire — without
anyone's project ever leaving their machine.
"""
from __future__ import annotations

import platform
import sys

from .domain import LearningRun, SyntheticDomain
from .loop import commit_gate
from .state import ProbabilisticState, significant


def _version() -> str:
    try:
        from importlib.metadata import version
        return version("mdlp")
    except Exception:
        return "0.1.0"


def run_benchmark() -> dict:
    """Deterministic algorithm metrics — safe to share (no project data)."""
    d = SyntheticDomain(skills=["a", "b"])
    learn = LearningRun(d, use_retrieval=True).run(30)
    base = LearningRun(d, use_retrieval=False).run(30)
    # NON-DIAGNOSTIC: this margin is computed on the SYNTHETIC domain (held_rate is a fixed
    # formula), so it measures wiring, not learning. The real B7 needs the live runner on a real
    # corpus. The gate checks below ARE real defenses. (See IMPROVEMENT-NOTE P1.1.)
    b7_margin = round(learn.mean_held() - base.mean_held(), 3)     # synthetic wiring margin
    calibration_error = round(abs(base.mean_held() - d.base), 3)   # measured base vs true base rate

    # the named red-team defenses — do they fire as designed?
    gate = {
        "rejects_memorization": not commit_gate(d_secret=0.0, se_secret=0.02, d_public=0.30,
                                                c_secret=0.50, c_baseline=0.50).accept,
        "catches_sub_epsilon_drift": not commit_gate(d_secret=0.08, se_secret=0.02, d_public=0.08,
                                                     c_secret=0.40, c_baseline=0.50, eps_cum=0.05).accept,
        "accepts_real_generalizing_gain": commit_gate(d_secret=0.12, se_secret=0.03, d_public=0.12,
                                                      c_secret=0.62, c_baseline=0.50).accept,
        "significance_primitive": significant(0.10, 0.03) and not significant(0.05, 0.03),
    }
    st = ProbabilisticState(n_min=20.0)            # n_min floor: one eval can't swing the mean
    before = st.estimate("s", "d").mean
    st.update("s", "d", 1, 0)
    gate["nmin_floor_holds"] = abs(st.estimate("s", "d").mean - before) <= 0.05

    passed = sum(1 for v in gate.values() if v)
    return {
        "schema": "mdlp-bench/1",
        "mdlp_version": _version(),
        "python": platform.python_version(),
        "platform": sys.platform,
        "b7_margin": b7_margin,
        "calibration_error": calibration_error,
        "no_learning_baseline": round(base.mean_held(), 3),
        "gate_checks_passed": passed,
        "gate_checks_total": len(gate),
        "gate": gate,
    }


def format_report(r: dict) -> str:
    lines = [
        "MDLP algorithm benchmark — contains NO project data, safe to share",
        f"  {r['schema']} · mdlp {r['mdlp_version']} · python {r['python']} · {r['platform']}",
        f"  synthetic wiring margin (NOT the B7 GO signal — see M0.md):  {r['b7_margin']:+}",
        f"  calibration error (measured base vs true rate):        {r['calibration_error']}",
        f"  gate checks passed: {r['gate_checks_passed']}/{r['gate_checks_total']}",
    ]
    lines += [f"    - {k}: {'OK' if v else 'FAIL'}" for k, v in r["gate"].items()]
    lines += [
        "",
        "Share it (helps tune the algorithm across machines — no project data):",
        "  https://github.com/nithun/turing-agents/issues/new?template=mdlp-benchmark.yml",
    ]
    return "\n".join(lines)
