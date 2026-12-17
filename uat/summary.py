"""Summarize uat/results.csv. Run with: python -m uat.summary"""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def summarize(cases, results):
    if not results:
        return "No UAT results yet. Fill in uat/results.csv as each test is run."
    known = {c["case"] for c in cases}
    wrong = [r["case"] for r in results if r["case"] not in known or r["result"] not in ("Pass", "Fail") or not r["tester"] or not r["date"]]
    if wrong:
        return f"Fix these rows first (case number, date, tester, and Pass or Fail are required): {', '.join(wrong)}"
    first, last = {}, {}
    for r in sorted(results, key=lambda r: int(r["round"])):
        first.setdefault(r["case"], r["result"])
        last[r["case"]] = r["result"]
    defects = {r["defect_id"]: r["defect_status"] for r in results if r["defect_id"]}
    rate = lambda d: f"{sum(v == 'Pass' for v in d.values())} of {len(d)}"
    return "\n".join([
        f"Cases run: {len(last)} of {len(known)}, by {len({r['tester'] for r in results})} tester(s)",
        f"Passed the first time: {rate(first)}",
        f"Passing now: {rate(last)}",
        f"Defects found: {len(defects)}, closed: {sum(s == 'Closed' for s in defects.values())}",
    ])


if __name__ == "__main__":
    print(summarize(read(HERE / "test-cases.csv"), read(HERE / "results.csv")))
