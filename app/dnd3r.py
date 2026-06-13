import re
import random

from app.money import format_money_summary


STAT_LABELS = {"str": "力量", "dex": "敏捷", "con": "体质", "int": "智力", "wis": "感知", "cha": "魅力"}


def parse_int(value, default=0):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def parse_class_line(line):
    parts = line.split()
    if not parts:
        return "", 0
    if len(parts) >= 2 and parts[-1].isdigit():
        return " ".join(parts[:-1]), int(parts[-1])
    return parts[0], 1


def parse_count_line(line):
    parts = line.split()
    if not parts:
        return "", 0
    if len(parts) >= 2 and parts[-1].isdigit():
        return " ".join(parts[:-1]), int(parts[-1])
    return parts[0], 1


def calculate_wealth_summary(data, get_rule):
    coin_total = parse_int(data.get("wealth", 0), 0)
    item_total = 0
    priced_items = []
    unpriced_items = []
    for item_line in data.get("items", []) or []:
        rule_id, count = parse_count_line(str(item_line))
        rule = get_rule(rule_id) if rule_id else None
        if not rule:
            unpriced_items.append((rule_id or str(item_line), count, "缺失引用"))
            continue
        price = parse_int(rule.get("price", ""), 0)
        if price <= 0:
            unpriced_items.append((rule_id, count, "未填写价格"))
            continue
        subtotal = price * count
        item_total += subtotal
        priced_items.append((rule_id, rule.get("name", rule_id), count, price, subtotal))
    return {
        "coins": coin_total,
        "items": item_total,
        "assets": coin_total + item_total,
        "priced_items": priced_items,
        "unpriced_items": unpriced_items,
    }


def build_wealth_lines(data, get_rule):
    summary = calculate_wealth_summary(data, get_rule)
    if not summary["coins"] and not summary["items"] and not summary["unpriced_items"]:
        return []
    lines = [
        "## 财产",
        f"- 总货币：{format_money_summary(summary['coins'])}",
        f"- 总资产：{format_money_summary(summary['assets'])}",
    ]
    if summary["priced_items"]:
        lines.append("- 物品价值：")
        for _rule_id, name, count, price, subtotal in summary["priced_items"]:
            lines.append(f"  - {name} x{count}：{format_money_summary(subtotal)}（单价{format_money_summary(price)}）")
    if summary["unpriced_items"]:
        lines.append("- 未计入资产的物品：")
        for rule_id, count, reason in summary["unpriced_items"]:
            lines.append(f"  - {rule_id} x{count}：{reason}")
    lines.append("")
    return lines


def dnd_stat_labels():
    return dict(STAT_LABELS)


def parse_race_adjustments(race_rule):
    labels = dnd_stat_labels()
    by_label = {label: key for key, label in labels.items()}
    adjustments = {key: 0 for key in labels}
    details = []
    unresolved = []
    if not race_rule:
        return adjustments, details, unresolved
    raw = str(race_rule.get("abilityAdjustments", "") or "").strip()
    if not raw or raw == "无":
        return adjustments, details, unresolved
    chunks = [x.strip() for x in re.split(r"[，,；;\n]+", raw) if x.strip()]
    generic_numbers = []
    for chunk in chunks:
        matched = False
        for label, key in by_label.items():
            if label not in chunk:
                continue
            matched = True
            numbers = re.findall(r"[-+]?\d+", chunk)
            if numbers:
                value = int(numbers[-1])
                adjustments[key] += value
                details.append((label, value, chunk))
            else:
                unresolved.append(chunk)
            break
        if not matched:
            generic_numbers.extend(int(x) for x in re.findall(r"[-+]?\d+", chunk))
    if not details and generic_numbers:
        unresolved.append(raw)
    return adjustments, details, unresolved


def dnd_final_stats(data, get_rule):
    base_stats = data.get("stats", {})
    race = get_rule(data.get("race", ""))
    adjustments, details, unresolved = parse_race_adjustments(race)
    final_stats = {}
    for key in dnd_stat_labels():
        final_stats[key] = parse_int(base_stats.get(key), 10) + adjustments.get(key, 0)
    return final_stats, adjustments, details, unresolved, race


def build_dnd_stat_preview(data, get_rule):
    stats = data.get("stats", {})
    labels = dnd_stat_labels()
    if not stats:
        return []
    final_stats, adjustments, details, unresolved, race = dnd_final_stats(data, get_rule)
    lines = ["## 基础属性"]
    if race:
        lines.append(f"- 种族：{race.get('name', data.get('race', ''))}")
        if details:
            lines.append("- 种族属性调整：" + "；".join(f"{label} {value:+d}" for label, value, _raw in details))
        if unresolved:
            lines.append("- 未应用的种族属性说明：" + "；".join(unresolved))
    for key, label in labels.items():
        value = parse_int(stats.get(key), 10)
        race_adjust = adjustments.get(key, 0)
        final_value = final_stats[key]
        mod = (final_value - 10) // 2
        if race_adjust:
            lines.append(f"- {label} {value} {race_adjust:+d} = {final_value}（调整值 {mod:+d}）")
        else:
            lines.append(f"- {label} {final_value}（调整值 {mod:+d}）")
    lines.append("")
    return lines


def calculate_bab(bab_type, level):
    if bab_type == "高":
        return level
    if bab_type == "中":
        return level * 3 // 4
    return level // 2


def build_dnd_class_calculation(data, get_rule, randint=None):
    randint = randint or random.randint
    class_lines = data.get("classes", [])
    if not class_lines:
        return []
    final_stats, _adjustments, _details, _unresolved, _race = dnd_final_stats(data, get_rule)
    con_mod = (parse_int(final_stats.get("con"), 10) - 10) // 2
    int_mod = (parse_int(final_stats.get("int"), 10) - 10) // 2
    total_bab = 0
    total_skill_points = 0
    hp_parts = []
    lines = ["## 自动计算"]
    for class_line in class_lines:
        rule_id, level = parse_class_line(class_line)
        rule = get_rule(rule_id)
        if not rule:
            continue
        hit_die = parse_int(str(rule.get("hitDie", "")).lower().replace("d", ""), 0)
        bab_type = rule.get("bab", "")
        skill_base = parse_int(rule.get("skillPoints", ""), 0)
        hp_rolls = [randint(1, hit_die) if hit_die else 0 for _ in range(level)]
        hp_total = sum(hp_rolls) + con_mod * level
        hp_parts.append(f"{rule.get('name', rule_id)}: {' + '.join(str(x) for x in hp_rolls)} + 体质调整{con_mod}x{level} = {hp_total}")
        total_bab += calculate_bab(bab_type, level)
        total_skill_points += max(1, skill_base + int_mod) * level
    if hp_parts:
        lines.append("### 生命骰")
        lines.extend(f"- {x}" for x in hp_parts)
    lines.append(f"- BAB 合计：+{total_bab}")
    lines.append(f"- 技能点合计：{total_skill_points}")
    lines.append("")
    return lines


def build_dnd_preview(data, get_rule):
    lines = ["# DND 引用预览", ""]
    has_content = any(data.get(key) for key in ["race", "classes", "feats", "spells", "items", "wealth"])
    lines.extend(build_dnd_stat_preview(data, get_rule))
    lines.extend(build_wealth_lines(data, get_rule))
    sections = [("race", "种族"), ("classes", "职业"), ("feats", "专长"), ("spells", "魔法"), ("items", "物品")]
    for key, label in sections:
        values = data.get(key, [])
        if isinstance(values, str):
            values = [values] if values else []
        if not values:
            continue
        lines.append(f"## {label}")
        for value in values:
            if key == "classes":
                rule_id = parse_class_line(value)[0]
            elif key == "items":
                rule_id = parse_count_line(value)[0]
            else:
                rule_id = value
            rule = get_rule(rule_id)
            if rule:
                if key == "classes":
                    _rule_id, level = parse_class_line(value)
                    lines.append(f"- {rule.get('name', rule_id)} {level}级 ({rule_id})")
                elif key == "items":
                    _rule_id, count = parse_count_line(value)
                    lines.append(f"- {rule.get('name', rule_id)} x{count} ({rule_id})")
                else:
                    lines.append(f"- {rule.get('name', rule_id)} ({rule_id})")
            else:
                lines.append(f"- 缺失引用：{value}")
        lines.append("")
    lines.extend(build_dnd_class_calculation(data, get_rule))
    if not has_content:
        lines.append("尚未填写 DND 引用。")
    return lines


def empty_3r_data():
    return {"race": "", "classes": [], "feats": [], "spells": [], "items": [], "wealth": 0}


def build_3r_tasks(data, get_rule=None):
    tasks = ["# 3R 自动计算人物卡", ""]
    if get_rule:
        tasks.extend(build_wealth_lines(data, get_rule))
    elif data.get("wealth"):
        tasks += ["## 财产", f"- 总货币：{format_money_summary(data.get('wealth', 0))}", f"- 总资产：{format_money_summary(data.get('wealth', 0))}", ""]
    if data.get("classes"):
        tasks += ["## 职业", *[f"- 确认职业等级与职业能力：{x}" for x in data["classes"]], ""]
    if data.get("feats"):
        tasks += ["## 专长", *[f"- 检查前置条件、加值与适用场景：{x}" for x in data["feats"]], ""]
    if data.get("spells"):
        tasks += ["## 魔法", *[f"- 检查法术等级、豁免、施法时间、持续时间与材料：{x}" for x in data["spells"]], ""]
    if data.get("items"):
        tasks += ["## 物品", *[f"- 检查价格、重量、装备部位、使用次数与规则效果：{x}" for x in data["items"]], ""]
    if len(tasks) == 2:
        tasks.append("尚未填写 3R 列表。")
    return tasks
