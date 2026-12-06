# Strands harness + MongoDB, evaluated with Strands Evals

A Strands agent keeps its sessions and long-term memory in the same MongoDB Atlas deployment as the data it works on (`strands-mongodb`, the MongoDB Strands Harness SDK Integration) and queries the data through the MongoDB MCP server. This sample-repo measures what that does for the agent, with Strands Evals.

This was created for demo purposes only: no CI, no maintenance. See `blog/medium-post.md` for the write-up and `results/` for raw numbers.

## What it shows
- **Persistence:** a second process with no local state resumes the first one's session, and extracted memories land in Atlas.
- **MCP:** on 22 `sample_mflix` questions the agent answered at least 21 correctly in every run with the MongoDB MCP server. Without it, it could not query the data.
- **Skills:** MongoDB Agent Skills added about 5% to 9% more tokens per question and no accuracy on these questions.
- **Optimize:** `strands-evals optimize` found no improvement in two runs. The starting agent already scored the maximum.

## What it costs
- About 43,000 to 46,000 tokens per question with MCP, against about 2,000 without it.
- A read-only database user for the MCP server, plus a read-write user if you persist state.
- Semantic memory recall needs an Atlas Vector Search index. Without one, `strands-mongodb` falls back to text matching.

## When you do not need it
If your agent runs in one process and never touches MongoDB data, Strands' built-in local file storage is enough. Use `MongoDBStorage` when the agent should resume after a restart or on a different instance, or when its state belongs next to the data it works on.

Integration docs: https://www.mongodb.com/docs/atlas/ai-integrations/strands/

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
