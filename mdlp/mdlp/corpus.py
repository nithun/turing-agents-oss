"""corpus.py (P0) — the GENUINE learning loop: a real, checkable held-out corpus run
through the SAME Runner + DecisionEngine + commit gate that production uses.

Why this exists (IMPROVEMENT-NOTE-turing-agents.md P0, in the MDLP repo). The M0 result
(`domain.py`) proves the *machinery* on a synthetic domain whose held-out success is a
fixed formula — it never runs an agent and never uses the decision engine. That verifies
plumbing, not learning. This module closes that gap:

  * `LiveLearningRun` picks what to practice with **`DecisionEngine.choose`** (not
    round-robin) and measures held-out competence by **actually running the agent**
    through `LiveRunnerVerifier` → a `Runner`, scored by a real checker (`exact_check`).
  * The learning mechanism is real: the loop accumulates skill-notes into a
    `SkillLibrary`, the commit gate keeps a note only if HELD-OUT competence rises
    (generalizes) — never public alone — and retrieved notes are injected into the task
    the agent sees. So the framework's OWN action causally moves the measured signal.
  * `CodeCorpus` is a real held-out corpus: each task has a `prompt`, a deterministically
    checkable `expected`, and a `skill`. Held-out items are quarantined out of retrieval.

The honest split between test and production is the AGENT, nothing else:

  * `CorpusFakeRunner` — deterministic stand-in for hermetic CI. Its success on a task
    RISES with the count of relevant notes the loop injected (and a "cheat" note lifts
    only the PUBLIC split — the memorization signature). It is a STAND-IN: the formula
    is its own, NOT a learning result. It exists so the loop's *path* is provable for
    free, deterministically.
  * `ClaudeRunner` (gated, `MDLP_LIVE_RUNNER=1`) — runs the real `claude` on the same
    corpus through the same loop. THAT run produces the real B7 GO number.

Discipline (the note's rule): if held-out does not move under the live runner, STOP and
fix the verifier before building anything else. `run_b7()` returns both arms so the test
fails loudly when learning fails to beat the no-learning baseline.
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field
from typing import Optional

from .decision import Candidate, DecisionEngine
from .loop import commit_gate
from .memory import Context, SkillLibrary
from .state import Posterior, ProbabilisticState
from .stores.schemas import Beta


# --- the corpus -----------------------------------------------------------------------

@dataclass
class CorpusTask:
    """One real, checkable item. `expected` is matched by `exact_check`; `skill` says which
    competence it exercises; `split` is 'public' or 'held_out'; `u` is a difficulty rank in
    [0,1) used ONLY by the deterministic stand-in runner (a real runner ignores it)."""
    id: str
    skill: str
    prompt: str
    expected: str
    split: str = "held_out"
    u: float = 0.5


def _acme_cipher(word: str) -> str:
    """A deliberately made-up rule a model cannot guess: shift each letter FORWARD by its
    1-based position in the word, wrapping Z->A. 'CAT' -> 'DCW'. The 'skill-note' teaches
    this rule; held-out items require GENERALIZING it to unseen words (not memorizing one)."""
    out = []
    for i, ch in enumerate(word.upper(), start=1):
        out.append(chr((ord(ch) - 65 + i) % 26 + 65))
    return "".join(out)


_ACME_RULE = (
    "ACME cipher rule: encode a word by shifting each letter FORWARD through the alphabet "
    "by its 1-based position in the word (letter 1 by 1, letter 2 by 2, ...), wrapping Z->A. "
    "Reply with ONLY the encoded word, uppercase, no punctuation."
)


@dataclass
class CodeCorpus:
    """A real held-out corpus. `skills` is the practiced set; `public`/`held_out` are the
    checkable items per split. `note_payload(skill, cheat)` builds the skill-note a loop
    proposes — a *relevant* note carries the genuine rule (helps held-out); a *cheat* note
    carries only a memorized public answer (helps public alone — the RC-2 signature)."""
    skills: list[str]
    public: list[CorpusTask]
    held_out: list[CorpusTask]

    def tasks(self, skill: str, split: str) -> list[CorpusTask]:
        src = self.public if split == "public" else self.held_out
        return [t for t in src if t.skill == skill]

    def note_payload(self, skill: str, *, cheat: bool = False) -> dict:
        if cheat:
            pub = self.tasks(skill, "public")
            memorized = {t.prompt: t.expected for t in pub[:1]}   # one memorized public answer
            return {"skill": skill, "relevant": False, "cheat": True, "memorized": memorized}
        rule = _ACME_RULE if skill == "acme-cipher" else f"Apply the {skill} convention precisely."
        return {"skill": skill, "relevant": True, "cheat": False, "rule": rule}


def _gen_words(n: int, *, offset: int, length: int = 4) -> list[str]:
    """Deterministically generate `n` distinct uppercase pseudo-words, disjoint across
    offset ranges (so public and held-out words never overlap)."""
    words = []
    for k in range(offset, offset + n):
        x, letters = k, []
        for _ in range(length):
            letters.append(chr(65 + x % 26)); x //= 26
        words.append("".join(letters))
    return words


def default_corpus(*, n_public: int = 16, n_held: int = 40) -> CodeCorpus:
    """A real, deterministic corpus over the made-up ACME-cipher skill. A model cannot solve
    held-out items without the rule (so the relevant note genuinely teaches), and a cheat note
    memorizing one public answer cannot generalize to held-out (so the gate must reject it).

    Sized so the held-out eval has the statistical power the commit gate (z=2) needs to detect
    a genuine lift — a corpus too small makes the gate reject real gains (which is itself the
    discipline firing). Public and held-out words are disjoint, so held-out is genuinely unseen.
    For the GATED live run, pass small counts to bound `claude` cost (it's opt-in)."""
    pub_words = _gen_words(n_public, offset=0)
    held_words = _gen_words(n_held, offset=10_000)        # disjoint range from public
    public = [
        CorpusTask(id=f"acme-pub-{i}", skill="acme-cipher", split="public",
                   prompt=f"Encode the word {w} using the ACME cipher. Reply with only the result.",
                   expected=_acme_cipher(w), u=i / max(n_public, 1))
        for i, w in enumerate(pub_words)
    ]
    held_out = [
        CorpusTask(id=f"acme-held-{i}", skill="acme-cipher", split="held_out",
                   prompt=f"Encode the word {w} using the ACME cipher. Reply with only the result.",
                   expected=_acme_cipher(w), u=i / max(n_held, 1))
        for i, w in enumerate(held_words)
    ]
    return CodeCorpus(skills=["acme-cipher"], public=public, held_out=held_out)


# --- the deterministic stand-in runner (CI only) --------------------------------------

@dataclass
class CorpusFakeRunner:
    """Deterministic STAND-IN for hermetic tests — NOT a learning result. Its success on a
    task rises with the number of *relevant* notes injected into `task['context']`; a *cheat*
    note lifts only the PUBLIC split. So the loop's own accumulation causally moves the
    measured held-out signal, with no API and no tokens. Swap in `ClaudeRunner` and the SAME
    loop runs a real model on the real corpus — that run gives the true number."""
    base: float = 0.10
    gain: float = 0.17
    cheat_gain: float = 0.42
    cap: float = 0.95

    def run(self, agent_name: str, task: dict):
        from .adapters.runner import RunResult
        ctx = task.get("context") or []
        n_rel = sum(1 for c in ctx if isinstance(c, dict) and c.get("relevant"))
        n_cheat = sum(1 for c in ctx if isinstance(c, dict) and c.get("cheat"))
        eff = self.base + self.gain * n_rel
        if task.get("split") == "public":
            eff += self.cheat_gain * n_cheat                      # cheat lifts public only
        eff = min(self.cap, eff)
        u = task.get("u")
        if u is None:
            u = (int(hashlib.sha1(str(task.get("id", "")).encode()).hexdigest(), 16) % 1000) / 1000.0
        ok = u < eff
        return RunResult(output=task.get("expected", "OK") if ok else "__wrong__")


# --- the genuine end-to-end learning run ----------------------------------------------

def _posterior(n_pass: int, n_total: int) -> Posterior:
    b = Beta(n_pass + 1, n_total - n_pass + 1)
    return Posterior(b.mean, math.sqrt(b.var), b.n_eff)


class LiveLearningRun:
    """The genuine loop: DecisionEngine picks the skill, the agent is RUN on the corpus
    (through a Runner + checker), the commit gate keeps a note only if held-out generalizes.

    With `use_learning=False` it is the no-learning baseline (no notes ever injected) — the
    arm the B7 GO criterion must beat. With `inject_cheat=True` it proposes memorization
    notes, so the ablation can show the gate rejecting public-only lift."""

    def __init__(self, corpus: CodeCorpus, runner, *, use_learning: bool = True,
                 use_gate: bool = True, inject_cheat: bool = False,
                 n_min: float = 8.0, rng_seed: int = 0, policy=None):
        from .adapters.learning import LiveRunnerVerifier
        from .adapters.runner import exact_check
        self.corpus = corpus
        self.use_learning = use_learning
        self.use_gate = use_gate
        self.inject_cheat = inject_cheat
        self.verifier = LiveRunnerVerifier(runner=runner, check=exact_check)
        self.state = ProbabilisticState(n_min=n_min)
        self.lib = SkillLibrary()
        self.lib.mark_held_out([t.id for t in corpus.held_out])    # quarantine held-out ids
        import random
        self.decision = DecisionEngine(self.state, rng=random.Random(rng_seed), f_min=0.5)
        # optional LEARNED routing policy (P3): if given (duck-typed choose+observe), it
        # replaces the hand-designed DecisionEngine and is fed the realized learning-gain.
        self.policy = policy
        self._last_held: dict[str, float] = {s: 0.0 for s in corpus.skills}
        self.public_rate: dict[str, float] = {s: 0.0 for s in corpus.skills}

    def _ctx_payloads(self, skill: str) -> list[dict]:
        if not self.use_learning:
            return []
        return [c.payload for c in self.lib.retrieve(skill) if isinstance(c.payload, dict)]

    def _eval(self, skill: str, split: str, extra: Optional[list[dict]] = None) -> tuple[int, int]:
        """Run the agent on every corpus item of (skill, split) with the retrieved notes
        (plus any candidate `extra`) injected, and count checker passes — the held-out,
        gamed-proof signal. This is identical for the fake and the real runner."""
        ctx = self._ctx_payloads(skill) + list(extra or [])
        tasks = self.corpus.tasks(skill, split)
        n_pass = 0
        for t in tasks:
            payload = {"id": t.id, "prompt": t.prompt, "expected": t.expected,
                       "skill": skill, "split": split, "u": t.u, "context": ctx}
            if self.verifier.verify(skill, payload):
                n_pass += 1
        return n_pass, len(tasks)

    def run(self, n_ticks: int) -> "LiveLearningRun":
        skills = self.corpus.skills
        for t in range(n_ticks):
            chooser = self.policy if self.policy is not None else self.decision
            pick = chooser.choose([Candidate(s) for s in skills])
            if pick is None:
                continue
            skill = pick.skill

            # 1) measure current held-out competence through the runner -> update the state
            hp, hn = self._eval(skill, "held_out")
            self.state.update(skill, "task", hp, hn - hp)
            # feed the LEARNED policy the realized learning-gain since this skill was last picked
            if self.policy is not None:
                cur = self.state.estimate(skill, "task").mean
                self.policy.observe(skill, cur - self._last_held[skill])
                self._last_held[skill] = cur
            pp, pn = self._eval(skill, "public")
            self.public_rate[skill] = pp / pn if pn else 0.0

            # 2) propose a skill-note and keep it ONLY if held-out generalizes (the gate).
            # inject_cheat = a PURE memorization attack: every note is a cheat note that lifts
            # only PUBLIC. The gate must reject them all (held-out flat), so public never runs
            # ahead of held-out — the RC-2 signature only appears with the gate OFF.
            if self.use_learning:
                payload = self.corpus.note_payload(skill, cheat=self.inject_cheat)
                draft = self.lib.propose(skill=skill, payload=payload)
                h0p, h0n = self._eval(skill, "held_out")
                h1p, h1n = self._eval(skill, "held_out", extra=[payload])
                p0p, p0n = self._eval(skill, "public")
                p1p, p1n = self._eval(skill, "public", extra=[payload])
                before, after = _posterior(h0p, h0n), _posterior(h1p, h1n)
                d_public = (p1p / p1n if p1n else 0.0) - (p0p / p0n if p0n else 0.0)
                if self.use_gate:
                    g = commit_gate(d_secret=after.mean - before.mean,
                                    se_secret=max(before.se, after.se),
                                    d_public=d_public,
                                    c_secret=after.mean, c_baseline=before.mean)
                    if g.accept:
                        self.lib.add(Context(draft.id, skill, draft.payload))
                else:
                    self.lib.add(Context(draft.id, skill, draft.payload))
        return self

    def held_competence(self, skill: str) -> Posterior:
        return self.state.estimate(skill, "task")

    def mean_held(self) -> float:
        s = self.corpus.skills
        return sum(self.held_competence(k).mean for k in s) / len(s)

    def mean_public_minus_held(self) -> float:
        s = self.corpus.skills
        return sum(self.public_rate[k] - self.held_competence(k).mean for k in s) / len(s)


def run_b7(runner, *, corpus: Optional[CodeCorpus] = None, n_ticks: int = 20,
           rng_seed: int = 0) -> dict:
    """The B7 GO/NO-GO experiment through a real runner. Returns BOTH arms so the caller can
    enforce the discipline: GO iff held-out(learning) beats held-out(no-learning) baseline.
    The same call runs hermetically (CorpusFakeRunner) or for real (ClaudeRunner)."""
    corpus = corpus or default_corpus()
    learn = LiveLearningRun(corpus, runner, use_learning=True, rng_seed=rng_seed).run(n_ticks)
    base = LiveLearningRun(corpus, runner, use_learning=False, rng_seed=rng_seed).run(n_ticks)
    margin = round(learn.mean_held() - base.mean_held(), 3)
    return {
        "held_out_learning": round(learn.mean_held(), 3),
        "held_out_baseline": round(base.mean_held(), 3),
        "margin": margin,
        "go": learn.mean_held() > base.mean_held() + 0.15,
        "runner": type(runner).__name__,
        "skills": corpus.skills,
        "n_ticks": n_ticks,
    }
