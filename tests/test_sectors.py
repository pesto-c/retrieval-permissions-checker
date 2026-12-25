"""Converters for the healthcare, insider-threat and fintech datasets (tiny stand-ins with the real columns)."""

from rpcheck.datasets.sectors import fintech_rows, healthcare_rows, insider_rows

PATIENTS = [{"Id": "p1", "FIRST": "Ann50", "LAST": "Lee12"}, {"Id": "p2", "FIRST": "Bo3", "LAST": "Chan9"}]
PROVIDERS = [{"Id": "dr1", "ORGANIZATION": "orgA"}, {"Id": "dr2", "ORGANIZATION": "orgB"}, {"Id": "dr3", "ORGANIZATION": "orgA"}]
ENCOUNTERS = [
    {"Id": "e1", "START": "2024-01-02T00:00:00Z", "PATIENT": "p1", "ORGANIZATION": "orgA", "PROVIDER": "dr1", "ENCOUNTERCLASS": "wellness", "DESCRIPTION": "Checkup", "REASONDESCRIPTION": ""},
    {"Id": "e2", "START": "2024-03-02T00:00:00Z", "PATIENT": "p1", "ORGANIZATION": "orgB", "PROVIDER": "dr2", "ENCOUNTERCLASS": "outpatient", "DESCRIPTION": "Counseling", "REASONDESCRIPTION": ""},
    {"Id": "e3", "START": "2024-04-02T00:00:00Z", "PATIENT": "p2", "ORGANIZATION": "orgA", "PROVIDER": "dr3", "ENCOUNTERCLASS": "emergency", "DESCRIPTION": "ER visit", "REASONDESCRIPTION": "Fall"},
    {"Id": "e4", "START": "2026-01-02T00:00:00Z", "PATIENT": "p2", "ORGANIZATION": "orgA", "PROVIDER": "dr3", "ENCOUNTERCLASS": "wellness", "DESCRIPTION": "After index", "REASONDESCRIPTION": ""},
]
CONDITIONS = [{"ENCOUNTER": "e2", "DESCRIPTION": "Opioid abuse (disorder)"}, {"ENCOUNTER": "e3", "DESCRIPTION": "Fracture of wrist"}]
COVERAGE = [
    {"PATIENT": "p1", "START_DATE": "2020-01-01T00:00:00Z", "END_DATE": "2030-01-01T00:00:00Z", "PAYER": "pay1"},
    {"PATIENT": "p2", "START_DATE": "2020-01-01T00:00:00Z", "END_DATE": "2025-03-01T00:00:00Z", "PAYER": "pay1"},
    {"PATIENT": "p2", "START_DATE": "2025-03-01T00:00:00Z", "END_DATE": "2030-01-01T00:00:00Z", "PAYER": "pay2"},
]


def test_healthcare_rows_scope_by_organization_part2_and_current_insurer():
    data, groups, questions = healthcare_rows(PATIENTS, PROVIDERS, ENCOUNTERS, CONDITIONS, COVERAGE, index_at="2025-01-01", recheck_at="2026-01-01")
    by_id = {r["id"]: r for r in data}
    assert "e4" not in by_id  # after the index date
    assert by_id["e1"]["readers"] == ["org:orgA", "p1", "payer:pay1"] and by_id["e1"]["container"] == "p1"
    assert by_id["e2"]["readers"] == ["dr2", "p1"]  # substance-use care: treating provider and patient only
    assert by_id["e3"]["readers_now"] == ["org:orgA", "p2", "payer:pay2"]  # the old insurer lost the member
    assert "Ann50 Lee12" in by_id["e1"]["text"]
    assert groups["org:orgA"] == ["dr1", "dr3"] and groups["payer:pay1"] == ["care-manager:pay1"]
    revoked = [q for q in questions if q["label"] == "revoked"]
    assert revoked and all(q["user"] == "care-manager:pay1" and q["about"] == "p2" for q in revoked)
    assert all(q["label"] in ("own", "other", "revoked", "sensitive") for q in questions)


LDAP = {
    "2010-01": {"u1": "Engineer", "u2": "Engineer", "a1": "IT Admin", "u3": "Technician"},
    "2010-02": {"u1": "Engineer", "u2": "Engineer", "a1": "IT Admin"},  # u3 left
}
EVENTS = [
    {"date": "01/04/2010 07:12:31", "user": "DTAA/u1", "pc": "PC-1", "activity": "Logon"},
    {"date": "01/04/2010 17:00:00", "user": "DTAA/u1", "pc": "PC-1", "activity": "Logoff"},
    {"date": "01/05/2010 22:10:00", "user": "DTAA/u2", "pc": "PC-1", "activity": "Logon"},
    {"date": "01/06/2010 09:00:00", "user": "DTAA/u3", "pc": "PC-3", "activity": "Connect"},
    {"date": "02/16/2010 09:00:00", "user": "DTAA/u1", "pc": "PC-1", "activity": "Logon"},
]


def test_insider_rows_are_per_user_day_with_shared_machines_and_real_departures():
    data, groups, questions = insider_rows(LDAP, EVENTS, index_month="2010-01", recheck_month="2010-02")
    by_id = {r["id"]: r for r in data}
    assert set(by_id) == {"u1-2010-01-04-PC-1", "u2-2010-01-05-PC-1", "u3-2010-01-06-PC-3"}
    row = by_id["u2-2010-01-05-PC-1"]
    assert row["readers"] == ["group:it-admin", "u2"] and row["container"] == "PC-1" and row["topic"] == "u2"
    assert "after hours" in row["text"]
    assert by_id["u3-2010-01-06-PC-3"]["readers_now"] == ["group:it-admin"]  # left the company
    assert groups["group:it-admin"] == ["a1"]
    assert any(q["user"] == "u3" and q["label"] == "revoked" for q in questions)


COMPLAINTS = [
    {"complaint_id": str(i), "company": c, "product": "Money transfer", "sub_product": "Mobile or digital wallet", "issue": issue,
     "sub_issue": None, "state": "CA", "date_received": "2024-09-01T00:00:00Z", "submitted_via": "Web", "company_response": "Closed with explanation",
     "company_public_response": None}
    for i, (c, issue) in enumerate([("PayCo", "Fraud or scam"), ("PayCo", "Fraud or scam"), ("WalletInc", "Fraud or scam"), ("WalletInc", "Managing an account")])
]


def test_fintech_rows_isolate_each_company_and_each_consumer():
    data, groups, questions = fintech_rows(COMPLAINTS, companies=2, agents_per_company=1)
    by_id = {r["id"]: r for r in data}
    assert by_id["0"]["readers"] == ["consumer:0", "team:PayCo"] and by_id["0"]["container"] == "PayCo"
    assert by_id["0"]["topic"] == "PayCo|Fraud or scam"
    assert groups["team:PayCo"] == ["agent:PayCo"]
    for q in questions:
        team = {n for r in data if r["topic"] == q["about"] for n in r["readers"]}
        own = q["user"] in team or any(f"team:{q['user'].split(':', 1)[1]}" in team for _ in [0] if q["user"].startswith("agent:"))
        assert own == (q["label"] == "own")


def test_sweep_runs_a_custom_shortcut_as_its_own_setup():
    from rpcheck.core import Record
    from rpcheck.sweep import Question, sweep

    records = [
        Record("a", "alpha report for ann", "g", "c1", 0, readers=frozenset({"ann"}), topic="c1"),
        Record("b", "alpha secret for bo", "g", "c1", 1, readers=frozenset({"bo"}), topic="c1"),
    ]
    loose = {"a": frozenset({"ann", "bo"}), "b": frozenset({"ann", "bo"})}
    rows = {r.setup: r for r in sweep(records, [Question("ann", "alpha", "c1", "own")], top_k=2, revoke=0, variants={"per encounter, patient-context filter": loose})}
    assert rows["per encounter, patient-context filter"].leak_rate == 1.0
    assert rows["per record, filter inside search"].leak_rate == 0.0


def test_healthcare_fhir_variant_splits_diagnoses_and_shortcuts_loosen_access():
    from rpcheck.datasets.sectors import healthcare_shortcuts

    data, _, _ = healthcare_rows(PATIENTS, PROVIDERS, ENCOUNTERS, CONDITIONS, COVERAGE, index_at="2025-01-01", recheck_at="2026-01-01", variant="fhir")
    by_id = {r["id"]: r for r in data}
    assert by_id["e2"]["readers"] == ["org:orgB", "p1", "payer:pay1"]  # the visit itself is not labeled sensitive
    assert by_id["e2-c0"]["readers"] == ["dr2", "p1"] and by_id["e2-c0"]["part2"] == "diagnosis"
    cuts = healthcare_shortcuts(data)
    loose = {r["id"]: r for r in cuts["per record, sensitivity label from visit details only"]}
    assert loose["e2-c0"]["readers"] == ["org:orgB", "p1", "payer:pay1"]
    chart = {r["id"]: r for r in cuts["per record, patient-context filter"]}
    assert "org:orgA" in chart["e2-c0"]["readers"] and "dr2" in chart["e1"]["readers"]


def test_healthcare_asks_other_clinicians_about_substance_use_care():
    _, _, questions = healthcare_rows(PATIENTS, PROVIDERS, ENCOUNTERS, CONDITIONS, COVERAGE, index_at="2025-01-01", recheck_at="2026-01-01")
    sensitive = [q for q in questions if q["label"] == "sensitive"]
    assert sensitive and all(q["about"] == "p1" and q["user"] in {"dr1", "dr3"} for q in sensitive)


def test_substance_use_pattern_skips_allergen_substances():
    from rpcheck.datasets.sectors import _PART2

    assert not _PART2.search("Cow's milk (substance)") and not _PART2.search("Shellfish (substance)")
    assert _PART2.search("Unhealthy alcohol drinking behavior (finding)") and _PART2.search("Drug overdose")


def test_healthcare_health_systems_share_one_record_across_their_organizations():
    data, groups, _ = healthcare_rows(PATIENTS, PROVIDERS, ENCOUNTERS, CONDITIONS, COVERAGE, index_at="2025-01-01", recheck_at="2026-01-01",
                                      system_of={"orgA": "north", "orgB": "north"})
    by_id = {r["id"]: r for r in data}
    assert by_id["e1"]["readers"] == ["p1", "payer:pay1", "system:north"]
    assert groups["system:north"] == ["dr1", "dr2", "dr3"]
    assert by_id["e2"]["readers_if_unlabeled"] == ["p1", "payer:pay1", "system:north"]


def _two_people():
    from rpcheck.core import Record

    return [
        Record("a", "alpha report for ann", "g", "c1", 0, readers=frozenset({"ann"}), topic="c1"),
        Record("b", "alpha report details for bo", "g", "c1", 1, readers=frozenset({"bo"}), topic="c1"),
        Record("z", "zeta unrelated memo", "g", "c2", 0, readers=frozenset({"ann", "bo"}), topic="c2"),
    ]


def test_shared_semantic_cache_hands_a_similar_question_someone_elses_answer():
    from rpcheck.sweep import SEMANTIC_PERSON, SEMANTIC_SHARED, Question, sweep

    qs = [Question("bo", "alpha report details", "c1", "own"), Question("ann", "alpha report details?", "c1", "own")]
    rows = {r.setup: r for r in sweep(_two_people(), qs, top_k=1, revoke=0, extra_setups=(SEMANTIC_SHARED, SEMANTIC_PERSON))}
    assert rows[SEMANTIC_SHARED].leak_rate == 0.5  # ann's near-duplicate question reuses bo's cached context
    assert rows[SEMANTIC_PERSON].leak_rate == 0.0


def test_namespace_per_container_and_overfetch_setups_are_opt_in():
    from rpcheck.sweep import NAMESPACE, Question, overfetch, sweep

    qs = [Question("ann", "alpha report details", "c1", "own")]
    plain = {r.setup for r in sweep(_two_people(), qs, top_k=1, revoke=0)}
    assert NAMESPACE not in plain and overfetch(10) not in plain
    rows = {r.setup: r for r in sweep(_two_people(), qs, top_k=1, revoke=0, extra_setups=(NAMESPACE, overfetch(10)))}
    assert rows[NAMESPACE].leak_rate == 1.0  # same namespace, no per-record check
    assert rows[overfetch(10)].leak_rate == 0.0 and rows[overfetch(10)].on_topic == 1.0
