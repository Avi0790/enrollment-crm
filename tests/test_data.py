import pytest

from etl import clean, evaluate, generate_source
from portal import backends
from reporting import build


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    d = tmp_path_factory.mktemp("data")
    generate_source.main(people=1500, seed=11, out=d / "raw")
    report = clean.main(d / "raw", d / "clean")
    return d, report


def test_formats():
    assert clean.clean_date("Mar 04, 2005") == clean.clean_date("03/04/2005") == "2005-03-04"
    assert clean.clean_date("00/00/0000") == ""
    assert clean.clean_phone("+1 870 555 0134") == "870-555-0134"
    assert clean.clean_email(" A@Example.COM ") == "a@example.com" and clean.clean_email("no email") == ""
    assert [clean.clean_gpa(v) for v in ("3.456", "88", "n/a", "nan", "")] == ["3.46", "", "", "", ""]
    assert clean.clean_name("O'Brien") == "O'Brien"


def person(i, first="Robert", last="Hill", email="", phone="", dob="2004-02-03"):
    return {"id": i, "first": first, "last": last, "email": email, "phone": phone, "dob": dob}


def test_matching_rules():
    groups, unsure = clean.match_people([
        person("1", email="r@x.co"), person("2", "Bob"), person("3", "Rboert"),   # one person, three spellings
        person("6", last="Hlil"),                                                  # probably the same person, but not certain
        person("4", "Grace"),                                                      # a twin
        person("5", "Robert", email="r@x.co", dob="1970-01-01"),                   # a parent sharing the email
    ])
    assert groups["1"] == groups["2"] == groups["3"]
    assert groups["6"] != groups["1"]  # too short a name to be sure: "Hill" and "Hlil" are only 75% alike
    assert len({groups["1"], groups["4"], groups["5"]}) == 3
    assert ("1", "4", "name") in unsure and ("1", "5", "email") in unsure


def test_misspelled_last_name():
    groups, _ = clean.match_people([person("1", last="Rodriguez"), person("2", last="Rodrigeuz"), person("3", last="Robinson")])
    assert groups["1"] == groups["2"] != groups["3"]


def test_every_row_is_accounted_for(run):
    for table in ("applicants", "applications", "documents"):
        t = run[1][table]
        assert t["read"] == t["loaded"] + t["joined_as_duplicates"] + t["rejected"]


def test_loaded_files_satisfy_salesforce_rules(run):
    contacts, apps, docs = (clean.read(n, run[0] / "clean") for n in ("contacts", "applications", "documents"))
    people, ids = {c["Applicant_Id__c"] for c in contacts}, {a["External_Id__c"] for a in apps}
    assert len(people) == len(contacts) and len(ids) == len(apps)
    assert all(a["Applicant__r.Applicant_Id__c"] in people for a in apps)
    assert all(d["Application__r.External_Id__c"] in ids for d in docs) and len({d["External_Id__c"] for d in docs}) == len(docs)
    keys = [(a["Applicant__r.Applicant_Id__c"], a["Program__r.Code__c"], a["Term__r.Code__c"]) for a in apps]
    assert len(set(keys)) == len(keys)  # the unique Application Key
    for a in apps:
        assert not a["Decision_On__c"] or a["Submitted_On__c"] <= a["Decision_On__c"]
    assert all(c["LastName"] for c in contacts)


def test_matching_score_stays_high(run):
    score = evaluate.main(run[0] / "raw", run[0] / "clean")
    assert score["precision"] >= 0.98 and score["recall"] >= 0.90


def test_sample_fits_a_free_org(run):
    assert sum(len(clean.read(n, run[0] / "clean" / "sample")) for n in ("contacts", "applications", "documents")) < 1800


def test_reports_agree_with_the_data(run):
    results = build.main(run[0] / "clean", run[0] / "w.db", run[0] / "pbi")
    header, rows = results["v_funnel_by_term"]
    assert sum(r[header.index("applications")] for r in rows) == run[1]["applications"]["loaded"]
    apps = clean.read("applications", run[0] / "clean")
    assert sum(r[header.index("enrolled")] for r in rows) == sum(a["Status__c"] == "Enrolled" for a in apps)
    assert "@" not in (run[0] / "pbi" / "fact_application.csv").read_text()


def test_portal_and_reference_data_use_the_same_codes():
    ref = clean.ROOT / "data" / "reference"
    assert dict(backends.PROGRAMS) == {r["Code__c"]: r["Name"] for r in clean.read("programs", ref)}
    assert dict(backends.TERMS) == {r["Code__c"]: r["Name"] for r in clean.read("terms", ref) if r["Open__c"] == "true"}
