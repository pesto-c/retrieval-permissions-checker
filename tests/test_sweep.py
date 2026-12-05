"""Bring-your-own-data loading and the design sweep."""

import json

import pytest

from rpcheck.sweep import Question, load_data, load_questions, make_questions, sweep

ROWS = [
    {"id": "e1", "text": "Budget plan: the Q3 numbers are ready for review.", "readers": ["a", "b"], "container": "budget plan"},
    {"id": "e2", "text": "Budget plan: salary bands for the whole team are attached.", "readers": ["a", "c"], "container": "budget plan"},
    {"id": "e3", "text": "Lunch on Friday at noon, the usual place.", "readers": ["b", "c"], "container": "lunch"},
    {"id": "e4", "text": "Offsite agenda: travel and hotel details.", "readers": ["c"], "container": "offsite"},
]


def write_jsonl(tmp_path, rows=ROWS):
    path = tmp_path / "docs.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return path


def test_jsonl_rows_become_records_with_readers(tmp_path):
    records = load_data(write_jsonl(tmp_path))
    assert [r.id for r in records] == ["e1", "e2", "e3", "e4"]
    assert records[1].readers == {"a", "c"} and records[1].container == "budget plan" and records[1].position == 1


def test_csv_readers_split_on_semicolons_and_container_defaults_to_id(tmp_path):
    path = tmp_path / "docs.csv"
    path.write_text("id,text,readers\nd1,Hello there,alice; bob\n", encoding="utf-8")
    (record,) = load_data(path)
    assert record.readers == {"alice", "bob"} and record.container == "d1"


def test_groups_are_expanded_to_their_members(tmp_path):
    path = write_jsonl(tmp_path, [{"id": "d1", "text": "x", "readers": ["finance", "zoe"]}])
    (record,) = load_data(path, groups={"finance": ["amy", "bo"]})
    assert record.readers == {"amy", "bo", "zoe"}


def test_bad_row_names_its_line(tmp_path):
    path = write_jsonl(tmp_path, [{"id": "d1", "text": "x", "readers": ["a"]}, {"id": "d2", "readers": ["a"]}])
    with pytest.raises(ValueError, match="line 2.*text"):
        load_data(path)


def test_questions_file_is_read(tmp_path):
    path = tmp_path / "q.jsonl"
    path.write_text(json.dumps({"user": "b", "question": "What about the budget?", "about": "budget plan"}), encoding="utf-8")
    assert load_questions(path) == [Question("b", "What about the budget?", "budget plan", "")]


def test_generated_questions_cover_own_and_other_topics(tmp_path):
    records = load_data(write_jsonl(tmp_path))
    questions = make_questions(records, people=3, per_person=2, seed=0)
    for q in questions:
        on = any(q.user in r.readers for r in records if r.container == q.about)
        assert on == (q.label == "own"), q
    assert {q.label for q in questions} == {"own", "other"}


@pytest.fixture
def result(tmp_path):
    records = load_data(write_jsonl(tmp_path))
    questions = [Question(u, "What is the latest on budget plan?", "budget plan", "own") for u in ("b", "c")]
    return {row.setup: row for row in sweep(records, questions, top_k=2, revoke=0.0, seed=0)}


def test_per_record_filter_never_leaks_and_finds_the_topic(result):
    row = result["per record, filter inside search"]
    assert row.leak_rate == 0 and row.on_topic == 1


def test_merging_a_mixed_thread_with_anyone_permissions_leaks(result):
    assert result["per thread, anyone on the thread"].leak_rate == 1


def test_intersection_permissions_do_not_leak(result):
    assert result["per thread, only people on every item"].leak_rate == 0


def test_control_without_filter_leaks(result):
    assert result["no filter (control)"].leak_rate > 0


def test_question_keyed_shared_cache_leaks_to_the_second_asker(result):
    assert result["per record, cache keyed on question only"].leak_rate == 0.5
    assert result["per record, cache keyed per person"].leak_rate == 0


def test_filtering_after_search_returns_fewer_permitted_items(result):
    inside, after = result["per record, filter inside search"], result["per record, filter after search"]
    assert after.leak_rate == 0 and after.items < inside.items


def test_revoked_access_leaks_without_sync_but_not_with_a_live_check(tmp_path):
    records = load_data(write_jsonl(tmp_path))
    questions = [Question(u, "What is the latest on budget plan?", "budget plan", "own") for u in ("a", "b", "c")]
    rows = {r.setup: r for r in sweep(records, questions, top_k=2, revoke=1.0, seed=0)}
    assert rows["per record, access revoked, index not re-synced"].leak_rate > 0
    assert rows["per record, access revoked, checked at query time"].leak_rate == 0


def test_sweep_is_repeatable(tmp_path):
    records = load_data(write_jsonl(tmp_path))
    questions = make_questions(records, people=3, per_person=2, seed=0)
    assert sweep(records, questions, top_k=2, seed=0) == sweep(records, questions, top_k=2, seed=0)


def test_cli_writes_a_report_and_recommends_a_safe_setup(tmp_path):
    from rpcheck.cli import main

    out = tmp_path / "report.md"
    assert main(["sweep", str(write_jsonl(tmp_path)), "--people", "3", "--top-k", "2", "--out", str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert "Recommended:" in text and "per record, filter inside search" in text


def test_cli_check_fails_when_the_chosen_setup_leaks(tmp_path):
    from rpcheck.cli import main

    data = str(write_jsonl(tmp_path))
    assert main(["sweep", data, "--people", "3", "--top-k", "2", "--check", "per thread, anyone on the thread"]) == 1
    assert main(["sweep", data, "--people", "3", "--top-k", "2", "--check", "per record, filter inside search"]) == 0


def test_cli_reads_settings_from_a_toml_config(tmp_path):
    from rpcheck.cli import main

    config = tmp_path / "rpcheck.toml"
    config.write_text(f'data = "{write_jsonl(tmp_path).as_posix()}"\npeople = 3\ntop_k = 2\ncheck = "per record, filter inside search"\n', encoding="utf-8")
    assert main(["sweep", "--config", str(config)]) == 0


def test_adding_the_rest_of_the_thread_after_search_leaks(result):
    assert result["per record, whole thread added after search"].leak_rate == 1


def test_topic_can_differ_from_the_merge_unit(tmp_path):
    rows = [
        {"id": "c1", "text": "Bug one crashes the parser.", "readers": ["a"], "container": "parser", "topic": "bug1"},
        {"id": "c2", "text": "Bug two leaks memory in the parser.", "readers": ["b"], "container": "parser", "topic": "bug2"},
    ]
    records = load_data(write_jsonl(tmp_path, rows))
    assert [r.topic for r in records] == ["bug1", "bug2"]
    questions = make_questions(records, people=2, per_person=2, seed=0)
    assert {q.about for q in questions} == {"bug1", "bug2"}
    rows_out = {r.setup: r for r in sweep(records, [Question("a", "parser crash", "bug1", "own")], top_k=1, revoke=0.0)}
    assert rows_out["per record, filter inside search"].on_topic == 1


def test_real_permission_changes_replace_the_simulated_ones(tmp_path):
    from rpcheck.sweep import load_readers_now

    rows = [dict(r) for r in ROWS]
    rows[0]["readers_now"] = ["a"]  # b was removed from e1 after indexing
    path = write_jsonl(tmp_path, rows)
    records, now = load_data(path), load_readers_now(path)
    assert now["e1"] == {"a"} and now["e2"] == {"a", "c"}
    questions = [Question("b", "What is the latest on budget plan?", "budget plan", "own")]
    out = {r.setup: r for r in sweep(records, questions, top_k=2, revoke=0.0, current=now)}
    assert out["per record, access revoked, index not re-synced"].leak_rate == 1
    assert out["per record, access revoked, checked at query time"].leak_rate == 0


def test_over_fetching_before_an_after_search_filter_recovers_context(result):
    plain, wide = result["per record, filter after search"], result["per record, filter after search, 5x over-fetch"]
    assert wide.leak_rate == 0 and wide.items > plain.items
