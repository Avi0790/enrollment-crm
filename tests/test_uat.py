from uat.summary import HERE, read, summarize

CASES = [{"case": "01"}, {"case": "02"}]


def row(case, round_, result, defect="", status="", tester="T1"):
    return {"case": case, "round": round_, "date": "2027-01-05", "tester": tester, "result": result, "defect_id": defect, "defect_status": status}


def test_summary_counts_retests():
    text = summarize(CASES, [row("01", "1", "Pass"), row("02", "1", "Fail", "D1", "Open"), row("02", "2", "Pass", "D1", "Closed", "T2")])
    assert "Cases run: 2 of 2, by 2 tester(s)" in text
    assert "first time: 1 of 2" in text and "Passing now: 2 of 2" in text and "Defects found: 1, closed: 1" in text


def test_no_made_up_numbers():
    assert "No UAT results yet" in summarize(CASES, [])
    assert "Fix these rows" in summarize(CASES, [row("01", "1", "Pass", tester="")])


def test_every_requirement_has_a_case():
    assert {c["requirement"] for c in read(HERE / "test-cases.csv")} == {f"R{i}" for i in range(1, 13)}
