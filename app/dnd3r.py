# -*- coding: utf-8 -*-
import random

from app.dnd_rules import (
    SAVE_LABELS,
    STAT_LABELS,
    calculate_bab_value,
    calculate_save_value,
    class_bab_type,
    class_hit_die,
    class_save_progression,
    class_skill_points,
    class_skills,
    item_armor,
    item_kind,
    item_price,
    item_weapon,
    item_weight,
    parse_int,
    race_ability_adjustments,
    race_size,
    race_speed,
    skill_ability,
    skill_armor_check_penalty,
    skill_trained_only,
)
from app.money import format_money_summary


def roll_character_hp(data, get_rule, randint=None):
    randint = randint or random.randint
    final_stats, _adjustments, _details, _unresolved, _race = dnd_final_stats(data, get_rule)
    con_mod = stat_modifier(final_stats.get("con", 10))
    total = 0
    parts = []
    missing = []
    for class_line in data.get("classes", []) or []:
        rule_id, level = parse_class_line(class_line)
        rule = get_rule(rule_id)
        if not rule:
            missing.append(rule_id or class_line)
            continue
        hit_die = class_hit_die(rule)
        rolls = [randint(1, hit_die) if hit_die else 0 for _ in range(level)]
        subtotal = sum(rolls) + con_mod * level
        total += subtotal
        parts.append(
            {
                "rule_id": rule_id,
                "name": rule.get("name", rule_id),
                "level": level,
                "hit_die": hit_die,
                "rolls": rolls,
                "con_mod": con_mod,
                "subtotal": subtotal,
            }
        )
    return {"hp": max(1, total), "parts": parts, "missing": missing}


def parse_class_line(line):
    parts = str(line or "").split()
    if not parts:
        return "", 0
    if len(parts) >= 2 and parts[-1].isdigit():
        return " ".join(parts[:-1]), int(parts[-1])
    return parts[0], 1


def parse_count_line(line):
    parts = str(line or "").split()
    if not parts:
        return "", 0
    if len(parts) >= 2 and parts[-1].isdigit():
        return " ".join(parts[:-1]), int(parts[-1])
    return parts[0], 1


def dnd_stat_labels():
    return dict(STAT_LABELS)


def parse_race_adjustments(race_rule):
    return race_ability_adjustments(race_rule or {})


def dnd_final_stats(data, get_rule):
    base_stats = data.get("stats", {})
    race = get_rule(data.get("race", ""))
    adjustments, details, unresolved = parse_race_adjustments(race)
    final_stats = {}
    for key in dnd_stat_labels():
        final_stats[key] = parse_int(base_stats.get(key), 10) + adjustments.get(key, 0)
    return final_stats, adjustments, details, unresolved, race


def stat_modifier(value):
    return (parse_int(value, 10) - 10) // 2


def calculate_bab(bab_type, level):
    return calculate_bab_value(bab_type, level)


def calculate_wealth_summary(data, get_rule):
    coin_total = parse_int(data.get("wealth", 0), 0)
    item_total = 0
    priced_items = []
    unpriced_items = []
    weight_total = 0.0
    weighted_items = []
    weapons = []
    armors = []
    for item_line in data.get("items", []) or []:
        rule_id, count = parse_count_line(item_line)
        rule = get_rule(rule_id) if rule_id else None
        if not rule:
            unpriced_items.append((rule_id or str(item_line), count, "缺失引用"))
            continue
        price = item_price(rule)
        if price <= 0:
            unpriced_items.append((rule_id, count, "未填写价格"))
        else:
            subtotal = price * count
            item_total += subtotal
            priced_items.append((rule_id, rule.get("name", rule_id), count, price, subtotal))
        weight = item_weight(rule)
        if isinstance(weight, (int, float)):
            subtotal_weight = weight * count
            weight_total += subtotal_weight
            weighted_items.append((rule_id, rule.get("name", rule_id), count, weight, subtotal_weight))
        kind = item_kind(rule)
        if kind == "weapon":
            weapons.append((rule_id, rule.get("name", rule_id), count, item_weapon(rule)))
        elif kind == "armor":
            armors.append((rule_id, rule.get("name", rule_id), count, item_armor(rule)))
    return {
        "coins": coin_total,
        "items": item_total,
        "assets": coin_total + item_total,
        "priced_items": priced_items,
        "unpriced_items": unpriced_items,
        "weight": weight_total,
        "weighted_items": weighted_items,
        "weapons": weapons,
        "armors": armors,
    }


def calculate_armor_summary(data, get_rule):
    final_stats, _adjustments, _details, _unresolved, _race = dnd_final_stats(data, get_rule)
    dex_mod = stat_modifier(final_stats.get("dex", 10))
    armor_bonus = 0
    shield_bonus = 0
    check_penalty = 0
    max_dex_values = []
    equipped = []
    for _rule_id, name, count, armor in calculate_wealth_summary(data, get_rule)["armors"]:
        armor_count = max(1, count)
        bonus = parse_int(armor.get("armorBonus"), 0)
        shield = parse_int(armor.get("shieldBonus"), 0)
        penalty = parse_int(armor.get("checkPenalty"), 0)
        max_dex_raw = armor.get("maxDex")
        armor_bonus += bonus * armor_count
        shield_bonus += shield * armor_count
        check_penalty += penalty * armor_count
        if max_dex_raw not in ("", None):
            max_dex_values.append(parse_int(max_dex_raw, dex_mod))
        equipped.append(
            {
                "name": name,
                "count": armor_count,
                "armor_bonus": bonus,
                "shield_bonus": shield,
                "check_penalty": penalty,
                "max_dex": max_dex_raw,
            }
        )
    effective_dex = min([dex_mod] + max_dex_values) if max_dex_values else dex_mod
    return {
        "base": 10,
        "dex": dex_mod,
        "effective_dex": effective_dex,
        "armor": armor_bonus,
        "shield": shield_bonus,
        "check_penalty": check_penalty,
        "ac": 10 + effective_dex + armor_bonus + shield_bonus,
        "touch_ac": 10 + dex_mod,
        "flat_footed_ac": 10 + armor_bonus + shield_bonus,
        "equipped": equipped,
    }


def calculate_save_summary(data, get_rule, randint=None):
    final_stats, _adjustments, _details, _unresolved, _race = dnd_final_stats(data, get_rule)
    class_summary = calculate_class_summary(data, get_rule, randint=randint or (lambda a, b: b))
    ability_keys = {"fort": "con", "ref": "dex", "will": "wis"}
    result = {}
    for save_key, ability_key in ability_keys.items():
        base = class_summary["saves"].get(save_key, 0)
        ability_mod = stat_modifier(final_stats.get(ability_key, 10))
        result[save_key] = {
            "base": base,
            "ability": ability_mod,
            "total": base + ability_mod,
            "ability_key": ability_key,
        }
    return result


def weapon_attack_ability(weapon):
    value = str(weapon.get("attackAbility", "") or weapon.get("ability", "") or "").strip().lower()
    aliases = {"力量": "str", "敏捷": "dex", "体质": "con", "智力": "int", "感知": "wis", "魅力": "cha"}
    if value in aliases:
        return aliases[value]
    if value in STAT_LABELS:
        return value
    if weapon.get("range"):
        return "dex"
    return "str"


def calculate_weapon_attacks(data, get_rule, randint=None):
    final_stats, _adjustments, _details, _unresolved, _race = dnd_final_stats(data, get_rule)
    class_summary = calculate_class_summary(data, get_rule, randint=randint or (lambda a, b: b))
    bab = class_summary["bab"]
    attacks = []
    for _rule_id, name, count, weapon in calculate_wealth_summary(data, get_rule)["weapons"]:
        ability = weapon_attack_ability(weapon)
        ability_mod = stat_modifier(final_stats.get(ability, 10))
        enhancement = parse_int(weapon.get("enhancement"), 0)
        total = bab + ability_mod + enhancement
        attacks.append(
            {
                "name": name,
                "count": max(1, count),
                "bab": bab,
                "ability": ability,
                "ability_mod": ability_mod,
                "enhancement": enhancement,
                "total": total,
                "damage": weapon.get("damage", ""),
                "critical": weapon.get("critical", ""),
                "range": weapon.get("range", ""),
            }
        )
    return attacks


def build_character_sheet_model(character, get_rule, randint=None):
    dnd_data = {}
    dnd_data.update(empty_3r_data())
    dnd_data.update(character.get("dnd3r", {}) if isinstance(character, dict) else {})
    randint = randint or (lambda a, b: b)
    final_stats, _adjustments, _details, _unresolved, race = dnd_final_stats(dnd_data, get_rule)
    class_summary = calculate_class_summary(dnd_data, get_rule, randint=randint)
    armor_summary = calculate_armor_summary(dnd_data, get_rule)
    save_summary = calculate_save_summary(dnd_data, get_rule, randint=randint)
    attacks = calculate_weapon_attacks(dnd_data, get_rule, randint=randint)
    stored_hp = parse_int(dnd_data.get("hp"), 0)
    hp = stored_hp if stored_hp > 0 else max(1, class_summary["hp"])
    return {
        "id": character.get("id", "") if isinstance(character, dict) else "",
        "name": character.get("name", character.get("id", "")) if isinstance(character, dict) else "",
        "race": race.get("name", dnd_data.get("race", "")) if race else "",
        "classes": class_summary["classes"],
        "level": sum(level for _rule_id, _name, level in class_summary["classes"]),
        "stats": final_stats,
        "mods": {key: stat_modifier(value) for key, value in final_stats.items()},
        "hp": hp,
        "calculated_hp": max(1, class_summary["hp"]),
        "bab": class_summary["bab"],
        "speed": race_speed(race) if race else 30,
        "armor": armor_summary,
        "saves": save_summary,
        "attacks": attacks,
        "wealth": calculate_wealth_summary(dnd_data, get_rule),
        "source": dnd_data,
    }


def build_wealth_lines(data, get_rule):
    summary = calculate_wealth_summary(data, get_rule)
    if not summary["coins"] and not summary["items"] and not summary["unpriced_items"] and not summary["weight"]:
        return []
    lines = [
        "## 财产",
        f"- 总货币：{format_money_summary(summary['coins'])}",
        f"- 总资产：{format_money_summary(summary['assets'])}",
    ]
    if summary["weight"]:
        lines.append(f"- 物品总重量：{summary['weight']:g} 磅")
    if summary["priced_items"]:
        lines.append("- 物品价值：")
        for _rule_id, name, count, price, subtotal in summary["priced_items"]:
            lines.append(f"  - {name} x{count}：{format_money_summary(subtotal)}（单价 {format_money_summary(price)}）")
    if summary["unpriced_items"]:
        lines.append("- 未计入资产的物品：")
        for rule_id, count, reason in summary["unpriced_items"]:
            lines.append(f"  - {rule_id} x{count}：{reason}")
    lines.append("")
    return lines


def build_combat_lines(data, get_rule, randint=None):
    class_summary = calculate_class_summary(data, get_rule, randint=randint or (lambda a, b: b))
    armor = calculate_armor_summary(data, get_rule)
    saves = calculate_save_summary(data, get_rule, randint=randint)
    attacks = calculate_weapon_attacks(data, get_rule, randint=randint)
    lines = ["## 战斗数值"]
    lines.append(f"- BAB：{class_summary['bab']}")
    save_text = []
    for key in ["fort", "ref", "will"]:
        item = saves[key]
        save_text.append(f"{SAVE_LABELS[key]} {item['total']}（基础 {item['base']}，属性 {item['ability']:+d}）")
    lines.append("- 豁免：" + "，".join(save_text))
    lines.append(
        f"- AC：{armor['ac']}（基础 10，敏捷 {armor['effective_dex']:+d}，护甲 {armor['armor']:+d}，盾牌 {armor['shield']:+d}）"
    )
    lines.append(f"- 接触 AC：{armor['touch_ac']}；措手不及 AC：{armor['flat_footed_ac']}")
    if armor["check_penalty"]:
        lines.append(f"- 防具检定减值：{armor['check_penalty']}")
    if attacks:
        lines.append("- 武器攻击：")
        for attack in attacks:
            ability_label = STAT_LABELS.get(attack["ability"], "属性")
            parts = [
                f"+{attack['total']}",
                f"BAB {attack['bab']}",
                f"{ability_label} {attack['ability_mod']:+d}",
            ]
            if attack["enhancement"]:
                parts.append(f"增强 {attack['enhancement']:+d}")
            suffix = "，".join(parts)
            details = []
            if attack["damage"]:
                details.append(f"伤害 {attack['damage']}")
            if attack["critical"]:
                details.append(f"重击 {attack['critical']}")
            if attack["range"]:
                details.append(f"射程 {attack['range']}")
            detail_text = "；" + "，".join(details) if details else ""
            lines.append(f"  - {attack['name']} x{attack['count']}：{suffix}{detail_text}")
    lines.append("")
    return lines


def build_dnd_stat_preview(data, get_rule):
    stats = data.get("stats", {})
    labels = dnd_stat_labels()
    if not stats:
        return []
    final_stats, adjustments, details, unresolved, race = dnd_final_stats(data, get_rule)
    lines = ["## 基础属性"]
    if race:
        lines.append(f"- 种族：{race.get('name', data.get('race', ''))}")
        lines.append(f"- 体型：{race_size(race)}；速度：{race_speed(race)} 尺")
        applied = [(label, value) for label, value, _raw in details]
        if not applied:
            applied = [(labels[key], value) for key, value in adjustments.items() if value]
        if applied:
            lines.append("- 种族属性调整：" + "，".join(f"{label} {value:+d}" for label, value in applied))
        if unresolved:
            lines.append("- 未自动应用的种族属性说明：" + "；".join(unresolved))
    for key, label in labels.items():
        value = parse_int(stats.get(key), 10)
        race_adjust = adjustments.get(key, 0)
        final_value = final_stats[key]
        mod = stat_modifier(final_value)
        if race_adjust:
            lines.append(f"- {label} {value} {race_adjust:+d} = {final_value}（调整值 {mod:+d}）")
        else:
            lines.append(f"- {label} {final_value}（调整值 {mod:+d}）")
    lines.append("")
    return lines


def calculate_class_summary(data, get_rule, randint=None):
    randint = randint or random.randint
    final_stats, _adjustments, _details, _unresolved, _race = dnd_final_stats(data, get_rule)
    con_mod = stat_modifier(final_stats.get("con", 10))
    int_mod = stat_modifier(final_stats.get("int", 10))
    total_bab = 0
    total_skill_points = 0
    save_totals = {"fort": 0, "ref": 0, "will": 0}
    hp_total = 0
    hp_parts = []
    class_skill_ids = set()
    class_entries = []
    missing = []
    for class_line in data.get("classes", []) or []:
        rule_id, level = parse_class_line(class_line)
        rule = get_rule(rule_id)
        if not rule:
            missing.append(rule_id or class_line)
            continue
        hit_die = class_hit_die(rule)
        skill_base = class_skill_points(rule)
        hp_rolls = [randint(1, hit_die) if hit_die else 0 for _ in range(level)]
        class_hp = sum(hp_rolls) + con_mod * level
        hp_total += class_hp
        hp_parts.append(f"{rule.get('name', rule_id)}：{' + '.join(str(x) for x in hp_rolls)} + 体质调整 {con_mod}x{level} = {class_hp}")
        total_bab += calculate_bab(class_bab_type(rule), level)
        total_skill_points += max(1, skill_base + int_mod) * level
        for save_key, save_type in class_save_progression(rule).items():
            save_totals[save_key] += calculate_save_value(save_type, level)
        class_skill_ids.update(class_skills(rule))
        class_entries.append((rule_id, rule.get("name", rule_id), level))
    return {
        "classes": class_entries,
        "missing": missing,
        "hp": hp_total,
        "hp_parts": hp_parts,
        "bab": total_bab,
        "saves": save_totals,
        "skill_points": total_skill_points,
        "class_skills": sorted(class_skill_ids),
    }


def build_dnd_class_calculation(data, get_rule, randint=None):
    summary = calculate_class_summary(data, get_rule, randint=randint)
    if not data.get("classes"):
        return []
    lines = ["## 自动计算"]
    if summary["hp_parts"]:
        lines.append("### 生命值")
        lines.extend(f"- {x}" for x in summary["hp_parts"])
    lines.append(f"- HP 合计：{summary['hp']}")
    lines.append(f"- BAB 合计：{summary['bab']}")
    lines.append(
        "- 豁免基础："
        f"强韧 {summary['saves']['fort']}，反射 {summary['saves']['ref']}，意志 {summary['saves']['will']}"
    )
    lines.append(f"- 技能点合计：{summary['skill_points']}")
    if summary["class_skills"]:
        lines.append("- 职业技能：" + "，".join(summary["class_skills"]))
    if summary["missing"]:
        lines.append("- 缺失职业引用：" + "，".join(summary["missing"]))
    lines.append("")
    return lines


def build_equipment_lines(data, get_rule):
    summary = calculate_wealth_summary(data, get_rule)
    lines = []
    if summary["weapons"]:
        lines.append("## 武器")
        for _rule_id, name, count, weapon in summary["weapons"]:
            parts = []
            if weapon.get("damage"):
                parts.append(f"伤害 {weapon.get('damage')}")
            if weapon.get("critical"):
                parts.append(f"重击 {weapon.get('critical')}")
            if weapon.get("range"):
                parts.append(f"射程 {weapon.get('range')}")
            suffix = "，".join(parts) if parts else "未填写武器参数"
            lines.append(f"- {name} x{count}：{suffix}")
        lines.append("")
    if summary["armors"]:
        lines.append("## 护甲")
        for _rule_id, name, count, armor in summary["armors"]:
            parts = []
            if "armorBonus" in armor:
                parts.append(f"护甲加值 +{armor.get('armorBonus')}")
            if armor.get("maxDex") not in ("", None):
                parts.append(f"最大敏捷 {armor.get('maxDex')}")
            if "checkPenalty" in armor:
                parts.append(f"防具检定减值 {armor.get('checkPenalty')}")
            suffix = "，".join(parts) if parts else "未填写护甲参数"
            lines.append(f"- {name} x{count}：{suffix}")
        lines.append("")
    return lines


def build_skill_lines(data, get_rule):
    skill_ids = data.get("skills", []) or []
    if not skill_ids:
        return []
    final_stats, _adjustments, _details, _unresolved, _race = dnd_final_stats(data, get_rule)
    class_summary = calculate_class_summary(data, get_rule, randint=lambda a, b: b)
    class_skill_ids = set(class_summary["class_skills"])
    armor_summary = calculate_armor_summary(data, get_rule)
    lines = ["## 技能"]
    for raw in skill_ids:
        rule_id, ranks = parse_count_line(raw)
        rule = get_rule(rule_id)
        if not rule:
            lines.append(f"- 缺失技能引用：{raw}")
            continue
        ability = skill_ability(rule)
        ability_mod = stat_modifier(final_stats.get(ability, 10)) if ability in STAT_LABELS else 0
        armor_penalty = armor_summary["check_penalty"] if skill_armor_check_penalty(rule) else 0
        armor_note = f"，防具检定减值 {armor_penalty:+d}" if armor_penalty else ""
        trained_note = "，需受训" if skill_trained_only(rule) else ""
        class_note = "职业技能" if rule_id in class_skill_ids else "跨职技能/未列入职业技能"
        total = ranks + ability_mod + armor_penalty
        ability_label = STAT_LABELS.get(ability, "未填写属性")
        lines.append(f"- {rule.get('name', rule_id)}：{ranks} 级 + {ability_label}调整 {ability_mod:+d} {armor_penalty:+d} = {total}（{class_note}{trained_note}{armor_note}）")
    lines.append("")
    return lines


def build_character_sheet(data, get_rule, randint=None):
    randint = randint or random.randint
    final_stats, _adjustments, _details, _unresolved, race = dnd_final_stats(data, get_rule)
    class_summary = calculate_class_summary(data, get_rule, randint=randint)
    save_summary = calculate_save_summary(data, get_rule, randint=lambda a, b: b)
    armor_summary = calculate_armor_summary(data, get_rule)
    lines = ["# DND 人物卡汇总", ""]
    if race:
        lines.append(f"- 种族：{race.get('name', data.get('race', ''))}")
    if class_summary["classes"]:
        class_text = " / ".join(f"{name} {level}" for _rule_id, name, level in class_summary["classes"])
        lines.append(f"- 职业：{class_text}")
    lines.append(f"- HP：{class_summary['hp']}")
    lines.append(f"- BAB：{class_summary['bab']}")
    lines.append(
        f"- 豁免：强韧 {save_summary['fort']['total']}，反射 {save_summary['ref']['total']}，意志 {save_summary['will']['total']}"
    )
    lines.append(f"- AC：{armor_summary['ac']}；接触 {armor_summary['touch_ac']}；措手不及 {armor_summary['flat_footed_ac']}")
    lines.append(f"- 技能点池：{class_summary['skill_points']}")
    lines.append("")
    lines.append("## 属性")
    for key, label in STAT_LABELS.items():
        value = final_stats.get(key, 10)
        lines.append(f"- {label} {value}（调整 {stat_modifier(value):+d}）")
    lines.append("")
    lines.extend(build_combat_lines(data, get_rule, randint=lambda a, b: b))
    lines.extend(build_wealth_lines(data, get_rule))
    lines.extend(build_equipment_lines(data, get_rule))
    lines.extend(build_skill_lines(data, get_rule))
    for key, label in [("feats", "专长"), ("spells", "魔法")]:
        values = [str(x) for x in data.get(key, []) if str(x).strip()]
        if values:
            lines.append(f"## {label}")
            for value in values:
                rule = get_rule(value)
                lines.append(f"- {rule.get('name', value) if rule else value}")
            lines.append("")
    return lines


def build_dnd_preview(data, get_rule):
    lines = build_character_sheet(data, get_rule)
    lines.append("## 引用明细")
    sections = [("race", "种族"), ("classes", "职业"), ("feats", "专长"), ("spells", "魔法"), ("items", "物品"), ("skills", "技能")]
    for key, label in sections:
        values = data.get(key, [])
        if isinstance(values, str):
            values = [values] if values else []
        if not values:
            continue
        lines.append(f"### {label}")
        for value in values:
            if key == "classes":
                rule_id, level = parse_class_line(value)
                rule = get_rule(rule_id)
                lines.append(f"- {rule.get('name', rule_id) if rule else rule_id} {level} 级（{rule_id}）")
            elif key in {"items", "skills"}:
                rule_id, count = parse_count_line(value)
                rule = get_rule(rule_id)
                suffix = f"x{count}" if key == "items" else f"{count} 级"
                lines.append(f"- {rule.get('name', rule_id) if rule else rule_id} {suffix}（{rule_id}）")
            else:
                rule = get_rule(value)
                lines.append(f"- {rule.get('name', value) if rule else value}（{value}）")
        lines.append("")
    return lines


def empty_3r_data():
    return {"race": "", "classes": [], "feats": [], "spells": [], "items": [], "skills": [], "wealth": 0, "hp": 0}


def build_3r_tasks(data, get_rule=None):
    tasks = ["# 3R 自动计算人物卡", ""]
    if get_rule:
        tasks.extend(build_character_sheet(data, get_rule))
    elif data.get("wealth"):
        tasks += [
            "## 财产",
            f"- 总货币：{format_money_summary(data.get('wealth', 0))}",
            f"- 总资产：{format_money_summary(data.get('wealth', 0))}",
            "",
        ]
    if len(tasks) == 2:
        tasks.append("尚未填写 3R 列表。")
    return tasks
