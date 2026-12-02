"""Agent factory: one Strands harness agent, three variants (A baseline, B MCP, C MCP + Skills)."""
from __future__ import annotations

import os
from pathlib import Path

from strands_harness import create_harness

ROOT = Path(__file__).resolve().parent.parent
MODEL = os.environ.get("DEMO_MODEL", "anthropic/claude-sonnet-5-5")

BASE_INSTRUCTIONS = (
    "You answer questions about the MongoDB Atlas sample_mflix dataset "
    "(collections: movies, comments, users, theaters, sessions, embedded_movies). "
    "Give the final answer first, in one or two sentences, with the exact number or name."
)


def mcp_config() -> dict:
    """MongoDB MCP server over stdio, read-only, pointed at the read-only Atlas user."""
    return {
        "mongodb": {
            "command": "npx",
            "args": ["-y", "mongodb-mcp-server", "--readOnly"],
            "env": {
                "MDB_MCP_CONNECTION_STRING": os.environ["MONGODB_URI"],
                "PATH": os.environ.get("PATH", ""),
            },
        }
    }


def build_agent(variant: str, instructions: str = BASE_INSTRUCTIONS, **extra):
    """variant: 'baseline' | 'mcp' | 'mcp_skills'.

    All built-in harness tools are off, so the only way to reach MongoDB is the MCP server.
    Persistence is off here; part 1 (persistence_demo.py) turns it on with strands-mongodb.
    """
    kwargs = dict(
        model=MODEL,
        instructions=instructions,
        builtin_tools=[],
        builtin_plugins=[],
        session=False,
        memory=False,
        skills=False,
        callback_handler=None,
    )
    if variant in ("mcp", "mcp_skills"):
        kwargs["mcp_servers"] = mcp_config()
    if variant == "mcp_skills":
        kwargs["skills"] = str(ROOT / "skills")
    kwargs.update(extra)
    return create_harness(**kwargs)
