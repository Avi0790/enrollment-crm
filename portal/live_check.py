"""Use the running portal like a student would and check the answers. Creates one made-up application.

Start the portal, then run: python -m portal.live_check you@example.com
"""
import re
import sys

import requests

SITE = "http://127.0.0.1:5000"


def post(session, path, data):
    page = session.get(SITE + path, timeout=30).text
    token = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page)[1]
    return session.post(SITE + path, data={**data, "csrf_token": token}, timeout=60)


def main(email):
    student = {"first_name": "Nora", "last_name": "Portal-Check", "email": email, "phone": "870-555-0171",
               "birth_date": "2007-09-14", "program": "CS-BS", "term": "FA27", "gpa": "3.40"}
    s = requests.Session()
    ok = True

    def check(name, passed, seen):
        nonlocal ok
        ok = ok and passed
        print(("PASS" if passed else "FAIL"), name, "-", seen)

    r = post(s, "/", student)
    ref = re.search(r"APP-\d{6,9}", r.text)
    check("apply", r.status_code == 200 and bool(ref), ref[0] if ref else r.status_code)
    if not ref:
        return 1
    r = post(s, "/", {**student, "email": email.upper()})
    check("apply twice is refused", r.status_code == 409, r.status_code)
    r = post(s, "/", {**student, "gpa": "4.5"})
    check("a GPA of 4.5 is refused", "between 0 and 4" in r.text, r.status_code)
    r = post(s, "/status", {"reference": ref[0], "email": email})
    check("status with the right email", r.status_code == 200 and "Submitted" in r.text, r.status_code)
    r = post(s, "/status", {"reference": ref[0], "email": "someone.else@example.com"})
    check("status with the wrong email", r.status_code == 404, r.status_code)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
