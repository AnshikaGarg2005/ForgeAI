import sys

import pytest

from forgeai import cli
from forgeai.provider import BudgetExceeded


def test_cli_reports_rate_limit_pause_without_traceback(tmp_path, monkeypatch, capsys):
    brief = tmp_path / "brief.txt"
    brief.write_text("Test brief")
    docs = tmp_path / "documents"
    docs.mkdir()

    def pause(*args, **kwargs):
        raise BudgetExceeded("provider quota reset required")

    monkeypatch.setattr(cli, "build", pause)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "forgeai",
            "build",
            "--brief-file",
            str(brief),
            "--docs",
            str(docs),
            "--out",
            str(tmp_path / "run"),
        ],
    )
    with pytest.raises(SystemExit) as error:
        cli.main()
    output = capsys.readouterr().err
    assert error.value.code == 2
    assert "Build paused" in output
    assert "--resume" in output
    assert "Traceback" not in output
