# Strands harness + MongoDB, evaluated with Strands Evals

Demo only: no CI, no maintenance. See `blog/medium-post.md` for the write-up and `results/` for raw numbers.

## Setup
```bash
uv venv --python 3.12 venv312      # the optimize extra needs Python 3.12 (a dependency has no 3.15 build)
uv pip install --python venv312/bin/python -r requirements.txt
# create .env with: ANTHROPIC_API_KEY, MONGODB_URI (read-only user), MONGODB_RW_URI (read-write user), DEMO_MODEL
set -a && . ./.env && set +a
```
Needs Node (for `npx mongodb-mcp-server`) and an Atlas cluster with `sample_mflix`.

## Run order
1. `python -m demo.cases` builds `cases.json` (ground truth via pymongo).
2. `python -m demo.persistence_demo tell`, then `python -m demo.persistence_demo recall`: sessions and memory in Atlas.
3. `python -m demo.run_comparison --repeats 3`: A/B/C comparison into `results/comparison.json`.
4. Harder set: `python -m demo.cases_hard`, then `python -m demo.run_comparison --cases cases_hard.json --out comparison_hard.json --variants mcp mcp_skills`.
5. `python -m demo.optimize_agent` writes `experiment.json`, then build and run the Dockerfile. The optimizer runs model-written shell commands, so use the container.

## Known limits
- 12 questions, 3 repeats, one dataset.
- `ExactFactEvaluator` accepts any matching number in the answer, so it can credit a hedged or lucky answer.
- Memory recall is lexical unless you add an Atlas Vector Search index.
