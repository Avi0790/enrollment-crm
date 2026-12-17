"""Create the four admissions reports in a report folder named AdmissionsReports. Run after deploying force-app."""
import json, subprocess
A = "/services/data/v64.0/analytics"
def rest(method, path, body=None):
    cmd = ["sf", "api", "request", "rest", A + path, "--method", method]
    if body is not None:
        open("/tmp/body.json", "w").write(json.dumps(body)); cmd += ["--body", "@/tmp/body.json", "--header", "Content-Type: application/json"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    try: out = json.loads(r.stdout)
    except ValueError: raise SystemExit(f"{method} {path}: {r.stdout[-900:]} {r.stderr[-900:]}")
    if r.returncode or isinstance(out, list): raise SystemExit(f"{method} {path}: {json.dumps(out)[:1500]}")
    return out
def query(soql):
    r = subprocess.run(["sf", "data", "query", "--json", "-q", soql], capture_output=True, text=True)
    return json.loads(r.stdout)["result"]["records"]
found = query("SELECT Id FROM Folder WHERE DeveloperName = 'AdmissionsReports' AND Type = 'Report'")
if not found: raise SystemExit("First create a report folder in Salesforce: label Admissions Reports, unique name AdmissionsReports.")
FOLDER = found[0]["Id"]
APP, DOC = "Application__c.", "Application_Document__c."
DATE = {"column": APP + "Submitted_On__c", "durationValue": "CUSTOM", "startDate": None, "endDate": None}
def group(f): return [{"name": f, "sortOrder": "Asc", "dateGranularity": "None", "sortAggregate": None}]
def flt(f, op, v): return {"column": f, "operator": op, "value": v, "filterType": "fieldValue"}
def chart(g, s): return {"chartType": "Horizontal Bar", "groupings": [g], "summaries": [s], "summaryAxisLocations": ["Y"], "hasLegend": False, "showChartValues": True, "legendPosition": None, "title": None}
base = {"folderId": FOLDER, "scope": "organization", "showGrandTotal": True, "showSubtotals": True, "hasRecordCount": True, "hasDetailRows": True}
REPORTS = [
 {"name": "Application by Status", "developerName": "Application_by_Status", "reportType": {"type": "CustomEntity$Application__c"}, "reportFormat": "MATRIX",
  "detailColumns": ["CUST_NAME"], "aggregates": ["RowCount"], "groupingsDown": group(APP + "Term__c"), "groupingsAcross": group(APP + "Status__c"),
  "chart": {"chartType": "Horizontal Bar Stacked", "groupings": [APP + "Term__c", APP + "Status__c"], "summaries": ["RowCount"], "summaryAxisLocations": ["Y"], "hasLegend": True, "legendPosition": "Right", "showChartValues": False, "title": None}},
 {"name": "Days to Decision", "developerName": "Days_to_Decision", "reportType": {"type": "CustomEntity$Application__c"}, "reportFormat": "SUMMARY",
  "detailColumns": ["CUST_NAME", APP + "Days_To_Decision__c", APP + "Decision_On__c"], "aggregates": ["a!" + APP + "Days_To_Decision__c", "RowCount"],
  "groupingsDown": group(APP + "Program__c"), "reportFilters": [flt(APP + "Decision_On__c", "notEqual", "")], "chart": chart(APP + "Program__c", "a!" + APP + "Days_To_Decision__c")},
 {"name": "Missing Documents", "developerName": "Missing_Documents", "reportType": {"type": "CustomEntityCustomEntity$Application__c$Application_Document__c"}, "reportFormat": "SUMMARY",
  "detailColumns": ["CUST_NAME", APP + "Applicant__c", APP + "Submitted_On__c"], "aggregates": ["RowCount"], "groupingsDown": group(DOC + "Type__c"),
  "reportFilters": [flt(APP + "Status__c", "equals", "Submitted"), flt(DOC + "Status__c", "equals", "Requested")], "chart": chart(DOC + "Type__c", "RowCount")},
 {"name": "Possible Duplicates", "developerName": "Possible_Duplicates", "reportType": {"type": "CustomEntity$Application__c"}, "reportFormat": "SUMMARY",
  "detailColumns": ["CUST_NAME", APP + "Applicant__c", APP + "Term__c", APP + "Submitted_On__c"], "aggregates": ["RowCount"], "groupingsDown": group(APP + "Program__c"),
  "reportFilters": [flt(APP + "Possible_Duplicate__c", "equals", "True")], "chart": chart(APP + "Program__c", "RowCount")},
]
have = {r["Name"]: r["Id"] for r in query(f"SELECT Id, Name FROM Report WHERE OwnerId = '{FOLDER}'")}
for r in REPORTS:
    if r["name"] not in have:
        have[r["name"]] = rest("POST", "/reports", {"reportMetadata": {**base, "standardDateFilter": DATE, **r}})["reportMetadata"]["id"]
for name, i in have.items():
    o = rest("GET", f"/reports/{i}?includeDetails=false"); m = o["reportMetadata"]
    print(f"\n{name} {i} {m['developerName']} scope={m['scope']} chart={(m['chart'] or {}).get('chartType')}", m["aggregates"])
    print("  total", [a["label"] for a in o["factMap"]["T!T"]["aggregates"]])
    for g in o["groupingsDown"]["groupings"]: print("  ", g["label"], [a["label"] for a in o["factMap"][g["key"] + "!T"]["aggregates"]])
