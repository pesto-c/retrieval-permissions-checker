"""Per-reader permissions and the Enron email loader. Real-data tests run when CONTEXTFENCE_ENRON is set."""

import os

import pytest

import contextfence as cf
from contextfence.datasets.enron import email_workload, thread_key


def columns():
    """A tiny stand-in with the real file's columns."""
    return {
        "message_id": ["m1", "m2", "m3", "m4", "m5"],
        "subject": ["Budget plan", "RE: Budget plan", "FW: budget  plan", "Lunch", ""],
        "from": ["a@x.com", "b@x.com", "c@x.com", "a@x.com", "d@x.com"],
        "to": [["b@x.com"], ["a@x.com"], ["d@x.com"], ["c@x.com"], ["a@x.com"]],
        "cc": [[], ["c@x.com"], [], [], []],
        "bcc": [[], [], [], [], []],
        "date": [1, 2, 3, 4, 5],
        "body": ["Numbers for Q3.", "Looks fine.", "See below, the old numbers.", "Noon?", "No subject here."],
        "file_name": ["a/sent/1.", "b/sent/1.", "c/sent/1.", "a/sent/2.", "d/sent/1."],
    }


def test_principal_may_see_a_record_it_reads():
    record = cf.Record("m1", "text", "email", "t", 0, readers=frozenset({"a@x.com"}))
    assert cf.Principal("a@x.com", frozenset()).may_see(record)
    assert not cf.Principal("z@x.com", frozenset({"email"})).may_see(record)


def test_thread_key_ignores_reply_and_forward_prefixes_and_spacing():
    assert thread_key("RE: FW: Budget  plan") == thread_key("budget plan") == "budget plan"


def test_each_email_is_readable_by_sender_and_all_recipients():
    load = email_workload(columns(), people=4, queries_per_person=2, seed=1)
    by_id = {r.id: r for r in load.records}
    assert by_id["m2"].readers == {"b@x.com", "a@x.com", "c@x.com"}
    assert by_id["m1"].container == by_id["m3"].container != by_id["m4"].container
    assert by_id["m5"].container == "m5"  # no subject: its own thread


def test_queries_include_topics_the_person_is_on_and_topics_they_are_not():
    load = email_workload(columns(), people=4, queries_per_person=2, seed=1)
    by_id = {r.id: r for r in load.records}
    labels = {q.label for q in load.queries}
    assert labels == {"own", "other"}
    for q in load.queries:
        on = [r for r in by_id.values() if q.principal.name in r.readers and r.container in q.text.lower()]
        assert bool(on) == (q.label == "own"), q


def test_loader_is_repeatable():
    assert email_workload(columns(), 4, 2, seed=1) == email_workload(columns(), 4, 2, seed=1)


def test_capture_reads_a_list_of_sources_from_metadata():
    from llama_index.core.schema import TextNode

    from contextfence.capture import LlamaIndexCapture

    capture = LlamaIndexCapture(source_key="emails")
    assert capture._sources(TextNode(text="x", metadata={"emails": ["m1", "m3"]})) == ["m1", "m3"]


ENRON = os.environ.get("CONTEXTFENCE_ENRON")


@pytest.mark.skipif(not ENRON, reason="CONTEXTFENCE_ENRON not set")
def test_real_file_loads_with_mixed_audience_threads():
    from contextfence.datasets.enron import read_parquet

    load = email_workload(read_parquet(ENRON), people=10, queries_per_person=2, seed=0, max_threads=300)
    threads = {}
    for r in load.records:
        threads.setdefault(r.container, set()).add(r.readers)
    assert len(load.records) > 300 and any(len(v) > 1 for v in threads.values())


def test_copies_of_one_email_in_several_folders_are_loaded_once():
    cols = columns()
    for field in cols:
        cols[field] = [*cols[field], cols[field][0]]
    cols["message_id"][-1], cols["file_name"][-1] = "m1-copy", "a/all_documents/7."
    ids = [r.id for r in email_workload(cols, people=4, queries_per_person=2, seed=1).records]
    assert "m1" in ids and "m1-copy" not in ids


# the one person chosen is on every thread with a subject, so no "other" topic exists to ask about
@pytest.mark.parametrize(("asked", "own", "other"), [(0, 0, 0), (1, 1, 0), (3, 2, 0)])
def test_question_count_splits_between_own_and_other_topics(asked, own, other):
    queries = email_workload(columns(), people=1, queries_per_person=asked, seed=1).queries
    assert ([q.label for q in queries].count("own"), [q.label for q in queries].count("other")) == (own, other)
