"""Optimizer search that rewrites the instructions with an Anthropic model.

`--reflection-model` takes a string and always builds a Bedrock model, so to use the Anthropic API
we hand Reflection a ready-made Model object instead.
"""
import os

from strands.models.anthropic import AnthropicModel
from strands_evals.optimization import Block, Search
from strands_evals.optimization.search.reflection import Reflection

_model = AnthropicModel(
    model_id=os.environ.get("DEMO_MODEL", "anthropic/claude-sonnet-5-5").split("/", 1)[-1],
    max_tokens=16000,
)

search = Search([Block(Reflection(model=_model), "instructions")])
