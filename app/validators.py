from dataclasses import dataclass, field


@dataclass
class ValidationResult:
    problems: list[str] = field(default_factory=list)
    changes: list[str] = field(default_factory=list)
    changed_ids: set[str] = field(default_factory=set)


def parse_int(value, fallback=1):
    try:
        return int(value)
    except (TypeError, ValueError):
        return fallback


def validate_workspace(data, parse_int_func=parse_int):
    entry_by_id = {x["id"]: x for x in data.get("entries", [])}
    character_by_id = {x["id"]: x for x in data.get("characters", [])}
    map_by_id = {x["id"]: x for x in data.get("maps", [])}
    entry_ids = set(entry_by_id)
    character_ids = set(character_by_id)
    map_ids = set(map_by_id)
    all_ids = entry_ids | character_ids | map_ids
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
        for related_id in item.get("relatedCharacters", []):
            if related_id not in character_ids:
                result.problems.append(f"地图 {item['id']} 的 relatedCharacters 缺失：{related_id}")
    for character in data.get("characters", []):
        parent = character.get("parent", "")
        if parent:
            character.pop("parent", None)
            mark_changed(character["id"], f"角色 {character['id']} 清除父条目：{parent}")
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
    return result


def build_validation_report(result, saved_files):
    shown_changes = result.changes[:20]
    omitted_changes = max(0, len(result.changes) - len(shown_changes))
    shown_problems = result.problems[:20]
    omitted_problems = max(0, len(result.problems) - len(shown_problems))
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
    report.append("")
    report.append(f"修改条目数：{len(result.changed_ids)}")
    report.append(f"修改文件数：{len(saved_files)}")
    title = "整体校验完成" if not result.problems else "整体校验完成：仍有问题"
    return title, "\n".join(report)
