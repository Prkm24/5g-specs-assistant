from specs_assistant.parse import chunk_blocks, split_heading, split_text


def chunks(*blocks):
    return list(chunk_blocks(blocks, "38.331", "18.0.0"))


def test_each_chunk_keeps_its_own_clause_and_parents():
    result = chunks(
        ("heading 1", "5\tProcedures"),
        ("heading 2", "5.3\tConnection control"),
        ("", "Body of 5.3."),
        ("heading 2", "5.4\tMobility"),
        ("", "Body of 5.4."),
    )
    assert [(c.clause, c.title, c.path, c.text) for c in result] == [
        ("5.3", "Connection control", "Procedures", "Body of 5.3."),
        ("5.4", "Mobility", "Procedures", "Body of 5.4."),
    ]


def test_heading_formats():
    assert split_heading("5.3.5.8.3\tT304 expiry", "") == ("5.3.5.8.3", "T304 expiry")
    assert split_heading("4.2.11.4a\tUpdate", "") == ("4.2.11.4a", "Update")
    assert split_heading("1 Scope", "") == ("1", "Scope")
    assert split_heading("A.1\tGeneral", "") == ("A.1", "General")
    assert split_heading("Annex B (normative):\tTimers", "") == ("Annex B", "Timers")
    assert split_heading("–\tRRCSetup", "6.2.2") == ("6.2.2", "RRCSetup")
    assert split_heading("5G features", "7") == ("7", "5G features")


def test_noise_is_dropped():
    result = chunks(
        ("", "Cover page"),
        ("heading 1", "Foreword"),
        ("", "About 3GPP."),
        ("heading 1", "4\tVoid"),
        ("", "Nothing."),
        ("heading 1", "5\tMessages"),
        ("PL", "RRCSetup ::= SEQUENCE {"),
        ("B2", "2> do this;"),
    )
    assert [c.text for c in result] == ["    2> do this;"]


def test_split_text_loses_nothing_and_respects_limit():
    lines = [f"word{i} " * 30 for i in range(20)] + ["x" * 5000]
    pieces = split_text(lines, limit=400)
    assert max(map(len, pieces)) <= 400
    assert "".join("".join(pieces).split()) == "".join("".join(lines).split())
