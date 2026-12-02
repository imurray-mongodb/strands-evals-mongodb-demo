"""Deterministic evaluator: does the answer contain the ground-truth value?"""
from __future__ import annotations

import re

from strands_evals.evaluators import Evaluator
from strands_evals.types import EvaluationData, EvaluationOutput

_NUM = re.compile(r"-?\d[\d,]*\.?\d*")


def _numbers(text: str) -> list[float]:
    out = []
    for tok in _NUM.findall(text):
        tok = tok.replace(",", "").rstrip(".")
        try:
            out.append(float(tok))
        except ValueError:
            pass
    return out


class ExactFactEvaluator(Evaluator[str, str]):
    """Pass if the expected number (exact) or name (case-insensitive substring) appears in the output."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def evaluate(self, evaluation_case: EvaluationData[str, str]) -> EvaluationOutput:
        expected = str(evaluation_case.expected_output).strip()
        actual = str(evaluation_case.actual_output or "")
        if " | " in expected:  # a list answer: every name must appear
            parts = expected.split(" | ")
            ok = all(p.lower() in actual.lower() for p in parts)
            return [EvaluationOutput(score=1.0 if ok else 0.0, test_pass=ok,
                                     reason=f"expected all of {parts} {'found' if ok else 'not all found'}",
                                     label="correct" if ok else "incorrect")]
        try:
            want = float(expected)
            ok = any(abs(n - want) < 1e-9 for n in _numbers(actual))
        except ValueError:
            ok = expected.lower() in actual.lower()
        return [
            EvaluationOutput(
                score=1.0 if ok else 0.0,
                test_pass=ok,
                reason=f"expected {expected!r} {'found' if ok else 'not found'} in answer",
                label="correct" if ok else "incorrect",
            )
        ]

    async def evaluate_async(self, evaluation_case: EvaluationData[str, str]) -> list[EvaluationOutput]:
        return self.evaluate(evaluation_case)
