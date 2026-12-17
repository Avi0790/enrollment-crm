import json
import re

import pytest
import requests

from portal import backends
from portal.app import create_app

GOOD = {"first_name": "Maya", "last_name": "Rivera", "email": "Maya@Example.com", "phone": "870-555-0134",
        "birth_date": "2008-05-02", "program": "CS-BS", "term": "FA27", "gpa": "3.6"}


@pytest.fixture
def local(tmp_path):
    return backends.LocalBackend(tmp_path)


@pytest.fixture
def client(local):
    return create_app(local, {"TESTING": True, "WTF_CSRF_ENABLED": False}).test_client()


def submit(client, **changes):
    return client.post("/", data={**GOOD, **changes}, follow_redirects=True)


def test_application_gets_reference_checklist_and_email(client, tmp_path):
    page = submit(client)
    assert page.status_code == 200
    reference = re.search(r"APP-\d{6}", page.text)[0]
    assert page.text.count("Requested") == 3
    email = (tmp_path / "outbox" / f"{reference}.txt").read_text()
    assert "To: maya@example.com" in email and reference in email


def test_same_application_twice_is_refused_even_with_other_capitals(client):
    submit(client)
    page = submit(client, email="MAYA@EXAMPLE.COM")
    assert page.status_code == 409 and "already applied" in page.text
    assert submit(client, program="MBA").status_code == 200  # another program is fine


def flags(local):
    with local._connect() as db:
        return [r[0] for r in db.execute("SELECT possible_duplicate FROM application ORDER BY id")]


def test_lookalikes_are_flagged_not_merged(client, local):
    submit(client)
    submit(client, email="maya.r@example.com", last_name="RIVERA")          # same name and birth date, new email
    submit(client, email="else@example.com", birth_date="2007-01-01")        # same last name only
    submit(client, birth_date="2005-09-09", first_name="Leo", program="MBA")  # shared family email
    assert flags(local) == [0, 1, 0, 1]


@pytest.mark.parametrize("field,value", [
    ("first_name", "  "), ("email", "not-an-email"), ("phone", "call me"), ("birth_date", "2030-01-01"), ("birth_date", ""),
    ("program", ""), ("program", "FAKE"), ("term", "SP99"), ("gpa", "4.5"), ("gpa", "-1"), ("gpa", "NaN"), ("last_name", "x" * 81),
])
def test_bad_answers_are_refused(client, local, field, value):
    page = submit(client, **{field: value})
    assert 'aria-invalid="true"' in page.text
    assert flags(local) == []


def test_status_needs_the_matching_email(client):
    reference = re.search(r"APP-\d{6}", submit(client).text)[0]
    ask = lambda r, e: client.post("/status", data={"reference": r, "email": e})
    assert "Computer Science BS" in ask(reference.lower(), "maya@example.com").text
    assert ask(reference, "other@example.com").status_code == 404
    assert ask("APP-999999", "maya@example.com").status_code == 404
    assert ask("' OR 1=1", "maya@example.com").status_code == 404


def test_names_are_escaped_and_csrf_is_on(local, tmp_path):
    app = create_app(local, {"TESTING": True})
    page = app.test_client().post("/", data={**GOOD, "first_name": "<script>x</script>"})
    assert "<script>x" not in page.text
    assert flags(local) == []  # no CSRF token, so nothing was saved


class FakeSalesforce:
    """Plays the part of requests.Session and records what was sent."""
    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def _next(self, method, url, kwargs):
        self.calls.append((method, url, kwargs))
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        r = requests.Response()
        r.status_code, r._content = answer[0], json.dumps(answer[1]).encode() if not isinstance(answer[1], bytes) else answer[1]
        return r

    def post(self, url, **kwargs):
        return self._next("POST", url, kwargs)

    def request(self, method, url, **kwargs):
        return self._next(method, url, kwargs)


TOKEN = (200, {"access_token": "t1"})
RESULT = {"reference": "APP-000007", "program": "P", "term": "T", "status": "Submitted", "submittedOn": "2026-12-17", "documents": []}


def salesforce(*answers):
    fake = FakeSalesforce(*answers)
    return backends.SalesforceBackend("https://org.example.com/", "id", "secret", fake), fake


def test_salesforce_submit_sends_the_fields_apex_expects():
    backend, fake = salesforce(TOKEN, (201, RESULT))
    client = create_app(backend, {"TESTING": True, "WTF_CSRF_ENABLED": False}).test_client()
    assert "APP-000007" in submit(client).text
    method, url, sent = fake.calls[1]
    assert (method, url) == ("POST", "https://org.example.com/services/apexrest/admissions/v1/applications")
    assert sent["headers"]["Authorization"] == "Bearer t1"
    assert set(sent["json"]) == {"firstName", "lastName", "email", "phone", "birthDate", "programCode", "termCode", "gpa"}


def test_salesforce_expired_token_is_renewed_once():
    backend, fake = salesforce(TOKEN, (401, [{"errorCode": "INVALID_SESSION_ID"}]), (200, {"access_token": "t2"}), (200, RESULT))
    assert backend.status("app-000007", "a@example.com") == RESULT
    assert fake.calls[-1][2]["headers"] == {"X-Applicant-Email": "a@example.com", "Authorization": "Bearer t2"}
    assert "a@example.com" not in fake.calls[-1][1]


def test_salesforce_errors_are_told_apart():
    with pytest.raises(backends.DuplicateApplication):
        salesforce(TOKEN, (409, {"error": "dup"}))[0].submit({})
    with pytest.raises(backends.ApplicationRefused):
        salesforce(TOKEN, (400, {"error": "closed"}))[0].submit({})
    assert salesforce(TOKEN, (404, {"error": "none"}))[0].status("APP-000001", "a@b.co") is None
    for answers in [(requests.ConnectionError(),), (TOKEN, requests.Timeout()), (TOKEN, (500, {"error": "x"})), (TOKEN, (503, b"<html>")), ((400, {}),)]:
        with pytest.raises(backends.BackendUnavailable):
            salesforce(*answers)[0].submit({})


def test_outage_shows_a_clear_page():
    backend, _ = salesforce(requests.ConnectionError())
    page = submit(create_app(backend, {"TESTING": True, "WTF_CSRF_ENABLED": False}).test_client())
    assert page.status_code == 503 and "can&#39;t reach" in page.text
