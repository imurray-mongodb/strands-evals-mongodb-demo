"""Part 2: run variants A/B/C over the cases N times and write the results under results/."""
import argparse
import json
import statistics
import time
from pathlib import Path

from strands_evals import Case, Experiment

from demo import cases as cases_mod
from demo.agent import MODEL, build_agent
from demo.evaluators import ExactFactEvaluator

RESULTS = Path(__file__).resolve().parent.parent / "results"
VARIANTS = ["baseline", "mcp", "mcp_skills"]


def make_task(variant: str, stats: dict):
    def task(case: Case) -> str:
        agent = build_agent(variant)
        t0 = time.time()
        result = agent(case.input)
        text = str(result)
        usage = getattr(result.metrics, "accumulated_usage", {}) or {}
        tools = sum(m.call_count for m in result.metrics.tool_metrics.values())
        stats[case.name] = {
            "seconds": round(time.time() - t0, 1),
            "tool_calls": tools,
            "output_tokens": usage.get("outputTokens", 0),
            "total_tokens": usage.get("totalTokens", 0),
        }
        return text

    return task


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--variants", nargs="+", default=VARIANTS)
    ap.add_argument("--limit", type=int, default=None, help="first N cases only (smoke test)")
    ap.add_argument("--cases", default=None, help="cases JSON file (default: cases.json)")
    ap.add_argument("--out", default="comparison.json", help="results file name")
    args = ap.parse_args()

    data = (json.loads(Path(args.cases).read_text()) if args.cases else cases_mod.load())[: args.limit]
    cases = [Case(name=c["name"], input=c["input"], expected_output=c["expected"], metadata={"tier": c["tier"]}) for c in data]
    RESULTS.mkdir(exist_ok=True)
    out: dict = {"model": MODEL, "repeats": args.repeats, "variants": {}}

    for variant in args.variants:
        runs = []
        for n in range(1, args.repeats + 1):
            stats: dict = {}
            experiment = Experiment(cases=cases, evaluators=[ExactFactEvaluator()])
            report = experiment.run_evaluations(make_task(variant, stats))
            per_case = {
                case["name"]: {"score": score, "output": case["actual_output"], **stats.get(case["name"], {})}
                for case, score in zip(report.cases, report.scores)
            }
            accuracy = statistics.mean(report.scores)
            runs.append({"accuracy": accuracy, "cases": per_case})
            print(f"[{variant}] run {n}/{args.repeats}: accuracy {accuracy:.2f}", flush=True)
        accuracies = [run["accuracy"] for run in runs]
        all_cases = [c for run in runs for c in run["cases"].values()]
        out["variants"][variant] = {
            "mean_accuracy": statistics.mean(accuracies),
            "stdev": statistics.pstdev(accuracies),
            "mean_tool_calls": statistics.mean(c.get("tool_calls", 0) for c in all_cases),
            "mean_total_tokens": statistics.mean(c.get("total_tokens", 0) for c in all_cases),
            "runs": runs,
        }
        (RESULTS / args.out).write_text(json.dumps(out, indent=2, default=str))

    print("\nvariant        accuracy  stdev  tool_calls  tokens/q")
    for v, d in out["variants"].items():
        print(f"{v:14} {d['mean_accuracy']:.2f}      {d['stdev']:.2f}   {d['mean_tool_calls']:.1f}         {d['mean_total_tokens']:.0f}")


if __name__ == "__main__":
    main()
