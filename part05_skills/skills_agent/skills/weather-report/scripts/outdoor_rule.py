"""Outdoor activity decision (deterministic code: the same input always gives the same result).

Usage : python outdoor_rule.py --condition Sunny --temp 18
Output: {"condition": "Sunny", "temp": 18.0, "verdict": "Allowed", "reason": "..."}
"""
import argparse
import json

parser = argparse.ArgumentParser()
parser.add_argument("--condition", required=True)
parser.add_argument("--temp", required=True)
a = parser.parse_args()

temp = float(str(a.temp).replace("°C", "").strip())
cond = a.condition.lower()
if temp >= 33:
    verdict, reason = "Not allowed", "Heat wave (33°C or above)"
elif temp <= -10:
    verdict, reason = "Not allowed", "Cold wave (-10°C or below)"
elif any(w in cond for w in ("rain", "snow", "thunderstorm")):
    verdict, reason = "Not allowed", f"Precipitation ({a.condition})"
elif "cloudy" in cond and "partly" not in cond:
    verdict, reason = "Caution", "Cloudy"
elif any(w in cond for w in ("sunny", "clear", "partly cloudy")):
    verdict, reason = "Allowed", a.condition
else:
    verdict, reason = "Undetermined", f"Weather not covered by the rules ({a.condition})"

print(json.dumps({"condition": a.condition, "temp": temp, "verdict": verdict, "reason": reason},
                 ensure_ascii=False))
