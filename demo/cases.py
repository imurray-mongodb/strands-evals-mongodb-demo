"""Build the question set from live sample_mflix. Ground truth is computed with pymongo, not a judge."""
from __future__ import annotations

import json
import os
from pathlib import Path

from pymongo import MongoClient

OUT = Path(__file__).resolve().parent.parent / "cases.json"


def build() -> list[dict]:
    db = MongoClient(os.environ["MONGODB_URI"], serverSelectionTimeoutMS=15000)["sample_mflix"]
    m = db.movies

    def top(coll, pipeline):
        return list(coll.aggregate(pipeline))[0]

    year = top(m, [{"$match": {"year": {"$type": "number"}}}, {"$group": {"_id": "$year", "n": {"$sum": 1}}}, {"$sort": {"n": -1}}])
    genre = top(m, [{"$unwind": "$genres"}, {"$group": {"_id": "$genres", "n": {"$sum": 1}}}, {"$sort": {"n": -1}}])
    director = top(m, [{"$unwind": "$directors"}, {"$group": {"_id": "$directors", "n": {"$sum": 1}}}, {"$sort": {"n": -1}}])
    commenter = top(db.comments, [{"$group": {"_id": "$name", "n": {"$sum": 1}}}, {"$sort": {"n": -1}}])
    avg = top(m, [{"$match": {"genres": "Drama", "year": {"$gte": 2000}, "imdb.rating": {"$type": "number"}}},
                  {"$group": {"_id": None, "a": {"$avg": "$imdb.rating"}}}])
    best = m.find({"imdb.votes": {"$gte": 100000}, "imdb.rating": {"$type": "number"}}, {"title": 1}).sort("imdb.rating", -1).limit(1)[0]
    idx = [i for i in m.index_information() if i != "_id_"]

    cases = [
        ("count-all", "How many documents are in the movies collection?", str(m.count_documents({})), "count"),
        ("count-1999", "How many movies have year equal to 1999?", str(m.count_documents({"year": 1999})), "count"),
        ("count-high-rated", "How many movies have an imdb.rating of 9.0 or higher?", str(m.count_documents({"imdb.rating": {"$gte": 9.0}})), "count"),
        ("count-nolan", "How many movies list Christopher Nolan in the directors array?", str(m.count_documents({"directors": "Christopher Nolan"})), "count"),
        ("top-year", "Using the numeric year field, which year has the most movies, and how many?", str(year["_id"]), "aggregate"),
        ("top-genre", "Which single genre appears most often across movies.genres?", genre["_id"], "aggregate"),
        ("top-director", "Which director appears most often in movies.directors?", director["_id"], "aggregate"),
        ("avg-drama", "What is the average imdb.rating of Drama movies with year 2000 or later? Round to 2 decimals.", f"{avg['a']:.2f}", "aggregate"),
        ("best-popular", "Among movies with at least 100000 imdb votes, which has the highest imdb.rating? Give the title.", best["title"], "aggregate"),
        ("top-commenter", "Which name has written the most documents in the comments collection?", commenter["_id"], "aggregate"),
        ("index-count", "How many indexes does the movies collection have, not counting the default _id index?", str(len(idx)), "schema"),
        ("distinct-rated", "How many distinct non-null values does the rated field of movies have?", str(len([v for v in m.distinct("rated") if v is not None])), "schema"),
    ]
    return [{"name": n, "input": q, "expected": a, "tier": t} for n, q, a, t in cases]


def load() -> list[dict]:
    return json.loads(OUT.read_text())


if __name__ == "__main__":
    data = build()
    OUT.write_text(json.dumps(data, indent=2))
    for c in data:
        print(f"{c['name']:16} {c['expected']}")
