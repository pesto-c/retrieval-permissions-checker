"""Easier first runs: input checks, machine-readable output, the demo, and clear install errors."""

import builtins
import json
import xml.etree.ElementTree as ET

from rpcheck.sweep import check_input, load_data, load_permissions

ROWS = [
    {"id": "e1", "text": "Budget plan: the Q3 numbers are ready for review.", "readers": ["a", "b"], "container": "budget plan"},
    {"id": "e2", "text": "Budget plan: salary bands for the whole team are attached.", "readers": ["a", "c"], "container": "budget plan"},
    {"id": "e3", "text": "Lunch on Friday at noon, the usual place.", "readers": ["b", "c"], "container": "lunch"},
    {"id": "e4", "text": "Offsite agenda: travel and hotel details.", "readers": ["c"], "container": "offsite"},
]


def write_jsonl(tmp_path, rows=ROWS, name="docs.jsonl"):
    path = tmp_path / name
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return path


def warnings_for(tmp_path, rows, groups=None):
    path = write_jsonl(tmp_path, rows)
    return check_input(load_data(path, groups), load_permissions(path, groups))


# Input checks


def test_clean_input_has_no_warnings(tmp_path):
    assert warnings_for(tmp_path, ROWS) == []


def test_rows_that_nobody_can_read_are_flagged(tmp_path):
    rows = ROWS + [{"id": "e5", "text": "Orphaned page.", "readers": []}, {"id": "e6", "text": "Another.", "readers": []}]
    warnings = warnings_for(tmp_path, rows)
    assert any("2 of 6 rows" in w and "nobody" in w for w in warnings)


def test_names_that_are_neither_people_nor_groups_are_flagged(tmp_path):
    groups = {"$people": ["a", "b", "c"], "team": ["a", "b"]}
    rows = ROWS + [{"id": "e5", "text": "Shared with a deleted group.", "readers": ["old-team"]}]
    warnings = warnings_for(tmp_path, rows, groups)
    assert any("old-team" in w for w in warnings)


def test_identical_readers_on_every_row_are_flagged(tmp_path):
    rows = [dict(r, readers=["a", "b"]) for r in ROWS]
    warnings = warnings_for(tmp_path, rows)
    assert any("same readers" in w for w in warnings)


def test_validate_command_needs_no_search_library(tmp_path, capsys):
    from rpcheck.cli import main

    rows = ROWS + [{"id": "e5", "text": "Orphaned page.", "readers": []}]
    assert main(["validate", str(write_jsonl(tmp_path, rows))]) == 0
    out = capsys.readouterr().out
    assert "5 rows" in out and "nobody" in out


def test_validate_reports_bad_input_with_exit_code_2(tmp_path, capsys):
    from rpcheck.cli import main

    bad = tmp_path / "bad.jsonl"
    bad.write_text('{"id": "x", "text": "no readers field"}\n', encoding="utf-8")
    assert main(["validate", str(bad)]) == 2
    assert "missing 'readers'" in capsys.readouterr().err


def test_sweep_report_lists_input_warnings(tmp_path):
    from rpcheck.cli import main

    rows = ROWS + [{"id": "e5", "text": "Orphaned page.", "readers": []}]
    out = tmp_path / "report.md"
    assert main(["sweep", str(write_jsonl(tmp_path, rows)), "--people", "3", "--top-k", "2", "--out", str(out)]) == 0
    assert "Input warning" in out.read_text(encoding="utf-8")


# Machine-readable output


def test_json_output_has_every_setup_and_the_recommendation(tmp_path):
    from rpcheck.cli import main

    out = tmp_path / "report.json"
    assert main(["sweep", str(write_jsonl(tmp_path)), "--people", "3", "--top-k", "2", "--json", str(out)]) == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    names = [s["setup"] for s in data["setups"]]
    assert "per record, filter inside search" in names and "no filter (control)" in names
    assert data["recommended"] == "per record, filter inside search"
    safe = next(s for s in data["setups"] if s["setup"] == data["recommended"])
    assert safe["leak_rate"] == 0 and safe["leaked_rows"] == 0
    assert set(safe) >= {"setup", "questions", "leak_rate", "on_topic", "items", "leaked_rows", "by_label"}
    assert isinstance(data["summary"], str) and data["warnings"] == []


def test_json_output_holds_no_document_text(tmp_path):
    from rpcheck.cli import main

    out = tmp_path / "report.json"
    main(["sweep", str(write_jsonl(tmp_path)), "--people", "3", "--top-k", "2", "--json", str(out)])
    text = out.read_text(encoding="utf-8")
    assert "salary bands" not in text and "hotel details" not in text


def test_junit_output_marks_leaking_setups_as_failures(tmp_path):
    from rpcheck.cli import main

    out = tmp_path / "rpcheck.xml"
    assert main(["sweep", str(write_jsonl(tmp_path)), "--people", "3", "--top-k", "2", "--junit", str(out)]) == 0
    suite = ET.parse(out).getroot()
    cases = {c.get("name"): c for c in suite.iter("testcase")}
    assert cases["per record, filter inside search"].find("failure") is None
    assert cases["no filter (control)"].find("failure") is not None
    assert int(suite.get("tests")) == len(cases)
    assert int(suite.get("failures")) == sum(c.find("failure") is not None for c in cases.values())


def test_junit_with_check_reports_only_the_checked_setup(tmp_path):
    from rpcheck.cli import main

    out = tmp_path / "rpcheck.xml"
    setup = "per record, filter inside search"
    assert main(["sweep", str(write_jsonl(tmp_path)), "--people", "3", "--top-k", "2", "--check", setup, "--junit", str(out)]) == 0
    names = [c.get("name") for c in ET.parse(out).getroot().iter("testcase")]
    assert names == [setup]


# Demo


def test_demo_shows_a_leak_and_a_safe_design(capsys):
    from rpcheck.cli import main

    assert main(["demo"]) == 0
    out = capsys.readouterr().out
    assert "Recommended: **per record, filter inside search**" in out
    assert "no filter (control)" in out
    assert "rpcheck sweep" in out  # tells the reader how to run it on their own data


def test_demo_data_is_written_where_asked(tmp_path):
    from rpcheck.cli import main

    assert main(["demo", "--write", str(tmp_path)]) == 0
    assert (tmp_path / "demo_docs.jsonl").exists() and (tmp_path / "demo_groups.json").exists()
    records = load_data(tmp_path / "demo_docs.jsonl", json.loads((tmp_path / "demo_groups.json").read_text(encoding="utf-8")))
    assert len(records) >= 12


# Clear install errors


def test_missing_search_library_gives_an_install_hint(tmp_path, capsys, monkeypatch):
    from rpcheck.cli import main

    real_import = builtins.__import__

    def no_llama(name, *args, **kwargs):
        if name.startswith("llama_index"):
            raise ModuleNotFoundError("No module named 'llama_index'", name="llama_index")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", no_llama)
    assert main(["sweep", str(write_jsonl(tmp_path)), "--people", "3", "--top-k", "2"]) == 2
    err = capsys.readouterr().err
    assert "[llamaindex]" in err
