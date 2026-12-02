# Sandbox for `strands-evals optimize`: it runs model-written shell commands, so keep it off your laptop.
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends nodejs npm git && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY demo ./demo
COPY skills ./skills
COPY cases.json experiment.json ./
# Credentials arrive as environment variables at `docker run` time, never baked into the image.
CMD ["strands-evals", "optimize", "run", "experiment.json", \
     "--agent", "demo.optimize_agent:create_agent", \
     "--custom-evaluator", "demo.evaluators:ExactFactEvaluator", \
     "--objective", "maximize:ExactFactEvaluator", \
     "--objective", "minimize:tokens:weight=0.5:scale=90000", \
     "--constraint", "ExactFactEvaluator>=baseline-0.1", \
     "--split", "0.5,0.25,0.25", "--max-rollouts", "60", "--max-workers", "2", "--search", "demo.search:search","--base-dir", "/out"]
