"""loop.py (B6) — composite commit/rollback gate + circuit breaker."""
from mdlp.loop import CircuitBreaker, commit_gate, rollback_fires


def test_commit_gate_accepts_a_real_generalizing_gain():
    assert commit_gate(d_secret=0.12, se_secret=0.03, d_public=0.12,
                       c_secret=0.62, c_baseline=0.50).accept


def test_generalization_gate_rejects_memorization():
    g = commit_gate(d_secret=0.0, se_secret=0.02, d_public=0.30,
                    c_secret=0.50, c_baseline=0.50)
    assert not g.accept
    assert not g.reasons["generalize"] and not g.reasons["statistical"]


def test_cumulative_gate_catches_sub_epsilon_drift():
    # statistically real and generalizes, but ĉ sits below a FIXED ancestor baseline
    g = commit_gate(d_secret=0.08, se_secret=0.02, d_public=0.08,
                    c_secret=0.40, c_baseline=0.50, eps_cum=0.05)
    assert not g.accept and not g.reasons["cumulative"]


def test_unsafe_or_unaffordable_blocks_commit():
    base = dict(d_secret=0.2, se_secret=0.02, d_public=0.2, c_secret=0.7, c_baseline=0.5)
    assert not commit_gate(**base, safe=False).accept
    assert not commit_gate(**base, affordable=False).accept


def test_rollback_only_on_fresh_powered_significant_drop():
    assert rollback_fires(d_drop=0.20, se=0.02, powered=True)
    assert not rollback_fires(d_drop=0.20, se=0.02, powered=False)   # stale estimate
    assert not rollback_fires(d_drop=0.02, se=0.02, powered=True)    # within noise


def test_circuit_breaker_trips_on_k_consecutive_rollbacks():
    cb = CircuitBreaker(k=3)
    assert not cb.record(rolled_back=True)
    assert not cb.record(rolled_back=True)
    assert cb.record(rolled_back=True)
    assert "k_consecutive_rollbacks" in cb.reasons


def test_circuit_breaker_resets_and_trips_on_external_signals():
    cb = CircuitBreaker(k=3)
    cb.record(rolled_back=True)
    cb.record(rolled_back=False)
    assert cb.consec == 0
    assert cb.record(rolled_back=False, prod_degraded=True)
    assert "production_degradation" in cb.reasons
