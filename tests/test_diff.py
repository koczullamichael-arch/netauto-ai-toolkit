from pathlib import Path

from netauto.diff import diff_configs


def test_diff_detects_changed_line(tmp_path: Path):
    old = tmp_path / "old.cfg"
    new = tmp_path / "new.cfg"
    old.write_text("ntp server 10.0.0.1\ninterface Gi0/1\n")
    new.write_text("ntp server 10.0.0.9\ninterface Gi0/1\n")

    result = diff_configs(old, new)

    assert "-ntp server 10.0.0.1" in result
    assert "+ntp server 10.0.0.9" in result


def test_diff_empty_when_identical(tmp_path: Path):
    old = tmp_path / "old.cfg"
    new = tmp_path / "new.cfg"
    old.write_text("same content\n")
    new.write_text("same content\n")

    assert diff_configs(old, new) == ""
