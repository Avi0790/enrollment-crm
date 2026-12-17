"""Load the cleaned files into SQLite, run the report queries and write the Power BI files."""
import csv
import sqlite3
from contextlib import closing
from pathlib import Path

from etl.clean import CLEAN, ROOT, read

HERE = Path(__file__).resolve().parent
TABLES = ["dim_program", "dim_term", "fact_application", "fact_document"]
VIEWS = ["v_funnel_by_term", "v_seats_by_program", "v_days_to_decision", "v_missing_documents"]


def main(clean=CLEAN, database=ROOT / "data" / "warehouse.db", out=HERE / "powerbi"):
    Path(database).unlink(missing_ok=True)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    reference = ROOT / "data" / "reference"
    results = {}
    with closing(sqlite3.connect(database)) as db, db:
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript((HERE / "sql" / "schema.sql").read_text())

        def load(table, rows, columns):
            db.executemany(f"INSERT INTO {table} VALUES ({', '.join('?' * len(columns))})", [[r[c] or None for c in columns] for r in rows])

        load("dim_program", read("programs", reference), ["Code__c", "Name", "Department__c", "Level__c", "Seats__c"])
        load("dim_term", read("terms", reference), ["Code__c", "Name", "Start_Date__c", "Application_Deadline__c"])
        load("fact_application", read("applications", clean), ["External_Id__c", "Applicant__r.Applicant_Id__c", "Program__r.Code__c", "Term__r.Code__c",
             "Status__c", "GPA__c", "Submitted_On__c", "Decision_On__c", "Enrolled_On__c"])
        load("fact_document", read("documents", clean), ["External_Id__c", "Application__r.External_Id__c", "Type__c", "Status__c", "Received_On__c"])
        db.executescript((HERE / "sql" / "views.sql").read_text())
        for name in TABLES + VIEWS:
            cursor = db.execute(f"SELECT * FROM {name}")
            header, rows = [c[0] for c in cursor.description], cursor.fetchall()
            if name in VIEWS:
                results[name] = (header, rows)
            else:
                with open(out / f"{name}.csv", "w", newline="") as f:
                    w = csv.writer(f, lineterminator="\n")
                    w.writerow(header)
                    w.writerows(rows)
    return results


if __name__ == "__main__":
    for name, (header, rows) in main().items():
        print(f"\n{name}\n" + " | ".join(header))
        for row in rows[:12]:
            print(" | ".join(str(v) for v in row))
