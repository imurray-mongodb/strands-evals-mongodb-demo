# What MongoDB MCP, Skills and Atlas persistence do for a Strands agent: measured

*A Strands harness agent that keeps its sessions and memory in the same MongoDB deployment as the data it works on, tested with Strands Evals.*

A Strands agent can keep its sessions and long-term memory in MongoDB Atlas with the `strands-mongodb` package (the MongoDB Strands Harness SDK Integration), and it can query your data through the MongoDB MCP server. That puts the agent's state and the operational data it acts on in one MongoDB deployment, instead of a separate store for each. I wanted to know what that buys a builder and what it costs, so I measured it with the new `optimize` release of Strands Evals.

**What I found**

- **MCP is what lets the agent answer from live data.** With the MongoDB MCP server, the agent answered at least 21 of 22 `sample_mflix` questions correctly in every run. Without it, the agent could not query the data.
- **Skills did not help on these questions.** They added about 5% to 9% more tokens per question and no accuracy.
- **`optimize` found nothing to improve,** in two runs, because the starting agent already scored the maximum.

**What it costs**

- About 43,000 to 46,000 tokens per question with MCP, against about 2,000 without it. The optimizer's reading is that most of this is fixed tool and skill overhead. I did not isolate it.
- A read-only database user for the MCP server, and a separate read-write user if you persist state.
- Semantic recall of memories needs an Atlas Vector Search index. Without one, `strands-mongodb` falls back to text matching.

**When you do not need it.** If your agent runs in one process and never touches MongoDB data, the built-in local file storage in Strands is enough. The case for `MongoDBStorage` is an agent that resumes after a restart or on a different instance, or whose state belongs next to the data it works on.

The code is a small demo repo with no pipeline and no support promise.

## What I built

Three pieces, one agent.

1. **Persistence.** A Strands harness agent keeps its sessions and long-term memory in Atlas.
2. **A three-way comparison.** The same agent answers 12 questions about the `sample_mflix` dataset in three setups:
    - **A, baseline:** no MongoDB tools.
    - **B, MCP:** the MongoDB MCP server, read-only.
    - **C, MCP plus Skills:** the same MCP server plus three MongoDB Agent Skills (natural language querying, schema design, query optimizer).
3. **Optimize.** `strands-evals optimize` tries to find a better configuration for variant C.

Versions: `strands-mongodb` 1.0.0, `strands-agents-evals` 1.13.2, `strands-harness` 0.4.0, Claude Sonnet 5.5 for the agent.

## Part 1: the harness backed by Atlas

`strands-mongodb` gives you two classes. `MongoDBStorage` holds sessions and transcripts. `MongoDBMemoryStore` holds long-term memory. You build one config and share it:

```python
from strands.session import SnapshotSessionManager
from strands_harness import create_harness
from strands_mongodb import MongoDBMemoryStore, MongoDBStorage

cfg = {"database": "strands_demo", "connection_string": MONGODB_RW_URI}
storage = MongoDBStorage(cfg, collection="storage")
memory = MongoDBMemoryStore(
    name="demo-memory", config=cfg, collection="memory",
    scope="ian", writable=True, extraction=True,
)

agent = create_harness(
    model="anthropic/claude-sonnet-5-5",
    session=SnapshotSessionManager("ian-demo", storage=storage, save_latest_on="message"),
    storage=storage,
    memory={"stores": [memory]},
)
```

To test it, I told the agent my favourite genre and a formatting preference in one process. Then I started a second process with no local state and asked what I had said. It answered from Atlas: "Your favourite film genre is Drama, and you want counts shown with thousands separators."

Two things to know before you copy this:

- **Memories are only written if you ask for it.** With the defaults, my memory collection stayed empty. The store is read-only until `writable=True`, and facts are only extracted from conversations once `extraction=True`. With both set, Atlas held short facts like "The user's favourite film genre is Drama."
- **Recall depends on your indexes.** My cluster had no vector index, so search fell back to text matching and logged a warning. In a brand-new session the agent found my genre but missed the formatting preference, because I had worded it differently. Add an Atlas Vector Search index if you want semantic recall.

The persisted sessions worked the first time. Memory took a little configuration.

## Part 2: does MongoDB MCP help?

I wrote 12 questions against `sample_mflix` in three tiers: counts, aggregations, and schema or index questions. Examples:

- How many movies have `year` equal to 1999?
- Which director appears most often in `movies.directors`?
- Among movies with at least 100,000 IMDb votes, which has the highest rating?

I did not use an LLM judge for scoring. I computed every answer with pymongo when I generated the cases, and a small custom evaluator checks whether the answer contains the right number or name. That keeps the score from depending on a judge's mood. Each variant ran the full set 3 times.

| Variant | Accuracy (mean of 3 runs) | Tool calls per question | Tokens per question |
|---|---|---|---|
| A: baseline | 0.33 | 0 | about 2,100 |
| B: MCP | 1.00 | 1 | about 42,700 |
| C: MCP plus Skills | 1.00 | 1 | about 45,000 |

Standard deviation across runs was 0 for all three.

**What this says.** The MongoDB MCP server turned an agent that could not touch the data into one that answered all 12 questions correctly, in a single tool call each. That is the headline, and it held in all 3 runs.

**What it does not say.** A few honest caveats:

- **The baseline's 0.33 is generous.** Four baseline answers passed, but the agent said it could not query the database and offered a figure from memory, marked as unverified. My evaluator credits a correct number wherever it appears. Most baseline answers were refusals to guess, which is the right behaviour. One passing answer, the index count, probably matched a stray "1", because the evaluator accepts any matching number in the text.
- **Skills made no measurable difference on this set.** C scored the same as B and used about 5% more tokens. These questions are simple enough that MCP alone solves them, and the harder set below says the same.
- **Twelve questions on one dataset is a small sample.** Treat it as a demonstration.

### A harder set: where Skills should have shown up

Easy questions can hide a difference, so I wrote 10 harder ones and ran only B and C, 3 runs each. They need a join between `comments` and `movies`, a data quirk (movies whose `year` is stored as a string), a date range, a comparison between two fields, a "top three directors by average rating" ranking, and an `explain` call.

| Variant | Accuracy (mean of 3 runs) | Tool calls per question | Tokens per question |
|---|---|---|---|
| B: MCP | 0.93 | 1.3 | about 46,100 |
| C: MCP plus Skills | 0.90 | 1.4 | about 50,000 |

Nine of the ten questions were answered correctly in every run by both variants. That includes the join, the string-year quirk and the three-director ranking. Skills did not help on any of them, and they added about 9% to the tokens per question.

All the misses came from one question, and it is more interesting than a wrong answer. I asked for `totalDocsExamined` from an `explain` on `{year: 1999}`. My answer key said 21,349, the whole collection, because I computed it with plain pymongo. The agents reported 7,345. Looking at their answers, the MongoDB MCP `explain` tool had applied a default limit of 10, so the scan stopped after finding 10 matches. The agents said exactly that, and noted the full scan would be larger. Their answers were accurate about what the tool ran. My question did not account for the limit.

I left the question and the score as they were. Rewriting an answer key after seeing the results would make the score meaningless. It is also a useful reminder for builders: an agent can be honest and still disagree with your expected answer, so read the failures, don't only count them. I have recorded the default limit as feedback for the MongoDB MCP team.

The honest summary: on 22 questions, MCP accounts for the whole difference, and Skills added cost without adding accuracy. That says nothing yet about longer tasks such as designing a schema or tuning a slow query, where Skills should matter more.

## Part 3: what `optimize` did

`strands-evals optimize` takes an experiment (your cases and evaluators) and an agent with parts marked as tunable. It splits the cases into train, validation and test sets, proposes new versions of the text, and picks a winner on cases the search never saw. Nothing in your code changes. You get a diff.

I marked the agent's instructions as tunable and ran it on variant C. Because it can run model-written shell commands, I ran it inside a Docker container with only the credentials it needed.

```python
@tunable(instructions=TextValue())
def create_agent(instructions: str = BASE_INSTRUCTIONS):
    return build_agent("mcp_skills", instructions=instructions)
```

The result: **no improvement, in two runs.**

- **Run 1, maximize accuracy.** The starting agent already scored 1.0 on every train, validation and test case. The champion was the original agent and the diff was empty.
- **Run 2, maximize accuracy and minimize tokens.** I added a token-cost objective, with accuracy not allowed to fall by more than 0.1. The optimizer proposed four shorter prompts, each telling the agent to use one aggregation and keep answers brief. None beat the original. Its own explanation was that most of the roughly 89,000 input tokens in that run were fixed per-call overhead, which a prompt rewrite cannot change.

I find the second run more useful than a win would have been. The cost of a MongoDB-aware agent here is not the prompt. It sits in what you load into every call: tool definitions and skill metadata. If you want to cut cost, look at which tools and skills you expose. I did not test that, but `optimize` can search over tool sets and skill folders too, so that is where I would point it next.

Two details so you can compare with your own runs. The held-out test split held only 3 cases, and the tool warns that the interval is wide. The token counts inside `optimize` are measured differently from the ones in my comparison table, so do not mix the two.

## What I would tell another builder

1. **Give the agent a way to reach the data.** This was the biggest effect by far, and it is cheap to check.
2. **Measure with ground truth, not a judge, when you can.** Questions about counts and rankings have exact answers. Compute them and score against them.
3. **Do not assume Skills pay for themselves.** On 22 questions, including joins and data quirks, they added tokens and no accuracy. Test them on the longer jobs they are written for, such as schema design, before you count on them.
4. **Read the failures.** My one repeated miss was a tool default I had not accounted for, not a wrong answer.
5. **Run `optimize` in a container,** and expect "no change" as a valid result. A starting point that already scores the maximum gives the search nothing to improve.
6. **Switch on memory deliberately.** Set `writable` and `extraction`, and add a vector index if recall matters.

## Try it

The repo contains the agent factory, the question set, the evaluator, the comparison runner, the optimize setup and the Dockerfile. You need an Anthropic API key and an Atlas cluster with `sample_mflix` loaded. Use a read-only database user for the MCP server and a separate read-write user for the persistence demo.

```bash
python -m demo.cases                 # build questions and answers from your cluster
python -m demo.persistence_demo tell
python -m demo.persistence_demo recall
python -m demo.run_comparison --repeats 3
docker build -t strands-mongo-optimize . && docker run --env-file .env -v "$PWD/results/optimize:/out" strands-mongo-optimize
```

Results will vary by model and run. Mine are in the repo's `results/` folder so you can check the numbers in this post.

*Thanks to the Strands team for the harness and evals SDKs. Opinions and mistakes are mine.*
