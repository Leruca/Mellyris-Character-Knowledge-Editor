# -*- coding: utf-8 -*-
from dataclasses import dataclass, field

from app.constants import RULE_TYPES
from app.dnd_rules import rule_structure_problems
from app.grid_map import TERRAIN_TYPES, normalize_grid_data


@dataclass
class ValidationResult:
    problems: list[str] = field(default_factory=list)
    changes: list[str] = field(default_factory=list)
    changed_ids: set[str] = field(default_factory=set)
    warnings: list[str] = field(default_factory=list)


def parse_int(value, fallback=1):
    try:
        return int(value)
    except (TypeError, ValueError):
        return fallback


def validate_workspace(data, parse_int_func=parse_int, rules_data=None):
    rules_data = rules_data or {}
    entry_by_id = {x["id"]: x for x in data.get("entries", []) if x.get("id")}
    character_by_id = {x["id"]: x for x in data.get("characters", []) if x.get("id")}
    map_by_id = {x["id"]: x for x in data.get("maps", []) if x.get("id")}
    all_ids = set(entry_by_id) | set(character_by_id) | set(map_by_id)
    result = ValidationResult()

    def mark_changed(item_id, message):
        result.changed_ids.add(item_id)
        result.changes.append(message)

    def append_unique_list(item, key, value, message):
        values = item.setdefault(key, [])
        if not isinstance(values, list):
            values = [str(values)] if values else []
            item[key] = values
        if value not in values:
            values.append(value)
            mark_changed(item["id"], message)

    def normalize_entry_level(entry, visiting=None):
        visiting = visiting or set()
        entry_id = entry["id"]
        parent_id = entry.get("parent", "")
        if not parent_id:
            expected_level = 1
        elif parent_id not in entry_by_id:
            result.problems.append(f"知识 {entry_id} 的 parent 缺失：{parent_id}")
            expected_level = 1
        elif entry_id in visiting:
            old_parent = entry.get("parent", "")
            old_category = entry.get("category", "")
            entry["parent"] = ""
            entry["category"] = "其他知识"
            expected_level = 1
            mark_changed(entry_id, f"知识 {entry_id} 清除循环 parent：{old_parent}，分类 {old_category} -> 其他知识")
        else:
            visiting.add(entry_id)
            expected_level = normalize_entry_level(entry_by_id[parent_id], visiting) + 1
            visiting.remove(entry_id)
        old_level = parse_int_func(entry.get("level", 1), 1)
        if old_level != expected_level:
            entry["level"] = expected_level
            mark_changed(entry_id, f"知识 {entry_id} 层级：L{old_level} -> L{expected_level}")
        return expected_level

    def normalize_map_level(item, visiting=None):
        visiting = visiting or set()
        item_id = item["id"]
        if item.get("category"):
            old_category = item.get("category", "")
            item["category"] = ""
            mark_changed(item_id, f"地图 {item_id} 清除分类路径：{old_category}")
        parent_id = item.get("parent", "")
        if not parent_id:
            expected_level = 1
        elif parent_id not in map_by_id:
            result.problems.append(f"地图 {item_id} 的 parent 缺失：{parent_id}")
            expected_level = 1
        elif item_id in visiting:
            old_parent = item.get("parent", "")
            item["parent"] = ""
            item["category"] = ""
            expected_level = 1
            mark_changed(item_id, f"地图 {item_id} 清除循环 parent：{old_parent}，挂载为顶级地图")
        else:
            visiting.add(item_id)
            expected_level = normalize_map_level(map_by_id[parent_id], visiting) + 1
            visiting.remove(item_id)
        old_level = parse_int_func(item.get("level", 1), 1)
        if old_level != expected_level:
            item["level"] = expected_level
            mark_changed(item_id, f"地图 {item_id} 层级：M{old_level} -> M{expected_level}")
        return expected_level

    for entry in data.get("entries", []):
        normalize_entry_level(entry)
        for related_id in entry.get("related", []):
            if related_id not in all_ids:
                result.problems.append(f"知识 {entry['id']} 的 related 缺失：{related_id}")
    for item in data.get("maps", []):
        normalize_map_level(item)
        validate_grid_data(item, result)
        for related_id in item.get("relatedCharacters", []):
            if related_id not in character_by_id:
                result.problems.append(f"地图 {item['id']} 的 relatedCharacters 缺失：{related_id}")
            else:
                character = character_by_id[related_id]
                if character.get("location") != item["id"]:
                    character["location"] = item["id"]
                    mark_changed(related_id, f"角色 {related_id} 所在位置补充地图：{item['id']}")
    for character in data.get("characters", []):
        parent = character.get("parent", "")
        if parent:
            character.pop("parent", None)
            mark_changed(character["id"], f"角色 {character['id']} 清除父条目：{parent}")
        location_id = character.get("location", "")
        if location_id:
            if location_id in map_by_id:
                append_unique_list(
                    map_by_id[location_id],
                    "relatedCharacters",
                    character["id"],
                    f"地图 {location_id} relatedCharacters 补充角色：{character['id']}",
                )
            else:
                result.problems.append(f"角色 {character['id']} 的 location 缺失：{location_id}")
        for knowledge_id in character.get("knows", []):
            if knowledge_id in entry_by_id:
                append_unique_list(
                    entry_by_id[knowledge_id],
                    "related",
                    character["id"],
                    f"知识 {knowledge_id} related 补充角色：{character['id']}（知道）",
                )
            else:
                result.problems.append(f"角色 {character['id']} 的 knows 缺失：{knowledge_id}")
        for knowledge_id in character.get("unknown", []):
            if knowledge_id in entry_by_id:
                append_unique_list(
                    entry_by_id[knowledge_id],
                    "related",
                    character["id"],
                    f"知识 {knowledge_id} related 补充角色：{character['id']}（不知道）",
                )
            else:
                result.problems.append(f"角色 {character['id']} 的 unknown 缺失：{knowledge_id}")
    validate_rule_structure(rules_data, result, as_warnings=True)
    return result


def validate_rule_structure(rules_data, result, as_warnings=False):
    target = result.warnings if as_warnings else result.problems
    for rule in rules_data.get("rules", []):
        rule_id = rule.get("id", "<missing id>")
        rule_type = rule.get("type", "")
        if rule_type not in RULE_TYPES:
            target.append(f"规则 {rule_id} 的 type 不受支持：{rule_type}")
            continue
        if "rules" in rule and not isinstance(rule.get("rules"), dict):
            target.append(f"规则 {rule_id} 的 rules 字段必须是 JSON 对象")
            continue
        for problem in rule_structure_problems(rule_type, rule):
            target.append(f"规则 {rule_id} 结构缺口：{problem}")


def validate_workspace_for_save(data, rules_data=None):
    rules_data = rules_data or {}
    entry_by_id = {x.get("id"): x for x in data.get("entries", []) if x.get("id")}
    character_by_id = {x.get("id"): x for x in data.get("characters", []) if x.get("id")}
    map_by_id = {x.get("id"): x for x in data.get("maps", []) if x.get("id")}
    rule_by_id = {x.get("id"): x for x in rules_data.get("rules", []) if x.get("id")}
    all_ids = set(entry_by_id) | set(character_by_id) | set(map_by_id) | set(rule_by_id)
    result = ValidationResult()

    def missing(owner, field, ref_id):
        if ref_id:
            result.problems.append(f"{owner} 的 {field} 引用了不存在的 ID：{ref_id}")

    def type_problem(owner, field, ref_id, expected, actual):
        result.problems.append(f"{owner} 的 {field} 引用了类型不匹配的规则 ID：{ref_id}，需要 {expected}，实际 {actual}")

    for rule in rules_data.get("rules", []):
        rule_id = rule.get("id", "<missing id>")
        rule_type = rule.get("type", "")
        if rule_type not in RULE_TYPES:
            result.problems.append(f"规则 {rule_id} 的 type 不受支持：{rule_type}")
        if "rules" in rule and not isinstance(rule.get("rules"), dict):
            result.problems.append(f"规则 {rule_id} 的 rules 字段必须是 JSON 对象")

    for entry in data.get("entries", []):
        entry_id = entry.get("id", "<missing id>")
        parent_id = entry.get("parent", "")
        if parent_id and parent_id not in entry_by_id:
            missing(f"知识条目 {entry_id}", "parent", parent_id)
        for related_id in entry.get("related", []):
            if related_id not in all_ids:
                missing(f"知识条目 {entry_id}", "related", related_id)

    for item in data.get("maps", []):
        map_id = item.get("id", "<missing id>")
        parent_id = item.get("parent", "")
        if parent_id and parent_id not in map_by_id:
            missing(f"地图 {map_id}", "parent", parent_id)
        for related_id in item.get("relatedCharacters", []):
            if related_id not in character_by_id:
                missing(f"地图 {map_id}", "relatedCharacters", related_id)
        validate_grid_data(item, result)

    expected_rule_types = {"classes": "classes", "feats": "feats", "spells": "spells", "items": "items", "skills": "skills"}
    for character in data.get("characters", []):
        character_id = character.get("id", "<missing id>")
        location_id = character.get("location", "")
        if location_id and location_id not in map_by_id:
            missing(f"角色 {character_id}", "location", location_id)
        for knowledge_id in character.get("knows", []):
            if knowledge_id not in entry_by_id:
                missing(f"角色 {character_id}", "knows", knowledge_id)
        for knowledge_id in character.get("unknown", []):
            if knowledge_id not in entry_by_id:
                missing(f"角色 {character_id}", "unknown", knowledge_id)
        dnd = character.get("dnd3r", {})
        race_id = dnd.get("race", "")
        if race_id and race_id not in rule_by_id:
            missing(f"角色 {character_id}", "dnd3r.race", race_id)
        elif race_id and rule_by_id[race_id].get("type") != "races":
            type_problem(f"角色 {character_id}", "dnd3r.race", race_id, "races", rule_by_id[race_id].get("type"))
        for field, expected_type in expected_rule_types.items():
            for raw_value in dnd.get(field, []):
                ref_id = str(raw_value).split()[0] if raw_value else ""
                if ref_id and ref_id not in rule_by_id:
                    missing(f"角色 {character_id}", f"dnd3r.{field}", ref_id)
                elif ref_id and rule_by_id[ref_id].get("type") != expected_type:
                    type_problem(f"角色 {character_id}", f"dnd3r.{field}", ref_id, expected_type, rule_by_id[ref_id].get("type"))
    return result


def validate_grid_data(map_item, result):
    if "grid" not in map_item:
        return
    raw_grid = map_item.get("grid")
    if isinstance(raw_grid, dict) and isinstance(raw_grid.get("terrain"), dict):
        for key, terrain in raw_grid.get("terrain", {}).items():
            if terrain not in TERRAIN_TYPES:
                result.problems.append(f"地图 {map_item.get('id', '<missing id>')} 的地形类型无效：{key}={terrain}")
    normalized = normalize_grid_data(map_item.get("grid"))
    grid = map_item.get("grid")
    if grid != normalized:
        map_item["grid"] = normalized
        if map_item.get("id"):
            result.changed_ids.add(map_item["id"])
            result.changes.append(f"地图 {map_item['id']} 格子地图数据已规范化")


def build_save_validation_report(result):
    shown_problems = result.problems[:30]
    omitted = max(0, len(result.problems) - len(shown_problems))
    report = ["保存已取消。请先修正以下引用或规则结构问题：", ""]
    report.extend(f"- {x}" for x in shown_problems)
    if omitted:
        report.append(f"... 省略 {omitted} 条问题")
    return "保存前校验失败", "\n".join(report)


def build_validation_report(result, saved_files):
    shown_changes = result.changes[:20]
    omitted_changes = max(0, len(result.changes) - len(shown_changes))
    shown_problems = result.problems[:20]
    omitted_problems = max(0, len(result.problems) - len(shown_problems))
    shown_warnings = result.warnings[:30]
    omitted_warnings = max(0, len(result.warnings) - len(shown_warnings))
    report = []
    if shown_changes:
        report.append("已自动修正：")
        report.extend(f"- {x}" for x in shown_changes)
        if omitted_changes:
            report.append(f"... 省略 {omitted_changes} 条修正")
    else:
        report.append("没有需要自动修正的内容。")
    if shown_problems:
        report.append("")
        report.append("仍需手动处理：")
        report.extend(f"- {x}" for x in shown_problems)
        if omitted_problems:
            report.append(f"... 省略 {omitted_problems} 条问题")
    if shown_warnings:
        report.append("")
        report.append("规则结构提示：")
        report.extend(f"- {x}" for x in shown_warnings)
        if omitted_warnings:
            report.append(f"... 省略 {omitted_warnings} 条提示")
    report.append("")
    report.append(f"修改条目数：{len(result.changed_ids)}")
    report.append(f"修改文件数：{len(saved_files)}")
    if result.problems:
        title = "整体验证完成：仍有问题"
    elif result.warnings:
        title = "整体验证完成：有规则结构提示"
    else:
        title = "整体验证完成"
    return title, "\n".join(report)
