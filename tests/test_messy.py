"""The messy-permission overlay keeps text and original readers and only adds documented patterns."""

from rpcheck.acl import Directory
from rpcheck.datasets.messy import messy_permissions

ROWS = [
    {"id": f"{t}-{i}", "text": f"text {t} {i}", "readers": readers, "container": c, "topic": t}
    for t, c, readers in [
        ("t1", "c1", ["ann"]), ("t2", "c1", ["bo"]), ("t3", "c1", ["cy", "dee"]), ("t4", "c2", ["eve"]), ("t5", "c2", ["fay", "gil"]),
    ]
    for i in range(2)
]


def test_overlay_keeps_text_and_original_readers_and_is_repeatable():
    out, groups = messy_permissions(ROWS, team_share=1.0, walls=1.0, group_only=0, seed=1)
    assert (out, groups) == messy_permissions(ROWS, team_share=1.0, walls=1.0, group_only=0, seed=1)
    for before, after in zip(ROWS, out, strict=True):
        assert after["text"] == before["text"] and set(before["readers"]) <= set(after["readers"])


def test_walls_only_deny_team_members_who_are_not_on_the_matter():
    out, groups = messy_permissions(ROWS, team_share=1.0, walls=1.0, group_only=0, seed=1)
    directory = Directory(groups)
    walled = [r for r in out if r.get("deny")]
    assert walled
    for r in walled:
        original = next(x for x in ROWS if x["id"] == r["id"])
        assert not set(r["deny"]) & set(original["readers"])
        assert set(r["deny"]) <= directory.grants(r["readers"])
        assert set(original["readers"]) <= directory.resolve(r["readers"], r["deny"])


def test_team_groups_nest_pods():
    _, groups = messy_permissions(ROWS, seed=0)
    assert all(m.startswith("pod:") for m in groups["team:c1"])
    assert {p for pod in groups["team:c1"] for p in groups[pod]} == {"ann", "bo", "cy", "dee"}


def test_group_only_topics_lose_their_direct_readers():
    out, groups = messy_permissions(ROWS, team_share=1.0, walls=0.0, group_only=1.0, seed=0)
    assert all(r["readers"] == [f"team:{r['container']}"] for r in out)
    directory = Directory(groups)
    for before, after in zip(ROWS, out, strict=True):
        assert set(before["readers"]) <= directory.resolve(after["readers"])  # still readable, but only through nesting
        assert not set(before["readers"]) & directory.resolve(after["readers"], nested=False)


def test_flat_teams_have_no_nesting():
    _, groups = messy_permissions(ROWS, nest=False, seed=0)
    assert Directory(groups).nested is False
    assert set(groups["team:c1"]) == {"ann", "bo", "cy", "dee"}


def test_each_pattern_can_be_switched_off():
    out, groups = messy_permissions(ROWS, team_share=0, walls=0, firm_wide=0, guests=0, stale=0, group_only=0, seed=0)
    assert [r["readers"] for r in out] == [r["readers"] for r in ROWS] and not any("deny" in r for r in out)
    assert groups["$guests"] == []


def test_later_access_gets_the_same_grants_so_only_real_removals_remain():
    rows = [dict(r, readers_now=r["readers"][:1]) for r in ROWS]  # the second reader of t3 and t5 is really removed
    out, _ = messy_permissions(rows, team_share=1.0, walls=0, group_only=0, firm_wide=0, stale=0, seed=0)
    for before, after in zip(rows, out, strict=True):
        assert set(after["readers_now"]) - set(before["readers_now"]) == set(after["readers"]) - set(before["readers"])
