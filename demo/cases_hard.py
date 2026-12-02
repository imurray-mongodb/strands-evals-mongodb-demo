"""Harder question set: joins, data quirks, dates, multi-field aggregations, explain. Ground truth via pymongo."""
from __future__ import annotations

import json
import os
from pathlib import Path

from pymongo import MongoClient

OUT = Path(__file__).resolve().parent.parent / "cases_hard.json"


def build() -> list[dict]:
    db = MongoClient(os.environ["MONGODB_URI"], serverSelectionTimeoutMS=15000)["sample_mflix"]
    m = db.movies
    agg = lambda coll, p: list(coll.aggregate(p))

    most_commented = agg(db.comments, [{"$group": {"_id": "$movie_id", "n": {"$sum": 1}}}, {"$sort": {"n": -1, "_id": 1}}, {"$limit": 1}])[0]
    most_commented_title = m.find_one({"_id": most_commented["_id"]}, {"title": 1})["title"]

    top3 = agg(m, [
        {"$match": {"imdb.rating": {"$type": "number"}}},
        {"$unwind": "$directors"},
        {"$group": {"_id": "$directors", "n": {"$sum": 1}, "avg": {"$avg": "$imdb.rating"}}},
        {"$match": {"n": {"$gte": 10}}},
        {"$sort": {"avg": -1}},
        {"$limit": 3},
    ])
    year_str = m.count_documents({"year": {"$type": "string"}})
    tomato_higher = agg(m, [
        {"$match": {"imdb.rating": {"$type": "number"}, "tomatoes.viewer.rating": {"$type": "number"}}},
        {"$match": {"$expr": {"$gt": ["$tomatoes.viewer.rating", "$imdb.rating"]}}},
        {"$count": "n"},
    ])[0]["n"]
    dec2010 = agg(m, [{"$match": {"released": {"$gte": __import__("datetime").datetime(2010, 12, 1), "$lt": __import__("datetime").datetime(2011, 1, 1)}}}, {"$count": "n"}])[0]["n"]
    pair = agg(m, [
        {"$match": {"genres.1": {"$exists": True}}},
        {"$project": {"g": {"$sortArray": {"input": {"$slice": ["$genres", 2]}, "sortBy": 1}}}},
        {"$group": {"_id": "$g", "n": {"$sum": 1}}},
        {"$sort": {"n": -1}},
        {"$limit": 1},
    ])[0]
    big_cast = m.count_documents({"cast": {"$size": 4}})
    scanned = m.find({"year": 1999}).explain()["executionStats"]["totalDocsExamined"]
    langs = agg(m, [{"$unwind": "$languages"}, {"$group": {"_id": "$languages"}}, {"$count": "n"}])[0]["n"]
    nolan_avg = agg(m, [{"$match": {"directors": "Christopher Nolan", "imdb.rating": {"$type": "number"}}}, {"$group": {"_id": None, "a": {"$avg": "$imdb.rating"}}}])[0]["a"]

    cases = [
        ("join-most-commented", "Which movie has the most documents in the comments collection (join comments.movie_id to movies._id)? Give its title.", most_commented_title, "join"),
        ("top3-directors", "Among directors with at least 10 movies that have a numeric imdb.rating, which three have the highest average imdb.rating? Name all three.", " | ".join(d["_id"] for d in top3), "aggregate"),
        ("year-as-string", "How many movies store the year field as a string instead of a number?", str(year_str), "data-quirk"),
        ("viewer-beats-imdb", "How many movies have tomatoes.viewer.rating strictly greater than imdb.rating, counting only movies where both are numbers?", str(tomato_higher), "compare-fields"),
        ("dec-2010", "How many movies have a released date in December 2010?", str(dec2010), "dates"),
        ("genre-pair", "Looking only at the first two entries of each movie's genres array (ignoring their order), which pair of genres occurs together most often? Name both genres.", " | ".join(pair["_id"]), "aggregate"),
        ("big-cast", "How many movies have a cast array with exactly 4 entries?", str(big_cast), "arrays"),
        ("explain-docs-examined", "Run an explain with executionStats for the query {year: 1999} on movies. How many documents does it examine (totalDocsExamined)?", str(scanned), "explain"),
        ("distinct-languages", "How many distinct languages appear across all movies' languages arrays?", str(langs), "aggregate"),
        ("nolan-avg", "What is the average imdb.rating of movies directed by Christopher Nolan, counting only numeric ratings? Round to 2 decimals.", f"{nolan_avg:.2f}", "aggregate"),
    ]
    return [{"name": n, "input": q, "expected": a, "tier": t} for n, q, a, t in cases]


if __name__ == "__main__":
    data = build()
    OUT.write_text(json.dumps(data, indent=2))
    for c in data:
        print(f"{c['name']:22} {c['expected']}")
