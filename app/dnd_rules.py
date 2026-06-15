# -*- coding: utf-8 -*-
import json
import re


STAT_KEYS = ["str", "dex", "con", "int", "wis", "cha"]
STAT_LABELS = {
    "str": "力量",
    "dex": "敏捷",
    "con": "体质",
    "int": "智力",
    "wis": "感知",
    "cha": "魅力",
}
SAVE_LABELS = {"fort": "强韧", "ref": "反射", "will": "意志"}


def parse_int(value, default=0):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def parse_float(value, default=0.0):
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return default


def parse_bool_text(value, default=False):
    text = str(value or "").strip().lower()
    if not text:
        return default
    if text in {"1", "true", "yes", "y", "on", "是", "需要", "受训", "有"}:
        return True
    if text in {"0", "false", "no", "n", "off", "否", "不", "无需", "无"}:
        return False
    return default


def rule_payload(rule):
    if not isinstance(rule, dict):
        return {}
    value = rule.get("rules", {})
    if isinstance(value, dict):
        return value
    if isinstance(value, str) and value.strip():
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return {}
        return parsed if isinstance(parsed, dict) else {}
    return {}


def nested_get(data, path, default=None):
    current = data
    for key in path:
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]
    return current


def rule_value(rule, *paths, legacy_key=None, default=None):
    payload = rule_payload(rule)
    for path in paths:
        keys = path if isinstance(path, (list, tuple)) else (path,)
        value = nested_get(payload, keys, None)
        if value not in (None, ""):
            return value
    if legacy_key and isinstance(rule, dict):
        value = rule.get(legacy_key)
        if value not in (None, ""):
            return value
    return default


def parse_dice_size(value, default=0):
    match = re.search(r"d?\s*(\d+)", str(value or "").lower())
    return int(match.group(1)) if match else default


def parse_hit_die_text(value):
    text = str(value or "").strip().lower()
    if not text:
        return "", "生命骰为空"
    match = re.search(r"d\s*(\d+)|^(\d+)$", text)
    if not match:
        return "", f"无法识别生命骰：{value}"
    size = match.group(1) or match.group(2)
    return f"d{size}", ""


def normalize_bab_type(value):
    bab, _problem = parse_bab_text(value)
    return bab or "low"


def parse_bab_text(value):
    text = str(value or "").strip().lower()
    if not text:
        return "", "BAB 为空"
    if text in {"full", "high", "good", "高", "良好", "1", "+1/level"} or "full" in text or "高" in text:
        return "high", ""
    if text in {"medium", "mid", "average", "中", "中等", "0.75", "3/4"} or "3/4" in text or "medium" in text or "中" in text:
        return "medium", ""
    if text in {"low", "poor", "低", "差", "0.5", "1/2"} or "1/2" in text or "low" in text or "低" in text:
        return "low", ""
    return "", f"无法识别 BAB：{value}"


def normalize_save_type(value):
    text = str(value or "").strip().lower()
    if text in {"good", "high", "高", "强", "良好"}:
        return "good"
    return "poor"


def parse_save_text(value):
    if isinstance(value, dict):
        return {key: normalize_save_type(value.get(key)) for key in ["fort", "ref", "will"]}, ""
    text = str(value or "").strip()
    if not text:
        return {}, "豁免为空"
    result = {}
    aliases = {
        "fort": ["fort", "fortitude", "强韧", "体质"],
        "ref": ["ref", "reflex", "反射", "敏捷"],
        "will": ["will", "意志", "感知"],
    }
    value_pattern = r"(good|poor|high|low|高|低|强|弱|良好|差)"
    for key, names in aliases.items():
        found = None
        for name in names:
            after = re.search(rf"{re.escape(name)}\s*[:：]?\s*{value_pattern}", text, re.I)
            before = re.search(rf"{value_pattern}\s*[:：]?\s*{re.escape(name)}", text, re.I)
            match = after or before
            if match:
                found = normalize_save_type(match.group(1))
                break
        if found:
            result[key] = found
    if len(result) != 3:
        missing = ", ".join(key for key in ["fort", "ref", "will"] if key not in result)
        return result, f"无法完整识别豁免：{value}；缺少 {missing}"
    return result, ""


def parse_skill_points_text(value):
    text = str(value or "").strip()
    if not text:
        return 0, "技能点/级为空"
    numbers = re.findall(r"-?\d+", text)
    if not numbers:
        return 0, f"无法识别技能点/级：{value}"
    return int(numbers[0]), ""


def parse_text_ability_adjustments(raw):
    adjustments = {key: 0 for key in STAT_KEYS}
    details = []
    unresolved = []
    text = str(raw or "").strip()
    if not text or text in {"无", "none", "-"}:
        return adjustments, details, unresolved
    label_to_key = {label: key for key, label in STAT_LABELS.items()}
    label_to_key.update({"str": "str", "dex": "dex", "con": "con", "int": "int", "wis": "wis", "cha": "cha"})
    chunks = [x.strip() for x in re.split(r"[,，;；、\n]+", text) if x.strip()]
    for chunk in chunks:
        matched = False
        for label, key in label_to_key.items():
            if label.lower() not in chunk.lower():
                continue
            numbers = re.findall(r"[-+]?\d+", chunk)
            if numbers:
                value = int(numbers[-1])
                adjustments[key] += value
                details.append((STAT_LABELS[key], value, chunk))
            else:
                unresolved.append(chunk)
            matched = True
            break
        if not matched and re.search(r"[-+]?\d+", chunk):
            unresolved.append(chunk)
    return adjustments, details, unresolved


def class_hit_die(rule):
    return parse_dice_size(rule_value(rule, ("class", "hitDie"), "hitDie", legacy_key="hitDie"), 0)


def class_bab_type(rule):
    return normalize_bab_type(rule_value(rule, ("class", "bab"), "bab", legacy_key="bab", default="low"))


def class_skill_points(rule):
    value = rule_value(rule, ("class", "skillPointsPerLevel"), "skillPoints", legacy_key="skillPoints", default=0)
    return parse_int(value, 0)


def class_save_progression(rule):
    value = rule_value(rule, ("class", "saves"), "saves", legacy_key="saves", default={})
    parsed, problem = parse_save_text(value)
    if problem:
        return {"fort": "poor", "ref": "poor", "will": "poor"}
    return parsed


def class_skills(rule):
    value = rule_value(rule, ("class", "classSkills"), "classSkills", default=[])
    return [str(x) for x in value] if isinstance(value, list) else []


def race_ability_adjustments(rule):
    payload_value = rule_value(rule, ("race", "abilityAdjustments"), "abilityAdjustments", default=None)
    if isinstance(payload_value, dict):
        adjustments = {key: parse_int(payload_value.get(key), 0) for key in STAT_KEYS}
        details = [(STAT_LABELS[key], value, f"rules.race.abilityAdjustments.{key}") for key, value in adjustments.items() if value]
        return adjustments, details, []
    return parse_text_ability_adjustments(str(payload_value or rule.get("abilityAdjustments", "") or ""))


def race_size(rule):
    return str(rule_value(rule, ("race", "size"), "size", legacy_key="size", default="medium") or "medium").strip()


def race_speed(rule):
    return parse_int(rule_value(rule, ("race", "speedFt"), "speedFt", "speed", legacy_key="speed", default=30), 30)


def race_languages(rule):
    value = rule_value(rule, ("race", "languages"), "languages", legacy_key="languages", default=[])
    if isinstance(value, list):
        return [str(x).strip() for x in value if str(x).strip()]
    return [x.strip() for x in re.split(r"[,，;；、\n]+", str(value or "")) if x.strip()]


def item_price(rule):
    return parse_int(rule_value(rule, ("item", "priceCopper"), "priceCopper", "price", legacy_key="price", default=0), 0)


def item_weight(rule):
    value = rule_value(rule, ("item", "weightLb"), "weightLb", "weight", legacy_key="weight", default="")
    try:
        number = float(value)
    except (TypeError, ValueError):
        return value
    return int(number) if number.is_integer() else number


def item_kind(rule):
    return str(rule_value(rule, ("item", "kind"), "kind", default="") or "").strip().lower()


def item_weapon(rule):
    value = rule_value(rule, ("item", "weapon"), "weapon", default={})
    return value if isinstance(value, dict) else {}


def item_armor(rule):
    value = rule_value(rule, ("item", "armor"), "armor", default={})
    return value if isinstance(value, dict) else {}


def item_slot(rule):
    return str(rule_value(rule, ("item", "slot"), "slot", legacy_key="slot", default="") or "").strip()


def skill_ability(rule):
    value = str(rule_value(rule, ("skill", "ability"), "ability", legacy_key="ability", default="") or "").strip().lower()
    aliases = {"力量": "str", "敏捷": "dex", "体质": "con", "智力": "int", "感知": "wis", "魅力": "cha"}
    return aliases.get(value, value)


def skill_trained_only(rule):
    return bool(rule_value(rule, ("skill", "trainedOnly"), "trainedOnly", legacy_key="trainedOnly", default=False))


def skill_armor_check_penalty(rule):
    return bool(rule_value(rule, ("skill", "armorCheckPenalty"), "armorCheckPenalty", legacy_key="armorCheckPenalty", default=False))


def calculate_bab_value(bab_type, level):
    normalized = normalize_bab_type(bab_type)
    if normalized == "high":
        return level
    if normalized == "medium":
        return level * 3 // 4
    return level // 2


def calculate_save_value(save_type, level):
    if normalize_save_type(save_type) == "good":
        return 2 + level // 2
    return level // 3


def rule_json_template(rule_type):
    templates = {
        "races": {
            "race": {
                "abilityAdjustments": {"str": 0, "dex": 0, "con": 0, "int": 0, "wis": 0, "cha": 0},
                "size": "medium",
                "speedFt": 30,
                "languages": [],
                "traits": [],
                "vision": "",
                "favoredClass": "",
            }
        },
        "classes": {
            "class": {
                "hitDie": "d8",
                "bab": "medium",
                "saves": {"fort": "good", "ref": "poor", "will": "poor"},
                "skillPointsPerLevel": 2,
                "classSkills": [],
                "proficiencies": [],
                "featuresByLevel": {},
                "spellcasting": {},
            }
        },
        "items": {
            "item": {
                "kind": "",
                "priceCopper": 0,
                "weightLb": 0,
                "slot": "",
                "weapon": {"damage": "", "critical": "", "range": "", "attackAbility": "", "enhancement": 0},
                "armor": {"armorBonus": 0, "shieldBonus": 0, "maxDex": "", "checkPenalty": 0},
                "effects": [],
            }
        },
        "feats": {"feat": {"prerequisites": [], "effects": []}},
        "spells": {
            "spell": {
                "levels": {},
                "components": [],
                "target": "",
                "area": "",
                "effect": "",
                "spellResistance": "",
                "descriptors": [],
                "effects": [],
            }
        },
        "skills": {"skill": {"ability": "", "trainedOnly": False, "armorCheckPenalty": False, "synergy": []}},
    }
    return templates.get(rule_type, {})


def merge_generated_rules(current, generated):
    if not isinstance(current, dict):
        current = {}
    result = dict(current)
    for key, value in generated.items():
        if isinstance(value, dict):
            result[key] = merge_generated_rules(result.get(key, {}), value)
        elif isinstance(value, list):
            if value or not result.get(key):
                result[key] = value
        elif value not in (None, ""):
            result[key] = value
        elif key not in result:
            result[key] = value
    return result


def generate_structured_rules(rule_type, rule):
    problems = []
    generated = rule_json_template(rule_type)
    if rule_type == "races":
        adjustments, _details, unresolved = parse_text_ability_adjustments(rule.get("abilityAdjustments", ""))
        if unresolved:
            problems.append("无法识别属性调整：" + "；".join(unresolved))
        generated["race"]["abilityAdjustments"] = adjustments
        generated["race"]["size"] = str(rule.get("size", "") or "medium").strip()
        generated["race"]["speedFt"] = parse_int(rule.get("speed", 30), 30)
        generated["race"]["languages"] = race_languages(rule)
    elif rule_type == "classes":
        hit_die, problem = parse_hit_die_text(rule.get("hitDie", ""))
        if problem:
            problems.append(problem)
        else:
            generated["class"]["hitDie"] = hit_die
        bab, problem = parse_bab_text(rule.get("bab", ""))
        if problem:
            problems.append(problem)
        else:
            generated["class"]["bab"] = bab
        saves, problem = parse_save_text(rule.get("saves", ""))
        if problem:
            problems.append(problem)
        else:
            generated["class"]["saves"] = saves
        skill_points, problem = parse_skill_points_text(rule.get("skillPoints", ""))
        if problem:
            problems.append(problem)
        else:
            generated["class"]["skillPointsPerLevel"] = skill_points
    elif rule_type == "items":
        generated["item"]["priceCopper"] = parse_int(rule.get("price", 0), 0)
        weight = rule.get("weight", "")
        if weight not in ("", None):
            try:
                generated["item"]["weightLb"] = float(weight)
                if generated["item"]["weightLb"].is_integer():
                    generated["item"]["weightLb"] = int(generated["item"]["weightLb"])
            except (TypeError, ValueError):
                problems.append(f"无法识别重量/磅：{weight}")
        slot = str(rule.get("slot", "") or "").strip()
        if slot:
            generated["item"]["slot"] = slot
        kind = str(rule.get("kind", "") or "").strip().lower()
        if kind:
            generated["item"]["kind"] = kind
    elif rule_type == "feats":
        prereq = str(rule.get("prerequisites", "") or "").strip()
        generated["feat"]["prerequisites"] = [x.strip() for x in re.split(r"[,，;；\n]+", prereq) if x.strip()]
    elif rule_type == "spells":
        level = str(rule.get("spellLevel", "") or "").strip()
        if level:
            generated["spell"]["levels"] = {"default": level}
        generated["spell"]["school"] = str(rule.get("school", "") or "").strip()
        generated["spell"]["castingTime"] = str(rule.get("castingTime", "") or "").strip()
        generated["spell"]["range"] = str(rule.get("range", "") or "").strip()
        generated["spell"]["duration"] = str(rule.get("duration", "") or "").strip()
        generated["spell"]["savingThrow"] = str(rule.get("savingThrow", "") or "").strip()
    elif rule_type == "skills":
        ability = skill_ability(rule)
        if ability and ability not in STAT_KEYS:
            problems.append(f"无法识别技能关键属性：{rule.get('ability', '')}")
        else:
            generated["skill"]["ability"] = ability
        generated["skill"]["trainedOnly"] = parse_bool_text(rule.get("trainedOnly", ""))
        generated["skill"]["armorCheckPenalty"] = parse_bool_text(rule.get("armorCheckPenalty", ""))
    else:
        problems.append(f"不支持的规则类型：{rule_type}")
    if problems:
        return None, problems
    return merge_generated_rules(rule.get("rules", {}), generated), []


def auto_generate_structured_rules_for_save(rule_type, rule):
    if not legacy_rule_fields_have_content(rule_type, rule):
        current = rule.get("rules", {})
        return current if isinstance(current, dict) and current else rule_json_template(rule_type), []
    return generate_structured_rules(rule_type, rule)


def legacy_rule_fields_have_content(rule_type, rule):
    field_map = {
        "races": ["abilityAdjustments", "size", "speed", "languages"],
        "classes": ["hitDie", "bab", "saves", "skillPoints"],
        "items": ["price", "weight", "slot"],
        "feats": ["prerequisites"],
        "spells": ["spellLevel", "school", "castingTime", "range", "duration", "savingThrow"],
        "skills": ["ability", "trainedOnly", "armorCheckPenalty"],
    }
    return any(str(rule.get(key, "") or "").strip() for key in field_map.get(rule_type, []))


def batch_generate_structured_rules(rule_type, rules):
    generated_by_id = {}
    problems = []
    for rule in rules:
        rule_id = rule.get("id", "<missing id>")
        generated, rule_problems = generate_structured_rules(rule_type, rule)
        if rule_problems:
            problems.extend(f"{rule_id}: {problem}" for problem in rule_problems)
        else:
            generated_by_id[rule_id] = generated
    if problems:
        return {}, problems
    return generated_by_id, []


def rule_structure_problems(rule_type, rule):
    problems = []
    payload = rule_payload(rule)
    if not payload:
        problems.append("缺少 rules 结构化对象")
        return problems
    if rule_type == "classes":
        class_data = payload.get("class", {})
        for key in ["hitDie", "bab", "saves", "skillPointsPerLevel"]:
            if key not in class_data or class_data.get(key) in ("", None):
                problems.append(f"class.{key} 缺失")
    elif rule_type == "races":
        race_data = payload.get("race", {})
        if not isinstance(race_data.get("abilityAdjustments"), dict):
            problems.append("race.abilityAdjustments 缺失或不是对象")
        if "speedFt" not in race_data:
            problems.append("race.speedFt 缺失")
    elif rule_type == "items":
        item_data = payload.get("item", {})
        for key in ["priceCopper", "weightLb"]:
            if key not in item_data:
                problems.append(f"item.{key} 缺失")
        kind = str(item_data.get("kind", "") or "").lower()
        if kind == "weapon" and not item_data.get("weapon", {}).get("damage"):
            problems.append("weapon.damage 缺失")
        if kind == "armor" and "armorBonus" not in item_data.get("armor", {}):
            problems.append("armor.armorBonus 缺失")
    elif rule_type == "skills":
        skill_data = payload.get("skill", {})
        if skill_data.get("ability") not in STAT_KEYS:
            problems.append("skill.ability 缺失或无法识别")
    return problems


def build_rule_structure_report(rules):
    lines = ["# 规则结构报告", ""]
    total = 0
    problem_count = 0
    for rule in rules:
        rule_type = rule.get("type", "")
        problems = rule_structure_problems(rule_type, rule)
        total += 1
        if problems:
            problem_count += 1
            lines.append(f"- {rule.get('id', '<missing id>')}：")
            lines.extend(f"  - {problem}" for problem in problems)
    if problem_count == 0:
        lines.append(f"全部 {total} 条规则都有可用的结构化字段。")
    else:
        lines.insert(2, f"发现 {problem_count}/{total} 条规则存在结构化缺口。")
        lines.insert(3, "")
    return lines
