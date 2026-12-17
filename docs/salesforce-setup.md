# Salesforce setup

You need a free [Developer Edition org](https://developer.salesforce.com/signup) and the [Salesforce CLI](https://developer.salesforce.com/tools/salesforcecli). Menu names can differ a little between releases.

## 1. Connect and deploy

```bash
cd salesforce
sf org login web --alias admissions --set-default
sf project deploy start --source-dir force-app
sf org assign permset --name Admissions_Manager
sf apex run test --tests ApplicationIntakeTest --tests ApplicationWorkflowTest --code-coverage --result-format human --wait 10
cd ..
```

Assign the permission set before loading data. Without it, the new fields are hidden from you.

## 2. Load data

```bash
python -m etl.generate_source && python -m etl.clean
```

Salesforce's Standard Contact duplicate rule stops a few contacts that share a name with someone already loaded (4 of 250 in the sample). Review them by hand, or deactivate the rule in Setup > **Duplicate Rules** during the load. Then, in this order:

```bash
sf data upsert bulk --sobject Program__c --external-id Code__c --file data/reference/programs.csv --wait 10
sf data upsert bulk --sobject Term__c --external-id Code__c --file data/reference/terms.csv --wait 10
sf data upsert bulk --sobject Contact --external-id Applicant_Id__c --file data/clean/sample/contacts.csv --wait 10
sf data upsert bulk --sobject Application__c --external-id External_Id__c --file data/clean/sample/applications.csv --wait 10
sf data upsert bulk --sobject Application_Document__c --external-id External_Id__c --file data/clean/sample/documents.csv --wait 10
```

Use the `sample` folder. A free org holds 5 MB, which is about 2,500 records. If you turned the duplicate rule off, turn it on again.

## 3. Reports, dashboard and flow

The **Chase Missing Documents** flow comes with step 1. It runs daily.

1. In Salesforce, open Reports > New Folder. Label it `Admissions Reports` with the unique name `AdmissionsReports`.
2. Run `python3 salesforce/scripts/create_reports.py`. It creates the four reports and prints their totals.
3. In `salesforce/reporting/main/default/dashboards/Admissions_Dashboards/Enrollment_Overview.dashboard-meta.xml`, replace `YOUR_ORG_USERNAME` with your Salesforce username. Then run `cd salesforce && sf project deploy start --source-dir reporting`.

4. Share both folders with your staff: open Reports, then Dashboards, find the Admissions folder, choose Share and add each person or group with **View** access. New folders are visible only to you.

Known limit: permission sets can add access but not remove it. A user on a standard profile can still edit students through that profile, even with the read-only analyst permission set. For a real school, give analysts a profile with minimum access.

You can also build the reports by hand in the report builder. Still to do by hand:

- [ ] **Record page:** in Lightning App Builder, add a Path on Status and put the Documents list at the top.
- [ ] **Assign counselors:** open each Program and fill in Counselor.

To check the whole org at once, run `python3 salesforce/scripts/check_live_org.py`. It creates two made-up applications and sends a real email to the address you enter.

## 4. Roles

| Permission set | Can do |
|---|---|
| Admissions Counselor | Work applications and documents. No decisions. |
| Admissions Manager | The same, plus decisions, programs and terms |
| Enrollment Analyst | Read only |
| Portal Integration | Call the portal API and nothing else |

A Developer Edition org has two full user licenses. Create one extra user and change its permission set to test each role. Give it the Standard User or Minimum Access profile, not System Administrator.

## 5. Email

Setup > **Deliverability**: set the access level to **All email**. Free orgs can send only a few emails per day, so use your own address.

## 6. Connect the portal

1. Setup > **External Client App Manager** > New. Turn on OAuth, add the scope **Manage user data via APIs (api)**, and use `https://localhost` as the callback.
2. Turn on the **Client Credentials Flow** and choose the user it runs as. In a real school this is a separate user with only the Portal Integration permission set.
3. Assign that user the Portal Integration permission set.
4. Run `python -m portal.connect`. It asks for your org address, the consumer key and the secret at a hidden prompt, tests the sign-in and writes `.env`.
5. Run `flask --app portal.app run`. In a second terminal, run `python -m portal.live_check you@example.com`. It applies, applies again, tries a bad GPA and checks the status page.
