"""Converters for the legal, security and consumer datasets (tiny stand-ins with the real columns)."""

from rpcheck.datasets.fields import attorney_names, consumer_rows, legal_rows, security_rows


def test_attorney_names_keeps_people_and_drops_offices_places_and_titles():
    text = (
        "James E. Wallace, Grove, OK, Attorney for Defendant at trial., Kathy Lungren Baker, Assistant District Attorney, "
        "Delaware County, Jay, OK, Attorney for the State., Matthew N. Evans, Esq., Holme Roberts & Owen LLP, for Plaintiffs.; "
        "Mr. A. J. Dittenhoefer for Eauscher."
    )
    assert attorney_names(text) == {"james e. wallace", "kathy lungren baker", "matthew n. evans"}


CASES = [
    {"id": 1, "case_name_short": "Smith", "attorneys": "Ann Lee, for appellant., Bo Chan, for appellee.", "court_short_name": "Iowa", "opinions": [{"opinion_text": "Smith opinion text."}]},
    {"id": 2, "case_name_short": "Jones", "attorneys": "Ann Lee, for appellant.", "court_short_name": "Iowa", "opinions": [{"opinion_text": "Jones opinion."}, {"opinion_text": "Dissent."}]},
    {"id": 3, "case_name_short": "Doe", "attorneys": "Cy Park, for appellee.", "court_short_name": "Iowa", "opinions": [{"opinion_text": "Doe opinion."}]},
    {"id": 4, "case_name_short": "Roe", "attorneys": None, "court_short_name": "Ohio", "opinions": [{"opinion_text": "No attorneys."}]},
]


def test_legal_rows_make_each_case_a_matter_readable_by_its_attorneys():
    data, questions = legal_rows(CASES, people=2, per_person=2, seed=0)
    by_id = {r["id"]: r for r in data}
    assert by_id["2-1"]["readers"] == ["ann lee"] and by_id["2-1"]["topic"] == "2" and by_id["2-1"]["container"] == "Iowa"
    assert not any(r["topic"] == "4" for r in data)  # no attorneys on record: no matter team to test
    for q in questions:
        team = {name for r in data if r["topic"] == q["about"] for name in r["readers"]}
        assert (q["user"] in team) == (q["label"] == "own")
        assert q["question"].startswith("What did the court decide in ")


BUGS = [
    {
        "id": 10, "component": "DOM", "summary": "Use after free in DOM", "created": "2024-01-01T00:00:00Z", "creator": "rep", "assignee": "dev2",
        "events": [
            {"when": "2024-02-01T00:00:00Z", "field": "cc", "removed": [], "added": ["cc1", "cc2"]},
            {"when": "2024-03-01T00:00:00Z", "field": "assigned_to", "removed": ["dev1"], "added": ["dev2"]},
            {"when": "2024-07-15T00:00:00Z", "field": "cc", "removed": ["cc2"], "added": []},
        ],
        "comments": [
            {"author": "rep", "time": "2024-01-01T00:00:00Z", "text": "Crash report"},
            {"author": "dev1", "time": "2024-02-02T00:00:00Z", "text": "Looking"},
            {"author": "dev3", "time": "2024-08-01T00:00:00Z", "text": "After the index"},
        ],
    },
    {"id": 11, "component": "DOM", "summary": "Overflow in parser", "created": "2025-01-01T00:00:00Z", "creator": "x", "assignee": "y", "events": [], "comments": [{"author": "x", "time": "2025-01-01T00:00:00Z", "text": "later"}]},
]


def test_security_rows_replay_access_history_to_the_index_time_and_after():
    data, _ = security_rows(BUGS, index_at="2024-07-01T00:00:00Z", recheck_at="2024-08-01T00:00:00Z", people=3, per_person=2, seed=0)
    assert [r["id"] for r in data] == ["10-0", "10-1"]  # bug 11 and the later comment did not exist yet
    readers = set(data[0]["readers"])
    assert readers == {"group:security", "rep", "dev1", "dev2", "cc1", "cc2"}
    assert "cc2" not in data[0]["readers_now"] and "cc1" in data[0]["readers_now"]
    assert data[0]["container"] == "DOM" and data[0]["topic"] == "10"


TWEETS = [
    {"tweet_id": "1", "author_id": "111", "inbound": "True", "created_at": "Tue Oct 31 21:45:10 +0000 2017", "text": "@brandA my order is late", "in_response_to_tweet_id": ""},
    {"tweet_id": "2", "author_id": "brandA", "inbound": "False", "created_at": "Tue Oct 31 21:50:10 +0000 2017", "text": "@111 sorry, DM us", "in_response_to_tweet_id": "1"},
    {"tweet_id": "3", "author_id": "111", "inbound": "True", "created_at": "Tue Oct 31 21:55:10 +0000 2017", "text": "@brandA done", "in_response_to_tweet_id": "2"},
    {"tweet_id": "4", "author_id": "222", "inbound": "True", "created_at": "Tue Oct 31 22:45:10 +0000 2017", "text": "@brandA refund please", "in_response_to_tweet_id": ""},
    {"tweet_id": "5", "author_id": "brandA", "inbound": "False", "created_at": "Tue Oct 31 22:50:10 +0000 2017", "text": "@222 we can help", "in_response_to_tweet_id": "4"},
    {"tweet_id": "6", "author_id": "333", "inbound": "True", "created_at": "Tue Oct 31 23:45:10 +0000 2017", "text": "@brandB wifi down", "in_response_to_tweet_id": ""},
    {"tweet_id": "7", "author_id": "brandB", "inbound": "False", "created_at": "Tue Oct 31 23:50:10 +0000 2017", "text": "@333 checking", "in_response_to_tweet_id": "6"},
]


def test_consumer_rows_give_each_conversation_to_its_customer_and_the_brand_team():
    data, questions = consumer_rows(TWEETS, brands=2, per_brand=5, min_tweets=2, customers=3, seed=0)
    by_id = {r["id"]: r for r in data}
    assert set(by_id["3"]["readers"]) == {"111", "agent:brandA"}
    assert by_id["3"]["topic"] == by_id["1"]["topic"] and by_id["3"]["container"] == "brandA"
    own = [q for q in questions if q["label"] == "own" and q["user"] == "111"]
    assert own and own[0]["question"] == "my order is late"
    for q in questions:
        allowed = {n for r in data if r["topic"] == q["about"] for n in r["readers"]}
        assert (q["user"] in allowed) == (q["label"] == "own")


def test_people_who_lost_access_ask_about_the_bug_they_lost():
    _, questions = security_rows(BUGS, index_at="2024-07-01T00:00:00Z", recheck_at="2024-08-01T00:00:00Z", people=3, per_person=2, seed=0)
    assert {"user": "cc2", "question": "What is the status of: Use after free in DOM?", "about": "10", "label": "revoked"} in questions


def test_case_name_can_be_put_in_the_indexed_text():
    data, _ = legal_rows(CASES, people=2, per_person=2, seed=0, title_in_text=True)
    assert next(r for r in data if r["id"] == "2-1")["text"].startswith("Case: Jones\n\n")
