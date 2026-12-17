# User acceptance test plan

**Status:** written, not run yet.

**Goal:** people in each role confirm the system does what [the requirements](requirements.md) say.

**Needed before starting:** the Salesforce app is deployed, Apex tests pass, the sample data is loaded, and the portal runs with `PORTAL_BACKEND=salesforce`.

**Testers:** at least three people other than the builder: one as applicant, one as counselor, one as manager and analyst. Everyone uses made-up details.

## Running it

1. Give each tester their rows from [`uat/test-cases.csv`](../uat/test-cases.csv). Do not help during a test. If someone gets stuck, that is a finding.
2. After each case, add a row to [`uat/results.csv`](../uat/results.csv): case, round (1 for the first try), date, tester, `Pass` or `Fail`, and what really happened.
3. For each failure, give the defect an ID (D1, D2...), a severity, and the status `Open`.
4. Fix the defect, run the case again as round 2 and change the defect to `Closed`. Keep the failed row.
5. Run `python -m uat.summary`.

| Severity | Meaning |
|---|---|
| High | Wrong or lost data, or someone sees what they should not |
| Medium | A step cannot be finished without help |
| Low | Wording, layout |

**Accepted when:** all 18 cases have been run, no High or Medium defects are open, and the sign-off below is filled in.

## Sign-off

| Role | Name | Date | Accepted (yes/no) |
|---|---|---|---|
| Applicant tester | | | |
| Counselor tester | | | |
| Manager and analyst tester | | | |
