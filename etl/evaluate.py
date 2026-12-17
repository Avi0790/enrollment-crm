"""Score the duplicate matching against truth.csv.

Precision: of the pairs we joined, how many really are one person.
Recall: of the pairs that really are one person, how many we joined.
"""
import json
from collections import defaultdict
from itertools import combinations

from .clean import CLEAN, RAW, read


def pairs(assignment):
    groups = defaultdict(list)
    for record, owner in assignment:
        groups[owner].append(record)
    return {p for g in groups.values() for p in combinations(sorted(g), 2)}


def main(raw=RAW, clean=CLEAN):
    joined = pairs((r["record_id"], r["applicant_id"]) for r in read("matches", clean))
    kept = {r["record_id"] for r in read("matches", clean)}
    true = pairs((r["record_id"], r["person"]) for r in read("truth", raw) if r["record_id"] in kept)
    right = len(joined & true)
    return {"true_pairs": len(true), "joined_pairs": len(joined), "correct": right, "wrongly_joined": len(joined - true), "missed": len(true - joined),
            "precision": round(right / len(joined), 4), "recall": round(right / len(true), 4)}


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
