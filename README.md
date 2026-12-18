# Enrollment management and student admissions CRM

![tests](https://github.com/Avi0790/enrollment-crm/actions/workflows/tests.yml/badge.svg)

An admissions system for a small university. Students apply and check their status on a web form. Staff work the applications in Salesforce. Reports come from SQL and Power BI.

All people and records are made up.

**Tools:** Salesforce (custom objects, Apex, REST API, permission sets) · Python (Flask) · SQL (SQLite) · Power BI · pytest

![Salesforce dashboard](docs/images/dashboard.png)

![Application form](docs/images/apply.png)

![Power BI report, overview page](docs/images/powerbi-overview.png)

## What it does

| Feature | How |
|---|---|
| Student application form | Flask form with server-side checks, sent to a custom Salesforce REST endpoint |
| Confirmation email | Sent by Salesforce with a reference number and the missing documents |
| Status tracking | Reference number and email are both needed, so one student cannot look up another |
| Duplicate detection | Repeat applications are refused. Look-alike people are flagged for staff and never merged automatically. |
| Workflow | The last document moves an application to review and creates a task. Steps cannot be skipped. |
| Follow-up | A daily flow creates a task when documents are still missing 14 days after an application |
| Roles | Counselor, manager, analyst and portal user. Only managers can record a decision. |
| Data migration | Cleans three messy files, joins duplicate people, checks that every row is accounted for |
| Reporting | SQL views and a Power BI star schema, plus Salesforce reports and a dashboard: funnel, yield, seats filled, days to decision |
| Testing | 35 Python tests, 10 Apex test methods, and an 18-case UAT plan linked to 12 requirements |

## How it fits together

```mermaid
flowchart LR
    S[Student] --> P[Flask portal]
    P -->|REST + OAuth| A[Salesforce: Apex rules and objects]
    A -->|Confirmation email| S
    O[Old CSV files] --> E[Python cleanup] -->|Bulk API| A
    E --> Q[SQL views] --> B[Power BI]
    C[Admissions staff] --> A
```

## Migration results

Measured on the generated data with `python -m etl.clean` and `python -m etl.evaluate`. The scores describe this test data. Real records will behave differently.

| | Read | Loaded | Joined as duplicates | Set aside |
|---|---|---|---|---|
| Applicants | 5,477 | 5,070 | 407 | 0 |
| Applications | 5,976 | 5,529 | 402 | 45 |
| Documents | 17,928 | 16,587 | 1,206 | 135 |

Duplicate matching found 406 of the 428 planted duplicate pairs (95%) and joined 2 pairs wrongly (precision 99.5%). Another 247 uncertain pairs, such as twins, are listed for a person to check.

## Status

- [x] Portal in local mode, data cleanup and SQL reports: built and tested
- [x] Salesforce app deployed to a Developer Edition org: 10 of 10 Apex tests pass (98% coverage, measured on the first deploy)
- [x] Four Salesforce reports, a dashboard and a scheduled flow
- [x] Live check in the org: API, duplicate rules, status lookup, document workflow and reminder flow
- [x] Portal signed in to the org with its own OAuth client (client credentials flow, API-only user): all 5 checks in `portal/live_check.py` passed against the live org
- [x] Power BI report: three pages on a star schema of 22,127 rows, totals checked against the SQL views ([pictures](docs/power-bi.md))

Not done: user acceptance testing with outside testers. The [plan](docs/uat-plan.md) and 18 cases are written, and `uat/results.csv` is empty until someone runs them.

## A bug the live check found

All 9 Apex tests at the time passed, but the first live check showed that the status page could not find any application. The email travels in a request header. Its name can reach Apex in lowercase, and Apex map keys are case sensitive. The tests set the header with the same capitals as the code, so they missed it. The lookup now ignores case, and the test sends the lowercase name.

## Two access problems the role check found

Checking each role's access in the live org showed that staff could not open student records, and that the report folders were visible only to the administrator. The earlier checks had run as an administrator, who sees everything.

Salesforce keeps a contact without an account private to its owner. Every student now belongs to one Applicants account, and a test opens student records as each role. The folders are shared with staff as part of the setup guide.

## Run it

Requires Python 3.11+.

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python -m pytest

python -m etl.generate_source     # make the messy source files
python -m etl.clean               # clean them
python -m etl.evaluate            # score the duplicate matching
python -m reporting.build         # SQL reports and Power BI files

flask --app portal.app run        # http://127.0.0.1:5000
```

The portal starts in local mode: it keeps applications in SQLite and writes confirmation emails to `data/outbox/`. To use Salesforce, follow [the setup guide](docs/salesforce-setup.md).

## Documents

- [Process maps, before and after](docs/process-map.md)
- [Requirements and where each is tested](docs/requirements.md)
- [Implementation plan and go-live checklist](docs/implementation-plan.md)
- [UAT plan](docs/uat-plan.md), [test cases](uat/test-cases.csv) and [results log](uat/results.csv) (empty, not run yet)
- [Salesforce setup](docs/salesforce-setup.md) and [Power BI guide](docs/power-bi.md)

## Layout

```
salesforce/   objects, Apex, permission sets (Salesforce DX)
portal/       application form and status page
etl/          make, clean and score the source data
reporting/    SQL schema, views and Power BI files
uat/          test cases, results, summary
tests/        Python tests
docs/         process maps, plans and guides
```
