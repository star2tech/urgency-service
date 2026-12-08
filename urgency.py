"""Urgency rules for service messages, as Pydantic models.

Three fixed categories: urgent, soon, routine.
Customer tone is never used. Only the alert code and the words describing the problem.
"""
from __future__ import annotations

import re
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class Urgency(str, Enum):
    URGENT = "urgent"
    SOON = "soon"
    ROUTINE = "routine"


# Life-threatening alert codes: always urgent.
URGENT_CODES = {"ABS_W002", "BRK_A001"}

# Lower-importance alert families (UI and heater). Add real codes/prefixes here.
ROUTINE_PREFIXES = ("UI_", "HTR_", "HEATER_")

# Phrases that mean brake/steering danger, even when the alert code says "none".
URGENT_PHRASES = [
    r"soft(er)?\s+(brake\s+)?pedal",
    r"pedal\s+(feels|is|has been|got)\s+(soft|spongy|mushy|low)",
    r"spongy|mushy",
    r"pedal\s+(goes|sinks|went)\s+(to the\s+)?floor",
    r"steering\s+pulls?\s+(when|while|during|under)\s+brak",
    r"pulls?\s+(to the\s+)?(left|right)\s+(when|while|during|under)\s+brak",
    r"brakes?\s+(failed|fail|not working|isn'?t working|aren'?t working|gone)",
    r"(lost|losing|no)\s+brak",
    r"(can'?t|cannot|won'?t|doesn'?t)\s+(stop|brake)",
    r"abs\s+(light|warning)",
    r"brake\s+(light|warning)",
    r"grinding.*brak|brak.*grinding",
]
_URGENT_RE = re.compile("|".join(URGENT_PHRASES), re.IGNORECASE)

_NO_CODE = {"", "none", "null", "n/a", "na", "-", "no code", "no alert"}

CUSTOMER_MESSAGES = {
    Urgency.URGENT: (
        "Please do not drive the car. This may be a safety problem with your "
        "brakes or steering. Contact us now so we can arrange help."
    ),
    Urgency.SOON: (
        "Please schedule a time slot when our service team is available "
        "so we can look at this soon."
    ),
    Urgency.ROUTINE: (
        "A technician can come to you, or you can schedule a time when a "
        "technician is available."
    ),
}


class ServiceMessage(BaseModel):
    """One incoming record. Missing or wrong fields are rejected."""

    alert_code: Optional[str] = None  # may be missing or "none"
    message: str = Field(min_length=1)

    @field_validator("alert_code", mode="before")
    @classmethod
    def normalize_code(cls, v):
        if v is None:
            return None
        if not isinstance(v, str):
            raise ValueError("alert_code must be a string or None")
        v = v.strip()
        return None if v.lower() in _NO_CODE else v.upper()

    @field_validator("message")
    @classmethod
    def message_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("message cannot be blank")
        return v.strip()


class TriageResult(BaseModel):
    urgency: Urgency
    do_not_drive: bool
    reason: str
    customer_message: str


def triage(record: ServiceMessage) -> TriageResult:
    code = record.alert_code

    if code in URGENT_CODES:
        urgency, reason = Urgency.URGENT, f"{code} is a life-threatening alert code"
    elif _URGENT_RE.search(record.message):
        urgency = Urgency.URGENT
        reason = "message describes a brake or steering safety symptom"
        if code:
            reason += f" (alert code {code} did not flag it)"
    elif code and code.startswith(ROUTINE_PREFIXES):
        urgency, reason = Urgency.ROUTINE, f"{code} is a UI/heater alert with no safety symptoms"
    else:
        # Unknown code, or "none" with no danger words: not assumed harmless.
        urgency, reason = Urgency.SOON, "unrecognized or missing alert code; needs a look"

    return TriageResult(
        urgency=urgency,
        do_not_drive=urgency is Urgency.URGENT,
        reason=reason,
        customer_message=CUSTOMER_MESSAGES[urgency],
    )
