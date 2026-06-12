import re


def coin_parts_from_copper(value):
    try:
        copper = int(value)
    except (TypeError, ValueError):
        copper = 0
    platinum, remaining = divmod(copper, 1000)
    gold, remaining = divmod(remaining, 100)
    silver, copper = divmod(remaining, 10)
    return {"pp": platinum, "gp": gold, "sp": silver, "cp": copper, "copper": int(value or 0)}


def copper_from_coin_parts(parts):
    total = 0
    for key, rate in [("pp", 1000), ("gp", 100), ("sp", 10), ("cp", 1)]:
        try:
            value = parts.get(key, "")
            if hasattr(value, "get"):
                value = value.get()
            total += int(str(value or "0")) * rate
        except ValueError:
            pass
    return total


def parse_weight_value(value):
    text = str(value or "").strip()
    if not text:
        return ""
    match = re.search(r"-?\d+(?:\.\d+)?", text)
    if not match:
        return text
    number = float(match.group(0))
    return int(number) if number.is_integer() else number
