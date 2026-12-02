"""Deterministic evaluator: does the answer contain the ground-truth value?"""
import re

from strands_evals.evaluators import Evaluator
from strands_evals.types import EvaluationData, EvaluationOutput

_NUMBER = re.compile(r"-?\d[\d,]*\.?\d*")


def _numbers(text: str) -> list[float]:
    values = []
    for token in _NUMBER.findall(text):
        try:
            values.append(float(token.replace(",", "").rstrip(".")))
        except ValueError:
            pass
    return values


def _matches(expected: str, actual: str) -> bool:
    """A list answer ("a | b") needs every name; a number needs an exact numeric match anywhere in the
    answer; anything else is a case-insensitive substring."""
    if " | " in expected:
        return all(part.lower() in actual.lower() for part in expected.split(" | "))
    try:
        want = float(expected)
    except ValueError:
        return expected.lower() in actual.lower()
    return any(abs(n - want) < 1e-9 for n in _numbers(actual))


class ExactFactEvaluator(Evaluator[str, str]):
    def evaluate(self, evaluation_case: EvaluationData[str, str]) -> list[EvaluationOutput]:
        expected = str(evaluation_case.expected_output).strip()
        ok = _matches(expected, str(evaluation_case.actual_output or ""))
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
