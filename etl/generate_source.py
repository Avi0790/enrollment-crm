"""Make up the "old system": three messy CSV files with no real people in them.

Every problem is planted on purpose, and the true person behind each record is written to
truth.csv so evaluate.py can score the cleanup. The cleanup itself never reads truth.csv.
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
AS_OF = date(2026, 12, 15)
FIRST = "James Robert Michael William David Elizabeth Katherine Jennifer Jessica Daniel Matthew Anthony Christopher Andrew Joshua Nicholas Samuel Benjamin Alexander Margaret Rebecca Susan Maya Priya Aisha Fatima Mei Wei Carlos Sofia Mateo Lucia Omar Layla Kofi Amara Hiro Yuki Anil Sunita Ravi Nina Ivan Olga Liam Emma Noah Olivia Chloe Grace".split()
LAST = "Smith Johnson Williams Brown Jones Garcia Miller Davis Rodriguez Martinez Hernandez Lopez Gonzalez Wilson Anderson Thomas Taylor Moore Jackson Martin Lee Perez Thompson White Harris Sanchez Clark Ramirez Lewis Robinson Walker Young Allen King Wright Scott Torres Nguyen Hill Flores Green Adams Nelson Baker Hall Rivera Campbell Mitchell Carter Roberts Patel Khan Chen Kim Singh Okafor Mensah Tanaka Sharma Ali Novak Petrov O'Brien McDonald Van-Dyke".split()
NICK = {"James": "Jim", "Robert": "Bob", "Michael": "Mike", "William": "Bill", "Elizabeth": "Liz", "Katherine": "Kate", "Jennifer": "Jen",
        "Daniel": "Dan", "Matthew": "Matt", "Anthony": "Tony", "Christopher": "Chris", "Andrew": "Andy", "Joshua": "Josh", "Nicholas": "Nick",
        "Samuel": "Sam", "Benjamin": "Ben", "Alexander": "Alex", "Margaret": "Maggie", "Rebecca": "Becky", "Susan": "Sue"}
PROGRAMS = {"CS-BS": ["CS-BS", "Comp Sci", "computer science"], "NUR-BSN": ["NUR-BSN", "Nursing", "BSN"], "BUS-BS": ["BUS-BS", "Business Admin", "Business"],
            "BIO-BS": ["BIO-BS", "Biology", "bio"], "MBA": ["MBA", "M.B.A."], "DS-MS": ["DS-MS", "Data Science", "MS Data Science"]}
TERMS = {"FA24": date(2023, 9, 1), "FA25": date(2024, 9, 1), "FA26": date(2025, 9, 1), "FA27": date(2026, 9, 1)}
DOCS = ["Transcript", "Personal Statement", "Recommendation Letter"]


def typo(rng, word):
    i = rng.randrange(1, len(word) - 1)
    return word[:i] + word[i + 1] + word[i] + word[i + 2:]


def show_date(rng, d):
    return rng.choice([d.isoformat(), d.strftime("%m/%d/%Y"), d.strftime("%b %d, %Y")])


def show_phone(rng, digits):
    a, b, c = digits[:3], digits[3:6], digits[6:]
    return rng.choice([f"({a}) {b}-{c}", f"{a}-{b}-{c}", digits, f"+1 {a} {b} {c}"])


def main(people=5000, seed=7, out=RAW):
    rng = random.Random(seed)
    applicants, applications, documents, truth = [], [], [], []

    def add_record(person, p, **changes):
        r = {**p, **changes}
        rid = f"L{len(applicants) + 1:05d}"
        first = r["first"].upper() if rng.random() < 0.05 else r["first"]
        applicants.append([rid, f" {first} " if rng.random() < 0.05 else first, r["last"], r["email"].upper() if rng.random() < 0.05 else r["email"],
                           show_phone(rng, r["phone"]), show_date(rng, r["dob"]) if r["dob"] else ""])
        truth.append([rid, person])
        return rid

    def add_application(rid, program, term, plan):
        aid = f"A{len(applications) + 1:05d}"
        gpa, status, sent, decided, enrolled, docs = plan
        applications.append([aid, rid, rng.choice(PROGRAMS[program]), term, status, gpa, show_date(rng, sent),
                             show_date(rng, decided) if decided else "", show_date(rng, enrolled) if enrolled else ""])
        for kind, received in docs:
            documents.append([aid, kind, "Received" if received else "Requested", show_date(rng, received) if received else ""])

    def make_plan(term):
        sent = min(TERMS[term] + timedelta(days=rng.randrange(0, 270)), AS_OF - timedelta(days=1))
        decided = enrolled = None
        if term == "FA27":
            if sent > AS_OF - timedelta(days=105):
                sent = TERMS[term] + timedelta(days=rng.randrange(0, 104))
            status = rng.choices(["Submitted", "Ready for Review", "Under Review", "Admitted", "Denied", "Withdrawn"], [42, 20, 18, 12, 5, 3])[0]
        else:
            status = rng.choices(["Enrolled", "Admitted", "Denied", "Waitlisted", "Withdrawn"], [34, 24, 27, 5, 10])[0]
        if status in ("Enrolled", "Admitted", "Denied", "Waitlisted"):
            decided = sent + timedelta(days=rng.randrange(9, 55))
            if decided > AS_OF:
                status, decided = "Under Review", None
        if status == "Enrolled":
            enrolled = decided + timedelta(days=rng.randrange(5, 40))
        missing = set(rng.sample(DOCS, rng.choice([1, 1, 2, 3]))) if status in ("Submitted", "Withdrawn") else set()
        docs = [(d, None if d in missing else min(sent + timedelta(days=rng.randrange(0, 9)), AS_OF)) for d in DOCS]
        gpa = f"{min(4.0, max(1.6, rng.gauss(3.2, 0.45))):.2f}"
        return [gpa, status, sent, decided, enrolled, docs]

    for n in range(people):
        first, last = rng.choice(FIRST), rng.choice(LAST)
        p = {"first": first, "last": last, "email": f"{first}.{last}{n}@example.com".lower().replace("'", ""),
             "phone": f"870555{n:04d}", "dob": date(1998, 1, 1) + timedelta(days=rng.randrange(0, 3900))}
        rid = add_record(n, p)
        program = rng.choices(list(PROGRAMS), [26, 20, 24, 14, 9, 7])[0]
        term = rng.choices(list(TERMS), [28, 30, 32, 10])[0]
        plan = make_plan(term)
        add_application(rid, program, term, plan)
        if rng.random() < 0.10:
            other = rng.choice([x for x in PROGRAMS if x != program])
            add_application(rid, other, term, make_plan(term))

        roll = rng.random()
        if roll < 0.09:  # the same person, entered again
            kind = rng.choice(["email", "nickname", "typo", "newlast", "both"])
            changes = {
                "email": {"email": p["email"].replace(".", "_", 1)},
                "nickname": {"first": NICK.get(first, first), "email": f"{first}{n}@mail.example.com".lower()},
                "typo": {"first": typo(rng, first) if len(first) > 3 else first, "email": f"{last}{n}@mail.example.com".lower().replace("'", "")},
                "newlast": {"last": rng.choice(LAST), "email": f"{first}{n}@mail.example.com".lower()},
                "both": {"last": typo(rng, last) if len(last) > 3 else last, "phone": f"501555{n:04d}", "email": f"x{n}@mail.example.com"},
            }[kind]
            rid2 = add_record(n, p, **changes)
            add_application(rid2, program, term, plan)  # the same application too
        elif roll < 0.10:  # a twin: a different person with the same last name and birth date
            twin = {**p, "first": rng.choice([f for f in FIRST if f != first]), "email": f"twin{n}@example.com", "phone": f"479555{n:04d}"}
            add_application(add_record(people + n, twin), program, term, make_plan(term))

    # Damaged rows
    for row in rng.sample(applicants, 25):
        row[3] = rng.choice(["", "no email", "n/a"])
    for row in rng.sample(applicants, 20):
        row[5] = rng.choice(["", "unknown", "00/00/0000"])
    for row in rng.sample(applications, 30):
        row[2] = rng.choice(["Undeclared", "???", ""])
    for row in rng.sample(applications, 40):
        row[5] = rng.choice(["88", "n/a", "41.0", ""])
    for row in rng.sample([a for a in applications if a[7]], 15):
        row[7] = "2001-01-01"

    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for name, head, rows in [
        ("applicants", "record_id,first,last,email,phone,dob", applicants),
        ("applications", "app_id,record_id,program,term,status,gpa,submitted,decided,enrolled", applications),
        ("documents", "app_id,type,status,received", documents),
        ("truth", "record_id,person", truth),
    ]:
        with open(out / f"{name}.csv", "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(head.split(","))
            w.writerows(rows)
    return len(applicants), len(applications), len(documents)


if __name__ == "__main__":
    print("Made {:,} applicant, {:,} application and {:,} document records in data/raw".format(*main()))
