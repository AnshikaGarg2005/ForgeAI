import pytest

from forgeai.corpus import Index, ingest
from forgeai.schema import Decision, ToolCall
from forgeai.tools import calculate, execute


@pytest.mark.parametrize("expr", ["2**99", "abs(1)", "1/0", "'x'", "1e300", "[2]"])
def test_calculator_rejects(expr):
    with pytest.raises((ValueError, ZeroDivisionError)):
        calculate(expr)


def test_arithmetic():
    assert calculate("(10+2)*3/2") == 18


def test_authorization():
    with pytest.raises(PermissionError):
        execute(ToolCall(name="weather", arguments={}), {}, [])


def test_evidence(tmp_path):
    (tmp_path / "stock.csv").write_text("id,units\nRX-15,42\n")
    (tmp_path / "copy.csv").write_bytes((tmp_path / "stock.csv").read_bytes())
    chunks, manifest = ingest(tmp_path)
    assert len(chunks) == 1 and manifest[1]["status"] == "duplicate"
    assert chunks[0].location == "record 2"
    assert Index(chunks).search("RX-15", 2)[0]["id"] == chunks[0].id
    result = execute(
        ToolCall(
            name="csv_lookup",
            arguments=dict(source=chunks[0].source, column="id", value="RX-15"),
        ),
        ["csv_lookup"],
        chunks,
    )
    assert result.value[0]["units"] == "42" and result.citations == [chunks[0].id]


def test_unrelated_domain(tmp_path):
    (tmp_path / "lab.md").write_text(
        "Spectrometer reservations expire after two hours.\n\nMicroscope bookings close Friday."
    )
    chunks, _ = ingest(tmp_path)
    assert "two hours" in Index(chunks).search("spectrometer", 1)[0]["text"]


def test_empty(tmp_path):
    with pytest.raises(ValueError):
        Index(ingest(tmp_path)[0])


def test_missing(tmp_path):
    with pytest.raises(ValueError):
        ingest(tmp_path / "missing")


def test_decision():
    with pytest.raises(ValueError):
        Decision()


def test_pdf_fixtures():
    from pathlib import Path

    for d in Path("demos").glob("*/documents"):
        chunks, manifest = ingest(d)
        assert chunks and all(m["status"] == "indexed" for m in manifest)


def test_explicit_tools_require_matching_capabilities(tmp_path):
    from forgeai.selection import select

    (tmp_path / "data.csv").write_text("id,fee\nX,4\n")
    chunks, _ = ingest(tmp_path)
    assert set(select("Look up item fees and calculate totals", chunks, {}, {})) == {
        "csv_lookup",
        "calculator",
    }
    assert select("Explain employee leave", chunks, {"weather": "irrelevant"}, {}) == {}


def test_unsupported_grounding_cannot_pass_with_no_matching_span():
    from forgeai.grounding import assess

    class Unreliable:
        def ask(self, stage, data, schema):
            return schema(relevance="direct", passage_number=99, reason="yes")

    assert (
        assess(
            Unreliable(),
            "Claims deadline",
            [{"id": "a", "text": "Claims close Friday."}],
        ).status
        == "uncertain"
    )


def test_grounding_rejects_unrelated_passage_even_with_valid_id():
    from forgeai.grounding import assess

    class Overconfident:
        def ask(self, stage, data, schema):
            return schema(relevance="direct", passage_number=1, reason="direct")

    assert (
        assess(
            Overconfident(),
            "Are dental implants covered?",
            [{"id": "a", "text": "Claims close Friday."}],
        ).status
        == "unsupported"
    )


def test_unreadable_and_unsupported_sources_are_reported(tmp_path):
    (tmp_path / "empty.txt").write_text("")
    (tmp_path / "bad.pdf").write_bytes(b"not pdf")
    (tmp_path / "bad.csv").write_text("id,value\nA,B,C\n")
    (tmp_path / "photo.jpg").write_bytes(b"image")
    chunks, manifest = ingest(tmp_path)
    assert not chunks
    assert len(manifest) == 4 and all(
        m["status"] == "error" and m["reason"] for m in manifest
    )


def test_lookup_never_opens_file_supplied_by_model(tmp_path):
    (tmp_path / "stock.csv").write_text("id,value\nX,4\n")
    chunks, _ = ingest(tmp_path)
    r = execute(
        ToolCall(
            name="csv_lookup",
            arguments={"source": "../../unrelated.csv", "column": "id", "value": "X"},
        ),
        {"csv_lookup"},
        chunks,
    )
    assert r.value == [] and r.citations == []


def test_weather_cannot_accept_host_or_redirect():
    from forgeai.tools import NoRedirect

    with pytest.raises(ValueError):
        execute(
            ToolCall(
                name="weather",
                arguments={"latitude": 5, "longitude": 6, "url": "http://localhost"},
            ),
            {"weather"},
            [],
        )
    with pytest.raises(ValueError):
        NoRedirect().redirect_request(None, None, 302, "", {}, "http://localhost")
