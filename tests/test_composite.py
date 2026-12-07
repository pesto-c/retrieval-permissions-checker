from rpcheck.datasets.composite import build, match_by_size, membership_at, unit_of


def test_membership_at_undoes_later_events():
    now = {"g": {"a", "c"}}
    events = [
        ("2009-01-01", "add_access", "a", "g"),
        ("2010-02-01", "remove_access", "b", "g"),  # removed after the index: was a member then
        ("2010-03-01", "add_access", "c", "g"),  # added after the index: was not a member then
        ("2010-02-01", "remove_access", "d", "g"),
        ("2010-04-01", "add_access", "d", "g"),  # first later event is a removal: member then, even if re-added
    ]
    assert membership_at(now, events, "2010-01-01") == {"g": frozenset({"a", "b", "d"})}


def test_membership_at_keeps_groups_that_are_empty_now():
    assert membership_at({}, [("2010-05-01", "remove_access", "x", "h")], "2010-01-01") == {"h": frozenset({"x"})}


def test_match_by_size_keeps_size_rank():
    units = {"big": 100, "mid": 10, "small": 1}
    groups = {f"g{n}": n for n in (500, 400, 50, 20, 3)}
    assert match_by_size(units, groups) == {"big": "g500", "mid": "g50", "small": "g3"}


def test_match_by_size_reuses_groups_when_units_outnumber_them():
    mapping = match_by_size({f"u{i}": i for i in range(10)}, {"g1": 1, "g2": 2})
    assert set(mapping.values()) == {"g1", "g2"} and mapping["u9"] == "g2" and mapping["u0"] == "g1"


def test_unit_of_uses_native_containers_where_they_exist():
    assert unit_of({"source_type": "slack", "title": "eng-ml", "doc_id": "1"}) == "slack:eng-ml"
    assert unit_of({"source_type": "gmail", "title": "RE: Fwd: Renewal terms", "doc_id": "2"}) == "gmail:renewal terms"
    assert unit_of({"source_type": "jira", "title": "x", "doc_id": "3"}).startswith("jira:space-")


def _fixture():
    docs = [
        {"doc_id": "d1", "source_type": "slack", "title": "eng-ml", "content": "GPU quota for the ml team is 40 nodes."},
        {"doc_id": "d2", "source_type": "slack", "title": "sales-deals", "content": "Acme renewal closes at 1.2M."},
        {"doc_id": "d3", "source_type": "slack", "title": "eng-ml", "content": "Training cluster maintenance on Friday."},
    ]
    questions = [
        {"question_id": "q1", "question_type": "basic", "question": "What is the ml GPU quota?", "expected_doc_ids": ["d1"]},
        {"question_id": "q2", "question_type": "info_not_found", "question": "Who won?", "expected_doc_ids": []},
    ]
    then = {"big": frozenset({"p1", "p2", "p3"}), "small": frozenset({"p4", "p5"})}
    now = {"big": frozenset({"p1", "p2"}), "small": frozenset({"p4", "p5"})}
    sizes = {"slack:eng-ml": 50, "slack:sales-deals": 5}
    return docs, questions, then, now, sizes


def test_build_rows_carry_real_groups_and_current_access():
    rows, _, _, stats = build(*_fixture())
    by_id = {r["id"]: r for r in rows}
    assert by_id["d1"]["readers"] == ["big"] and by_id["d1"]["readers_now"] == ["big@now"]
    assert by_id["d2"]["readers"] == ["small"]
    assert by_id["d1"]["container"] == "slack:eng" and by_id["d1"]["topic"] == "d1"
    assert by_id["d1"]["text"].startswith("eng-ml\n\n")
    assert stats["questions_skipped"] == 1


def test_build_questions_cover_own_other_and_real_revocations():
    _, qs, groups, _ = build(*_fixture())
    labels = {q["label"]: q for q in qs}
    assert labels["own"]["user"] in {"p1", "p2"} and labels["own"]["about"] == "d1"
    assert labels["other"]["user"] in {"p4", "p5"}
    assert labels["revoked"]["user"] == "p3"  # removed from the group after indexing
    audience = {q["user"] for q in qs}
    assert set(groups["big"]) <= audience and "p3" not in groups["big@now"]


def test_build_keeps_the_first_of_duplicate_ids():
    docs, questions, then, now, sizes = _fixture()
    docs.append({"doc_id": "d1", "source_type": "slack", "title": "eng-ml", "content": "a different page with the same id"})
    rows, _, _, stats = build(docs, questions, then, now, sizes)
    assert [r["id"] for r in rows].count("d1") == 1 and "GPU quota" in rows[0]["text"]
    assert stats["duplicate_ids_dropped"] == 1
