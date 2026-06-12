from app.constants import RULE_TYPES
from app.text_utils import common_prefix


def lookup_item(data, rules_data, item_id):
    return (
        next((x for x in data.get("entries", []) if x.get("id") == item_id), None)
        or next((x for x in data.get("characters", []) if x.get("id") == item_id), None)
        or next((x for x in data.get("maps", []) if x.get("id") == item_id), None)
        or next((x for x in rules_data.get("rules", []) if x.get("id") == item_id), None)
    )


def preview_text(item_id, item):
    if item_id.startswith("knowledge."):
        content = item.get("content", "")
        return f"{item.get('title', item_id)}\n{item.get('category', '未分类')} / L{item.get('level', 1)}\n\n{content[:500]}"
    if item_id.startswith("map."):
        parent = item.get("parent") or "顶级地图"
        return f"{item.get('name', item_id)}\n{parent} / M{item.get('level', 1)}\n\n{item.get('description', '')[:500]}"
    if item_id.startswith("rule."):
        rule_type = item.get("type", "")
        label = RULE_TYPES.get(rule_type, {}).get("label", rule_type)
        return f"{item.get('name', item_id)}\n{label} / {item.get('category', '')}\n\n{item.get('description', item.get('benefit', ''))[:500]}"
    preview_parts = [
        item.get("age", ""),
        item.get("gender", ""),
        item.get("species", ""),
        item.get("bodyDescription", ""),
        item.get("clothingDescription", ""),
        item.get("personalityDescription", ""),
        item.get("description", ""),
    ]
    description = "\n".join(x for x in preview_parts if x)
    return f"{item.get('name', item_id)}\n{item.get('category', '未分类')} / R{item.get('level', 1)}\n\n{description[:500]}"


def reference_replacement(ids, token):
    candidates = [x for x in ids if x.startswith(token)]
    if not candidates:
        return "", candidates
    replacement = candidates[0] if len(candidates) == 1 else common_prefix(candidates)
    return replacement, candidates
