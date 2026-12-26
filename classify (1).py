"""Tags every row of batch.csv as urgent / soon / routine and saves tagged.csv.

Run: pip install pandas && python classify.py
Rules: alert code first; message only counts for how the car behaves; tone and noise never change the tag.
"""
import re
import pandas as pd

SRC = "batch.csv"      # run from the repo folder
OUT = "tagged.csv"

LIFE_THREATENING = {"ABS_W002", "BRK_A001"}          # given by you: always urgent
SAFETY_SYSTEM = {"BRK_W003", "ESP_W003", "EPAS_W202", "EPAS_A191"}  # brakes / stability / steering assist

# --- symptom rules: they only look at HOW THE CAR BEHAVES, never at tone, "no rush", or noise ---
BRAKE_FEEL = re.compile(
    r"(pedal|brake)[^.]{0,60}(soft|spong|sink|sank|\blong\b|lower than|to the floor|almost to the floor|grabby|grabs|grabbed|unevenly)"
    r"|(soft|spong|sinks|sinking)[^.]{0,30}pedal"
    r"|goes? (a bit )?long|went long|takes? (a bit )?longer to (stop|slow)|stopping takes|taking longer to slow|longer than i expected"
    r"|press (further|harder) (than|to)|lock more easily|pedal went|softer and a bit longer|longer before the car slows", re.I)
PULL_BRAKING = re.compile(
    r"(pull(?:s|ing|ed)?(?! over)|drift|drifts|tug|tugs|tugging|veer)[^.]{0,60}(brak|stop|slow|halt|at the lights|junction)"
    r"|(brak|stop|slow)[^.]{0,40}(pull|drift|tug)", re.I)
LOSS_OF_GRIP = re.compile(r"slid wide|\bslid\b|cut power|loose through the steering", re.I)
STEERING_SPEED = re.compile(r"(steering|wheel)[^.]{0,30}jerk|jerks? (left|right)|(wheel|steering)[^.]{0,70}(felt|went) light|steering[^.]{0,40}feels loose|wobbles at highway", re.I)
# if the owner says brakes/steering are normal, a brake word is not a complaint
BRAKES_FINE = re.compile(r"brakes? feel (completely |just the same|normal)|brakes and steers exactly|pedal and steering feel completely normal|steering is fine", re.I)
BRAKE_MENTION = re.compile(r"brake|pedal", re.I)

HAZARD_SMELL = re.compile(r"burnt smell|coolant", re.I)
TYRE_WARN = re.compile(r"tyre pressure (warning|light|message)", re.I)
STEERING_ODD = re.compile(r"steer\w*[^.]{0,60}(heavy|stiff|catches|pulls|off-centre|odd|shimmy)|(shimmy)|off-centre|off centre", re.I)
WIPER_FAIL = re.compile(r"stops? (mid sweep|halfway|in the middle)|stopped (mid sweep|halfway)|not clearing the rain", re.I)
CHARGE_FAIL = re.compile(r"cannot start charging|can't start charging|charge stops|cable is still locked|will not release|stopped charging|won't open from", re.I)

def classify(code, subject, text):
    code = code.strip().upper()
    full = f"{subject}. {text}"
    full = re.sub(r"pull(ed|ing|s)? (over|in)\b", "moved aside", full, flags=re.I)  # "pulled over" is not the car pulling
    fine = bool(BRAKES_FINE.search(full))
    brake_danger = (not fine) and (BRAKE_FEEL.search(full) or PULL_BRAKING.search(full))

    if code in LIFE_THREATENING:
        return "urgent"
    if code in {"EPAS_W202", "EPAS_A191"}:
        if brake_danger or STEERING_SPEED.search(full): return "urgent"
        return "soon"
    if code == "ESP_W003":
        if brake_danger or LOSS_OF_GRIP.search(full): return "urgent"
        return "soon"
    if code == "BRK_W003":
        if brake_danger: return "urgent"
        return "soon"

    # every other code (including NONE): the message decides, but only on danger symptoms
    if brake_danger or STEERING_SPEED.search(full):
        return "urgent"
    if code == "NONE":
        if BRAKE_MENTION.search(full) and not fine and re.search(r"grind|brake feel|brakes feel|feel a bit off|rubbing|pedal", full, re.I):
            return "soon"
        if STEERING_ODD.search(full): return "soon"
    if HAZARD_SMELL.search(full) or TYRE_WARN.search(full): return "soon"
    if WIPER_FAIL.search(full) and "rear" not in full.lower(): return "soon"
    if (code == "CP_A004" or "charg" in full.lower()) and CHARGE_FAIL.search(full): return "soon"
    return "routine"

def main():
    df = pd.read_csv(SRC)
    df["urgency_tag"] = [classify(c, s, t) for c, s, t in zip(df.vehicle_alert_code, df.message_subject, df.message_text)]
    cols = ["message_id", "customer_name", "vehicle_model", "model_year", "vin_last6", "odometer_km",
            "service_center", "vehicle_alert_code", "message_subject", "message_text", "urgency_tag"]
    df[cols].to_csv(OUT, index=False)
    print(df.urgency_tag.value_counts())
    print(pd.crosstab(df.vehicle_alert_code.str.upper(), df.urgency_tag))


if __name__ == "__main__":
    main()
