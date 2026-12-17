"""Turn the old system's files into files Salesforce can load.

Fixes formats, joins duplicate people, sets aside rows that can't be trusted (with a reason), and
checks that every row that came in is accounted for.
"""
import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW, CLEAN = ROOT / "data" / "raw", ROOT / "data" / "clean"

PROGRAMS = {"cs-bs": "CS-BS", "comp sci": "CS-BS", "computer science": "CS-BS", "nur-bsn": "NUR-BSN", "nursing": "NUR-BSN", "bsn": "NUR-BSN",
            "bus-bs": "BUS-BS", "business admin": "BUS-BS", "business": "BUS-BS", "bio-bs": "BIO-BS", "biology": "BIO-BS", "bio": "BIO-BS",
            "mba": "MBA", "m.b.a.": "MBA", "ds-ms": "DS-MS", "data science": "DS-MS", "ms data science": "DS-MS"}
NICKNAMES = {"jim": "james", "bob": "robert", "mike": "michael", "bill": "william", "will": "william", "dave": "david", "liz": "elizabeth", "beth": "elizabeth",
             "kate": "katherine", "katie": "katherine", "jen": "jennifer", "jenny": "jennifer", "jess": "jessica", "dan": "daniel", "matt": "matthew", "tony": "anthony",
             "chris": "christopher", "andy": "andrew", "drew": "andrew", "josh": "joshua", "nick": "nicholas", "sam": "samuel", "ben": "benjamin",
             "alex": "alexander", "maggie": "margaret", "meg": "margaret", "becky": "rebecca", "sue": "susan"}


def clean_name(value):
    value = " ".join(value.split())
    return value.title() if value.isupper() or value.islower() else value


def clean_email(value):
    value = value.strip().lower()
    return value if re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", value) else ""


def clean_phone(value):
    digits = re.sub(r"\D", "", value)
    digits = digits[1:] if len(digits) == 11 and digits[0] == "1" else digits
    return f"{digits[:3]}-{digits[3:6]}-{digits[6:]}" if len(digits) == 10 else ""


def clean_date(value):
    for pattern in ("%Y-%m-%d", "%m/%d/%Y", "%b %d, %Y"):
        try:
            return datetime.strptime(value.strip(), pattern).date().isoformat()
        except ValueError:
            pass
    return ""


def clean_gpa(value):
    try:
        return f"{float(value):.2f}" if 0 <= float(value) <= 4 else ""
    except ValueError:
        return ""


def same_first_name(a, b):
    a, b = (NICKNAMES.get(n.lower(), n.lower()) for n in (a, b))
    return a == b or (a[0] == b[0] and SequenceMatcher(None, a, b).ratio() >= 0.8)


def match_people(people):
    """Group records of the same person. Returns (record id -> group id, pairs a person should check)."""
    parent = {p["id"]: p["id"] for p in people}

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    buckets = defaultdict(list)
    for p in people:
        if p["email"]:
            buckets["email", p["email"]].append(p)
        if p["dob"]:
            buckets["name", p["last"].lower(), p["dob"]].append(p)
            if p["phone"]:
                buckets["phone", p["phone"], p["dob"]].append(p)
            buckets["birth date", p["dob"]].append(p)
    unsure = set()
    for key, group in buckets.items():
        for i, a in enumerate(group):
            for b in group[i + 1:]:
                birth_dates_agree = not a["dob"] or not b["dob"] or a["dob"] == b["dob"]
                if key[0] == "birth date" and SequenceMatcher(None, a["last"].lower(), b["last"].lower()).ratio() < 0.8:
                    continue  # only a misspelled last name counts here
                if birth_dates_agree and same_first_name(a["first"], b["first"]):
                    parent[max(find(a["id"]), find(b["id"]))] = min(find(a["id"]), find(b["id"]))
                else:  # a twin, or a family sharing one email
                    unsure.add((a["id"], b["id"], key[0]))
    return {i: find(i) for i in parent}, sorted(u for u in unsure if find(u[0]) != find(u[1]))


def read(name, folder):
    with open(Path(folder) / f"{name}.csv", newline="") as f:
        return list(csv.DictReader(f))


def write(name, rows, folder, header):
    with open(Path(folder) / f"{name}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, header, extrasaction="ignore", lineterminator="\n")  # what Bulk API expects by default
        w.writeheader()
        w.writerows(rows)


CONTACT = ["Applicant_Id__c", "FirstName", "LastName", "Email", "Phone", "Birthdate"]
APPLICATION = ["External_Id__c", "Applicant__r.Applicant_Id__c", "Program__r.Code__c", "Term__r.Code__c", "Status__c", "Source__c", "GPA__c",
               "Submitted_On__c", "Decision_On__c", "Enrolled_On__c"]
DOCUMENT = ["External_Id__c", "Application__r.External_Id__c", "Type__c", "Status__c", "Received_On__c"]


def main(raw=RAW, out=CLEAN, sample=250):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    raw_people, raw_apps, raw_docs = (read(n, raw) for n in ("applicants", "applications", "documents"))
    rejects, fixes = [], Counter()

    def reject(table, row_id, reason):
        rejects.append({"table": table, "id": row_id, "reason": reason})

    people = []
    for r in raw_people:
        p = {"id": r["record_id"], "first": clean_name(r["first"]), "last": clean_name(r["last"]), "email": clean_email(r["email"]),
             "phone": clean_phone(r["phone"]), "dob": clean_date(r["dob"])}
        fixes["values reformatted"] += sum(bool(p[k]) and p[k] != r[k] for k in ("first", "last", "email", "phone", "dob"))
        fixes["unusable values blanked"] += sum(bool(r[k].strip()) and not p[k] for k in ("email", "phone", "dob"))
        if not p["email"] and not p["dob"]:
            reject("applicants", p["id"], "no usable email or birth date")
        else:
            people.append(p)

    group_of, unsure = match_people(people)
    groups = defaultdict(list)
    for p in people:
        groups[group_of[p["id"]]].append(p)
    contacts = [{"Applicant_Id__c": gid, **{f: next((p[k] for p in g if p[k]), "")  # first record wins, later ones fill gaps
                 for f, k in zip(CONTACT[1:], ["first", "last", "email", "phone", "dob"])}} for gid, g in groups.items()]

    apps, by_key, merged_into = [], {}, {}
    for r in raw_apps:
        aid, program = r["app_id"], PROGRAMS.get(r["program"].strip().lower())
        sent, decided, enrolled = (clean_date(r[k]) for k in ("submitted", "decided", "enrolled"))
        if r["record_id"] not in group_of:
            reject("applications", aid, "applicant was rejected")
        elif not program:
            reject("applications", aid, "unknown program")
        elif not sent or (decided and decided < sent) or (enrolled and decided and enrolled < decided):
            reject("applications", aid, "dates out of order")
        else:
            gpa = clean_gpa(r["gpa"])
            fixes["unusable values blanked"] += bool(r["gpa"].strip()) and not gpa
            key = (group_of[r["record_id"]], program, r["term"])
            if key in by_key:
                merged_into[aid] = by_key[key]
                continue
            by_key[key] = aid
            apps.append(dict(zip(APPLICATION, [aid, key[0], program, r["term"], r["status"], "Legacy Import", gpa, sent, decided, enrolled])))

    kept, docs, repeated_docs = {a["External_Id__c"] for a in apps}, [], 0
    for r in raw_docs:
        if r["app_id"] in kept:
            docs.append(dict(zip(DOCUMENT, [f"{r['app_id']}-{r['type'].replace(' ', '')}", r["app_id"], r["type"], r["status"], clean_date(r["received"])])))
        elif r["app_id"] in merged_into:
            repeated_docs += 1
        else:
            reject("documents", f"{r['app_id']}/{r['type']}", "application was rejected")

    write("contacts", contacts, out, CONTACT)
    write("applications", apps, out, APPLICATION)
    write("documents", docs, out, DOCUMENT)
    write("rejects", rejects, out, ["table", "id", "reason"])
    write("check_by_hand", [dict(zip(("record_a", "record_b", "shared"), u)) for u in unsure], out, ["record_a", "record_b", "shared"])
    write("matches", [{"record_id": i, "applicant_id": g} for i, g in group_of.items()], out, ["record_id", "applicant_id"])

    # A free Salesforce org holds 5 MB, about 2,500 records, so the test load uses the last 250 applicants only.
    (out / "sample").mkdir(exist_ok=True)
    ids = {c["Applicant_Id__c"] for c in contacts[-sample:]}
    some = [a for a in apps if a["Applicant__r.Applicant_Id__c"] in ids]
    some_ids = {a["External_Id__c"] for a in some}
    write("contacts", [c for c in contacts if c["Applicant_Id__c"] in ids], out / "sample", CONTACT)
    write("applications", some, out / "sample", APPLICATION)
    write("documents", [d for d in docs if d["Application__r.External_Id__c"] in some_ids], out / "sample", DOCUMENT)

    count = Counter(r["table"] for r in rejects)
    report = {
        "applicants": {"read": len(raw_people), "loaded": len(contacts), "joined_as_duplicates": len(people) - len(contacts), "rejected": count["applicants"]},
        "applications": {"read": len(raw_apps), "loaded": len(apps), "joined_as_duplicates": len(merged_into), "rejected": count["applications"]},
        "documents": {"read": len(raw_docs), "loaded": len(docs), "joined_as_duplicates": repeated_docs, "rejected": count["documents"]},
        "fixes": dict(fixes), "pairs_to_check_by_hand": len(unsure),
        "reject_reasons": dict(Counter(f"{r['table']}: {r['reason']}" for r in rejects)),
    }
    for table in ("applicants", "applications", "documents"):
        t = report[table]
        if t["read"] != t["loaded"] + t["joined_as_duplicates"] + t["rejected"]:
            raise SystemExit(f"{table} do not add up: {t}")
    (out / "report.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
