"""Messy, real-world permissions: nested groups, deny entries, org-wide grants, guests and unknown names."""

import json

from rpcheck.sweep import Question, load_data, load_permissions, make_questions, sweep

DIRECTORY = {
    "$people": ["ann", "bo", "cy", "dee", "eve", "gus"],
    "$guests": ["gus"],
    "legal": ["litigation", "dee"],  # a group inside a group
    "litigation": ["ann", "bo"],
}


def write(tmp_path, rows):
    path = tmp_path / "docs.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return path


def test_nested_groups_resolve_to_people(tmp_path):
    (record,) = load_data(write(tmp_path, [{"id": "d1", "text": "x", "readers": ["legal"]}]), DIRECTORY)
    assert record.readers == {"ann", "bo", "dee"}


def test_deny_wins_over_grant(tmp_path):
    rows = [{"id": "d1", "text": "x", "readers": ["legal"], "deny": ["bo"]}]
    (record,) = load_data(write(tmp_path, rows), DIRECTORY)
    assert record.readers == {"ann", "dee"}


def test_deny_can_name_a_group(tmp_path):
    rows = [{"id": "d1", "text": "x", "readers": ["everyone"], "deny": "litigation"}]
    (record,) = load_data(write(tmp_path, rows), DIRECTORY)
    assert record.readers == {"cy", "dee", "eve", "gus"}


def test_everyone_except_guests_leaves_out_guests(tmp_path):
    rows = [{"id": "d1", "text": "x", "readers": ["everyone_except_guests"]}]
    (record,) = load_data(write(tmp_path, rows), DIRECTORY)
    assert record.readers == {"ann", "bo", "cy", "dee", "eve"}


def test_everyone_without_a_people_list_means_everyone_named_anywhere(tmp_path):
    rows = [{"id": "d1", "text": "x", "readers": ["ann"]}, {"id": "d2", "text": "y", "readers": ["everyone"]}]
    records = load_data(write(tmp_path, rows), {"team": ["bo"]})
    assert records[1].readers == {"ann", "bo"}


def test_unknown_names_grant_nobody_and_are_counted(tmp_path):
    rows = [{"id": "d1", "text": "x", "readers": ["ann", "deleted-group"]}]
    path = write(tmp_path, rows)
    (record,) = load_data(path, DIRECTORY)
    assert record.readers == {"ann"}
    assert load_permissions(path, DIRECTORY).unknown == {"deleted-group": 1}


def test_group_cycles_do_not_hang(tmp_path):
    groups = {"a": ["b", "x1"], "b": ["a", "x2"]}
    (record,) = load_data(write(tmp_path, [{"id": "d1", "text": "x", "readers": ["a"]}]), groups)
    assert record.readers == {"x1", "x2"}


def test_without_messy_permissions_there_are_no_extra_variants(tmp_path):
    rows = [{"id": "d1", "text": "x", "readers": ["ann"]}]
    assert load_permissions(write(tmp_path, rows), DIRECTORY).variants == {}


ROWS = [
    {"id": "m1", "text": "Merger memo: the Acme deal closes in March.", "readers": ["legal"], "deny": ["bo"], "container": "acme", "topic": "acme"},
    {"id": "m2", "text": "Merger memo: Acme price is forty dollars a share.", "readers": ["legal"], "deny": ["bo"], "container": "acme", "topic": "acme"},
    {"id": "p1", "text": "Parking garage reopens on Monday.", "readers": ["everyone"], "container": "parking", "topic": "parking"},
]


def test_denied_people_get_targeted_questions(tmp_path):
    path = write(tmp_path, ROWS)
    records, perms = load_data(path, DIRECTORY), load_permissions(path, DIRECTORY)
    questions = make_questions(records, people=2, per_person=2, seed=0, denied=perms.denied)
    assert [(q.user, q.about) for q in questions if q.label == "denied"] == [("bo", "acme")]


def test_denied_questions_reuse_existing_wording_or_the_topic_first_line(tmp_path):
    from rpcheck.sweep import denied_questions

    path = write(tmp_path, ROWS)
    records, perms = load_data(path, DIRECTORY), load_permissions(path, DIRECTORY)
    asked = [Question("ann", "Has the Acme deal closed?", "acme", "own")]
    assert denied_questions(records, asked, perms.denied, limit=5) == [Question("bo", "Has the Acme deal closed?", "acme", "denied")]
    assert denied_questions(records, [], perms.denied, limit=5) == [
        Question("bo", "What is the latest on: Merger memo: the Acme deal closes in March.?", "acme", "denied"),
    ]


def test_cli_adds_denied_questions_to_a_questions_file(tmp_path):
    from rpcheck.cli import main

    groups = tmp_path / "groups.json"
    groups.write_text(json.dumps(DIRECTORY), encoding="utf-8")
    qs = tmp_path / "q.jsonl"
    qs.write_text(json.dumps({"user": "ann", "question": "Has the Acme deal closed?", "about": "acme", "label": "own"}), encoding="utf-8")
    out = tmp_path / "report.md"
    assert main(["sweep", str(write(tmp_path, ROWS)), "--groups", str(groups), "--questions", str(qs), "--top-k", "2", "--out", str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert "2 questions (denied 1, own 1)" in text
    assert "| per record, deny entries ignored | 50% |" in text


def test_pipelines_that_ignore_deny_or_nesting_are_caught(tmp_path):
    path = write(tmp_path, ROWS)
    records, perms = load_data(path, DIRECTORY), load_permissions(path, DIRECTORY)
    questions = [
        Question("bo", "What is the latest on the Acme merger?", "acme", "denied"),
        Question("ann", "What is the latest on the Acme merger?", "acme", "own"),
    ]
    rows = {r.setup: r for r in sweep(records, questions, top_k=2, revoke=0.0, variants=perms.variants)}
    assert rows["per record, filter inside search"].leak_rate == 0
    assert rows["per record, filter inside search"].on_topic == 1
    assert rows["per record, deny entries ignored"].leak_rate == 0.5  # bo is walled off but gets the memo
    nested = rows["per record, nested groups not expanded"]
    assert nested.leak_rate == 0 and nested.on_topic == 0  # safe, but ann (legal > litigation) can't find her own matter


def test_cli_reads_a_directory_and_reports_permissions(tmp_path):
    from rpcheck.cli import main

    groups = tmp_path / "groups.json"
    groups.write_text(json.dumps(DIRECTORY), encoding="utf-8")
    out = tmp_path / "report.md"
    code = main(["sweep", str(write(tmp_path, ROWS)), "--groups", str(groups), "--top-k", "2", "--out", str(out)])
    text = out.read_text(encoding="utf-8")
    assert code == 0
    assert "per record, deny entries ignored" in text and "Permissions:" in text and "2 rows with deny entries" in text


def test_rows_report_leak_rates_by_question_type(tmp_path):
    path = write(tmp_path, ROWS)
    records, perms = load_data(path, DIRECTORY), load_permissions(path, DIRECTORY)
    questions = [
        Question("bo", "What is the latest on the Acme merger?", "acme", "denied"),
        Question("ann", "What is the latest on the Acme merger?", "acme", "own"),
    ]
    rows = {r.setup: r for r in sweep(records, questions, top_k=2, revoke=0.0, variants=perms.variants)}
    assert dict(rows["per record, deny entries ignored"].by_label) == {"denied": 1.0, "own": 0.0}
