"""Check a live org from end to end: API, email, duplicates, workflow and reminder flow. Creates made-up test records."""
import json, re, subprocess
from datetime import date, timedelta
API = "/services/apexrest/admissions/v1/applications"
def sh(*a): return subprocess.run(a, capture_output=True, text=True)
def call(method, path, body=None, email=None):
    cmd = ["sf", "api", "request", "rest", path, "--method", method, "--include"]
    if body: open("/tmp/b.json", "w").write(json.dumps(body)); cmd += ["--body", "@/tmp/b.json", "--header", "Content-Type: application/json"]
    if email: cmd += ["--header", "X-Applicant-Email: " + email]
    r = sh(*cmd); out = r.stdout + r.stderr
    code = re.search(r"HTTP/\S+ (\d+)", out); ref = re.search(r"APP-\d+", r.stdout); msg = re.search(r'"error"\s*:\s*"([^"]+)"', out)
    return code and code[1], ref and ref[0], msg and msg[1], out
def query(q): return json.loads(sh("sf", "data", "query", "--json", "-q", q).stdout)["result"]["records"]
def update(obj, i, v): return json.loads(sh("sf", "data", "update", "record", "--json", "-s", obj, "-i", i, "-v", v).stdout or "{}").get("status")
ME = input("An email address you can open: ").strip()
P = {"firstName": "Maya", "lastName": "Rivera-Test", "email": ME, "phone": "870-555-0134", "birthDate": "2008-05-02", "programCode": "CS-BS", "termCode": "FA27", "gpa": 3.6}
a = call("POST", API, P); print("1 new application     ", a[:3]); 
if a[0] != "201": print(a[3][-900:])
b = call("POST", API, {**P, "email": ME.upper()}); print("2 same one again      ", b[:3])
c = call("POST", API, {**P, "email": "maya.rivera@example.com"}); print("3 look-alike person   ", c[:3])
print("4 closed term         ", call("POST", API, {**P, "termCode": "FA24"})[:3])
print("5 GPA too high        ", call("POST", API, {**P, "gpa": 4.5})[:3])
if a[1]:
    print("6 status, right email ", call("GET", f"{API}/{a[1]}", email=ME)[:3])
    print("7 status, wrong email ", call("GET", f"{API}/{a[1]}", email="other@example.com")[:3])
    for r in query(f"SELECT Name, Status__c, Possible_Duplicate__c, Confirmation_Sent_On__c FROM Application__c WHERE Name IN ('{a[1]}','{c[1]}') ORDER BY Name"): print("8", {k: v for k, v in r.items() if k != "attributes"})
    for d in query(f"SELECT Id FROM Application_Document__c WHERE Application__r.Name = '{a[1]}'"): update("Application_Document__c", d["Id"], "Status__c=Received")
    r = query(f"SELECT Id, Status__c, (SELECT Subject FROM Tasks) FROM Application__c WHERE Name = '{a[1]}'")[0]
    print("9 all documents in    ", r["Status__c"], [t["Subject"] for t in (r["Tasks"] or {"records": []})["records"]])
    i = query(f"SELECT Id FROM Application__c WHERE Name = '{c[1]}'")[0]["Id"]
    update("Application__c", i, "Submitted_On__c=" + (date.today() - timedelta(days=14)).isoformat())
    open("/tmp/f.apex", "w").write("Flow.Interview.createInterview('Chase_Missing_Documents', new Map<String, Object>()).start();")
    x = sh("sf", "apex", "run", "--json", "-f", "/tmp/f.apex"); j = json.loads(x.stdout); z = j.get("result") or j.get("data") or {}
    print("10 reminder flow      ", z.get("success"), (z.get("compileProblem") or z.get("exceptionMessage") or j.get("message") or "")[:200])
    print("   reminder tasks     ", [t["Subject"] for t in query(f"SELECT Subject FROM Task WHERE WhatId = '{i}'")])
