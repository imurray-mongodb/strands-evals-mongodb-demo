# intent.md: Strands harness + MongoDB, evaluated with Strands Evals optimize

**Originator:** Ian Murray · **Status:** proposed (awaiting acceptance) · **Date:** 2026-12-02

## Problem
Developers hear "MongoDB MCP and Skills make agents better at MongoDB work" but have no reproducible way to
see it. There is also no public example that combines `strands-mongodb` (Atlas as the Strands harness
backend) with the new `strands-evals optimize` flow.

## Outcome (what "done" looks like)
1. A small, runnable repo, with no CI/CD and no maintenance promise, that shows two things:
   - **Harness integration:** a Strands harness agent whose sessions persist in `MongoDBStorage` and whose
     long-term memory uses `MongoDBMemoryStore` on Atlas, so a second process resumes the first one's context.
   - **Evals:** a 3-way comparison on `sample_mflix` of the same agent with
     (A) no MongoDB tools, (B) MongoDB MCP, (C) MongoDB MCP plus MongoDB Agent Skills.
2. An `optimize` run that tunes the best variant, with a before and after score.
3. A Medium blog post (about 1,500 words) with real numbers from the runs.

## Decisions already made
- `strands-mongodb` 1.0.0 from PyPI. Dataset is `sample_mflix` on Ian's existing Atlas cluster.
- Anthropic API for both the agent and the judge.
- Demo only: no pipeline, no support commitment.

## Non-goals
Production hardening, CI, multi-dataset benchmarks, any claim that goes beyond the measured results.

## Open risks
- `optimize` runs model-written shell commands to rewrite text. It must run in a throwaway container or VM
  with only the credentials it needs.
- Results are non-deterministic, so the blog reports N runs per variant, not a single run.
- The sources disagree on which evals release introduced `optimize`. We pin `strands-agents-evals==1.13.2`
  (checked 2026-12-02) and state that in the post.
- The MCP server gets a read-only Atlas user so the demo cannot damage the cluster.

## Human gate
Ian accepts or closes this intent, then signs off `spec.md`.
**Leading measure:** variant A, B and C all run end to end on the same cases.
**Lagging measure:** the post is published with numbers anyone can reproduce from the repo.
