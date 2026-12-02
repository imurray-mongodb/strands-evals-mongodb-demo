"""Part 3: the tunable agent for `strands-evals optimize`. Tunes the instructions of variant C (MCP + Skills)."""
from strands_evals import Case, Experiment
from strands_evals.optimization import TextValue, tunable

from demo import cases as cases_mod
from demo.agent import BASE_INSTRUCTIONS, build_agent
from demo.evaluators import ExactFactEvaluator


@tunable(instructions=TextValue())
def create_agent(instructions: str = BASE_INSTRUCTIONS):
    return build_agent("mcp_skills", instructions=instructions)


def write_experiment(path: str = "experiment.json") -> None:
    cases = [Case(name=c["name"], input=c["input"], expected_output=c["expected"]) for c in cases_mod.load()]
    Experiment(cases=cases, evaluators=[ExactFactEvaluator()]).to_file(path)


if __name__ == "__main__":
    write_experiment()
    print("wrote experiment.json")
