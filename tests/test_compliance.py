from pathlib import Path

from netauto.compliance import run_compliance

FIXTURES = Path(__file__).parent / "fixtures"


def test_cisco_good_config_passes_all_rules():
    config = (FIXTURES / "cisco_good.cfg").read_text()
    findings = run_compliance("cisco_ios", config)
    failed = [f for f in findings if not f.passed]
    assert failed == [], f"Unexpected failures: {failed}"


def test_cisco_bad_config_fails_all_rules():
    config = (FIXTURES / "cisco_bad.cfg").read_text()
    findings = run_compliance("cisco_ios", config)
    passed = [f for f in findings if f.passed]
    assert passed == [], f"Unexpected passes: {passed}"


def test_mikrotik_good_config_passes_all_rules():
    config = (FIXTURES / "mikrotik_good.cfg").read_text()
    findings = run_compliance("mikrotik_routeros", config)
    failed = [f for f in findings if not f.passed]
    assert failed == [], f"Unexpected failures: {failed}"


def test_mikrotik_bad_config_fails_all_rules():
    config = (FIXTURES / "mikrotik_bad.cfg").read_text()
    findings = run_compliance("mikrotik_routeros", config)
    passed = [f for f in findings if f.passed]
    assert passed == [], f"Unexpected passes: {passed}"


def test_unknown_device_type_raises():
    import pytest

    with pytest.raises(ValueError):
        run_compliance("juniper_junos", "some config")
