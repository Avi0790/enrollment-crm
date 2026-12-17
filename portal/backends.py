"""Where applications go. Both backends take the same data and give the same answers.

SalesforceBackend calls the REST endpoint in salesforce/.../ApplicationRestResource.cls.
LocalBackend copies its rules into SQLite so the form can be run and tested without an org.
"""
import os
import re
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

import requests

REQUIRED_DOCUMENTS = ["Personal Statement", "Recommendation Letter", "Transcript"]
PROGRAMS = [
    ("CS-BS", "Computer Science BS"), ("NUR-BSN", "Nursing BSN"), ("BUS-BS", "Business Administration BS"),
    ("BIO-BS", "Biology BS"), ("MBA", "Master of Business Administration"), ("DS-MS", "Data Science MS"),
]
TERMS = [("FA27", "Fall 2027"), ("SP28", "Spring 2028")]


class ApplicationRefused(Exception):
    """The application was understood but not accepted. The message is safe to show."""


class DuplicateApplication(ApplicationRefused):
    pass


class BackendUnavailable(Exception):
    """Salesforce could not be reached or gave an unexpected answer."""


class LocalBackend:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS applicant (
                    id INTEGER PRIMARY KEY, first_name TEXT NOT NULL, last_name TEXT NOT NULL COLLATE NOCASE,
                    email TEXT NOT NULL UNIQUE, phone TEXT, birth_date TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS application (
                    id INTEGER PRIMARY KEY, applicant_id INTEGER NOT NULL REFERENCES applicant(id),
                    program_code TEXT NOT NULL, term_code TEXT NOT NULL, gpa REAL, status TEXT NOT NULL,
                    submitted_on TEXT NOT NULL, possible_duplicate INTEGER NOT NULL DEFAULT 0,
                    UNIQUE (applicant_id, program_code, term_code));
                CREATE TABLE IF NOT EXISTS document (
                    application_id INTEGER NOT NULL REFERENCES application(id), type TEXT NOT NULL,
                    status TEXT NOT NULL, PRIMARY KEY (application_id, type));
            """)

    def _connect(self):
        db = sqlite3.connect(self.folder / "local.db")
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        return db

    def submit(self, data):
        email = data["email"].strip().lower()
        with closing(self._connect()) as db, db:  # commits together, or not at all
            person = db.execute("SELECT id, birth_date FROM applicant WHERE email = ?", (email,)).fetchone()
            if person:
                applicant_id, flagged = person["id"], person["birth_date"] != data["birthDate"]
            else:
                flagged = db.execute("SELECT 1 FROM applicant WHERE last_name = ? AND birth_date = ?",
                                     (data["lastName"], data["birthDate"])).fetchone() is not None
                applicant_id = db.execute(
                    "INSERT INTO applicant (first_name, last_name, email, phone, birth_date) VALUES (?, ?, ?, ?, ?)",
                    (data["firstName"], data["lastName"], email, data["phone"], data["birthDate"])).lastrowid
            try:
                app_id = db.execute(
                    "INSERT INTO application (applicant_id, program_code, term_code, gpa, status, submitted_on, possible_duplicate)"
                    " VALUES (?, ?, ?, ?, 'Submitted', ?, ?)",
                    (applicant_id, data["programCode"], data["termCode"], data["gpa"], date.today().isoformat(), flagged)).lastrowid
            except sqlite3.IntegrityError:
                raise DuplicateApplication("You have already applied to this program for this term.") from None
            db.executemany("INSERT INTO document VALUES (?, ?, 'Requested')", [(app_id, d) for d in REQUIRED_DOCUMENTS])
        result = self.status(f"APP-{app_id:06d}", email)
        self._write_email(result, data["firstName"], email)
        return result

    def _write_email(self, result, first_name, email):
        """No mail server locally, so the confirmation is saved as a text file."""
        outbox = self.folder / "outbox"
        outbox.mkdir(exist_ok=True)
        (outbox / f"{result['reference']}.txt").write_text(
            f"To: {email}\nSubject: We received your application ({result['reference']})\n\nHi {first_name},\n\n"
            f"We received your application to {result['program']} for {result['term']}.\n"
            f"Your reference number is {result['reference']}.\n\nWe still need: {', '.join(REQUIRED_DOCUMENTS)}.\n"
            "Use your reference number and email to check your status at any time.\n\nAdmissions Office\n")

    def status(self, reference, email):
        match = re.fullmatch(r"APP-(\d{6,9})", reference.strip().upper())
        if not match:
            return None
        with closing(self._connect()) as db:
            row = db.execute("SELECT a.* FROM application a JOIN applicant p ON p.id = a.applicant_id WHERE a.id = ? AND p.email = ?",
                             (int(match[1]), email.strip().lower())).fetchone()
            if not row:
                return None
            docs = db.execute("SELECT type, status FROM document WHERE application_id = ? ORDER BY type", (row["id"],)).fetchall()
        return {"reference": f"APP-{row['id']:06d}", "program": dict(PROGRAMS)[row["program_code"]],
                "term": dict(TERMS)[row["term_code"]], "status": row["status"], "submittedOn": row["submitted_on"],
                "documents": [dict(d) for d in docs]}


class SalesforceBackend:
    PATH = "/services/apexrest/admissions/v1/applications"

    def __init__(self, instance_url, client_id, client_secret, session=None):
        self.url = instance_url.rstrip("/")
        self.client_id, self.client_secret = client_id, client_secret
        self.http = session or requests.Session()
        self.token = None

    def _log_in(self):
        try:
            r = self.http.post(self.url + "/services/oauth2/token", timeout=15, data={
                "grant_type": "client_credentials", "client_id": self.client_id, "client_secret": self.client_secret})
            r.raise_for_status()
            self.token = r.json()["access_token"]
        except (requests.RequestException, KeyError, ValueError) as exc:
            raise BackendUnavailable("Could not sign in to Salesforce.") from exc

    def _call(self, method, path, **kwargs):
        headers = kwargs.pop("headers", {})
        for attempt in (1, 2):
            if not self.token:
                self._log_in()
            try:
                r = self.http.request(method, self.url + path, timeout=30,
                                      headers={**headers, "Authorization": f"Bearer {self.token}"}, **kwargs)
            except requests.RequestException as exc:
                raise BackendUnavailable("Could not reach Salesforce.") from exc
            if r.status_code == 401 and attempt == 1:  # the token expired: sign in again, once
                self.token = None
                continue
            break
        try:
            return r.status_code, r.json()
        except ValueError as exc:
            raise BackendUnavailable(f"Unexpected answer from Salesforce ({r.status_code}).") from exc

    def submit(self, data):
        code, body = self._call("POST", self.PATH, json=data)
        if code == 201:
            return body
        if code == 409:
            raise DuplicateApplication(body["error"])
        if code == 400 and isinstance(body, dict):
            raise ApplicationRefused(body["error"])
        raise BackendUnavailable(f"Salesforce answered {code}.")

    def status(self, reference, email):
        match = re.fullmatch(r"APP-\d{6,9}", reference.strip().upper())
        if not match:
            return None
        code, body = self._call("GET", f"{self.PATH}/{match[0]}", headers={"X-Applicant-Email": email.strip()})
        if code == 200:
            return body
        if code == 404 and isinstance(body, dict):
            return None
        raise BackendUnavailable(f"Salesforce answered {code}.")


def from_environment():
    if os.getenv("PORTAL_BACKEND", "local") == "salesforce":
        return SalesforceBackend(os.environ["SF_INSTANCE_URL"], os.environ["SF_CLIENT_ID"], os.environ["SF_CLIENT_SECRET"])
    return LocalBackend(Path(__file__).resolve().parent.parent / "data")
