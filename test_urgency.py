import pytest
from pydantic import ValidationError

from urgency import ServiceMessage, Urgency, triage


def run(code, msg):
    return triage(ServiceMessage(alert_code=code, message=msg))


@pytest.mark.parametrize("code", ["ABS_W002", "BRK_A001", "brk_a001"])
def test_life_threatening_codes(code):
    r = run(code, "just letting you know")
    assert r.urgency is Urgency.URGENT and r.do_not_drive


@pytest.mark.parametrize("msg", [
    "pedal feels soft lately",
    "steering pulls when braking",
    "the brake pedal goes to the floor",
])
@pytest.mark.parametrize("code", [None, "none", "NONE", ""])
def test_none_code_but_dangerous_message(code, msg):
    assert run(code, msg).urgency is Urgency.URGENT


def test_calm_tone_does_not_lower_urgency():
    r = run("none", "no rush at all, haha, but the pedal feels soft lately")
    assert r.urgency is Urgency.URGENT and "do not drive" in r.customer_message.lower()


def test_heater_and_ui_are_routine():
    assert run("HTR_001", "seat heater is slow").urgency is Urgency.ROUTINE
    assert run("UI_104", "screen flickers").urgency is Urgency.ROUTINE
    assert "technician can come to you" in run("UI_104", "screen flickers").customer_message


def test_unknown_is_soon_with_schedule_message():
    r = run("none", "weird rattle sometimes")
    assert r.urgency is Urgency.SOON and "schedule" in r.customer_message.lower()
    assert not r.do_not_drive


def test_bad_records_rejected():
    with pytest.raises(ValidationError):
        ServiceMessage(alert_code="BRK_A001")          # missing message
    with pytest.raises(ValidationError):
        ServiceMessage(alert_code=123, message="x")    # wrong type
    with pytest.raises(ValidationError):
        ServiceMessage(alert_code=None, message="   ")  # blank message
