# spec.md

## Layout
```
strands-evals-mongodb-demo/
  README.md                  run order, env vars, costs
  requirements.txt           pinned: strands-mongodb[all], strands-agents-evals[optimization]==1.13.2, strands-harness, mcp
  .env.example               ANTHROPIC_API_KEY, MONGODB_URI (read-only user), MONGODB_RW_URI (demo db only)
  demo/agent.py              create_agent(variant, ...) builds a harness agent; @tunable factory for optimize
  demo/persistence_demo.py   part 1: sessions + memory on Atlas, two processes, shows resume
  demo/cases.py              question set built from live sample_mflix, answers computed with pymongo
  demo/evaluators.py         ExactFactEvaluator (deterministic) + rubric judge + tool-use check
  demo/run_comparison.py     part 2: runs A/B/C, N repeats, writes results/comparison.json + table
  demo/optimize.toml         part 3: `strands-evals optimize run` settings
  skills/                    copied from MongoDB Agent Skills (natural-language-querying, schema-design, query-optimizer)
  results/                   raw outputs used in the blog
  blog/medium-post.md
```

## Part 1: harness integration
`create_harness(model="anthropic/<model>", storage=MongoDBStorage(cfg, collection="demo_sessions"),
memory={"stores": [MongoDBMemoryStore(...)]})`. The demo tells the agent a preference, exits, starts a new
process, and the agent recalls it. It also prints the Atlas documents that were written. Index creation uses
`ensure_indexes` (Atlas Vector Search and Search need an Atlas cluster).

## Part 2: 3-way comparison
| Variant | Tools | Skills |
|---|---|---|
| A baseline | none (built-in tools only, no MongoDB access) | off |
| B mcp | `mongodb-mcp-server` over stdio, `--readOnly`, read-only user | off |
| C mcp_skills | same as B | `skills/` loaded through the harness `skills=` argument |

About 12 cases on `sample_mflix`, in three tiers: counts and filters, aggregations (group, sort, top-N),
and schema or index questions. Ground truth is computed with pymongo when the cases are generated, so
scoring does not depend on a judge's opinion.
Evaluators: (1) `ExactFactEvaluator`, deterministic numeric or entity match, (2) `OutputEvaluator` rubric
for helpfulness, (3) a tool-use check that MongoDB tools were actually called in B and C.
Each variant runs 3 times; the report shows mean, spread, tokens and tool calls.

## Part 3: optimize
`@tunable(instructions=TextValue(), ...)` over variant C, objective `Maximize(ExactFact)` plus
`Minimize(output_tokens)`, budget about 150 rollouts, with `--split` giving a held-out test set. Output: `best.diff`,
the baseline vs champion test report. Run it in a container or VM.

## Acceptance checks (shown, not claimed)
- `persistence_demo.py` shows the second process recalling the first one's fact.
- `run_comparison.py` prints the A/B/C table and writes the JSON.
- `strands-evals optimize run` completes and writes `result.json`.
- Blog numbers match `results/`.

## Human gate and measures
Ian signs off this spec before any build. Leading measure: all three variants produce scores on every case.
Lagging measure: the optimized prompt's held-out test score is no worse than the unoptimized one. If it is
worse, the post says so.
