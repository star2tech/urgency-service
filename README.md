# Urgency Service

Pydantic models that triage vehicle service messages into three fixed categories: **urgent**, **soon**, **routine**.

## Rules
- `ABS_W002` and `BRK_A001` are life-threatening, always **urgent**.
- UI and heater alerts are lower importance (**routine**) unless the message describes a safety symptom.
- Alert code can be missing or "none". The message text is then read, e.g. "pedal feels soft" or "steering pulls when braking" is **urgent**.
- Customer tone is ignored. "No rush" never lowers urgency.
- Replies: urgent = do not drive the car; soon = schedule a slot when the service team is available; routine = a technician can come to you, or schedule a time when one is available.
- Records with missing or wrong fields (no message, non-string code, blank message) are rejected by Pydantic.

## Use
```python
from urgency import ServiceMessage, triage
triage(ServiceMessage(alert_code="none", message="pedal feels soft lately"))
```
Run tests: `pip install -r requirements.txt && pytest`

## Prompt note
**Key prompt:** "Set some urgency rules as a Pydantic model: urgent / soon / routine. ABS_W002 and BRK_A001 are life-threatening, UI and heater are less important, 'none' alert codes need the message read, soft pedal and steering pulls when braking are urgent, and tone doesn't matter."

**One change I made to the output:** unknown alert codes and "none" codes with no danger words default to **soon**, not **routine**, because a "none" code can hide a bigger problem.
