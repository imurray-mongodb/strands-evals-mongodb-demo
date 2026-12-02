"""Part 1: Strands harness + strands-mongodb. Sessions and long-term memory live in Atlas.

Run `python -m demo.persistence_demo tell`, then (a separate process) `python -m demo.persistence_demo recall`.
The second process has no local state; everything it knows comes back from MongoDB.
"""
from __future__ import annotations

import asyncio
import os
import sys

from pymongo import MongoClient
from strands.session import SnapshotSessionManager
from strands_harness import create_harness
from strands_mongodb import MongoDBMemoryStore, MongoDBStorage

from demo.agent import BASE_INSTRUCTIONS, MODEL

DB = "strands_demo"
SESSION_ID = os.environ.get("DEMO_SESSION_ID", "ian-demo")


def build():
    cfg = {"database": DB, "connection_string": os.environ["MONGODB_RW_URI"]}
    storage = MongoDBStorage(cfg, collection="storage")
    memory = MongoDBMemoryStore(
        name="demo-memory", config=cfg, collection="memory", scope="ian", writable=True, extraction=True
    )
    agent = create_agent(storage, memory)
    return agent, memory


def create_agent(storage, memory):
    return create_harness(
        model=MODEL,
        instructions=BASE_INSTRUCTIONS,
        builtin_tools=[],
        builtin_plugins=[],
        skills=False,
        session=SnapshotSessionManager(SESSION_ID, storage=storage, save_latest_on="message"),
        storage=storage,
        memory={"stores": [memory]},
        callback_handler=None,
    )


def show_atlas():
    db = MongoClient(os.environ["MONGODB_RW_URI"])[DB]
    for name in db.list_collection_names():
        print(f"  {DB}.{name}: {db[name].count_documents({})} documents")


async def main(phase: str):
    agent, _ = build()
    if phase == "tell":
        print(agent("Please remember: my favourite film genre is Drama and I always want counts shown with thousands separators."))
    else:
        print(agent("What did I tell you earlier about my favourite genre and number formatting?"))
    if agent.memory_manager:
        await agent.memory_manager.flush()  # memory extraction runs in the background
    print("\nWhat is now in Atlas:")
    show_atlas()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "tell"))
