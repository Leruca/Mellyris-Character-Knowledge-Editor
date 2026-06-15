from app.constants import RULE_TYPES
from app.dnd_rules import rule_json_template
from app.text_utils import slugify


def get_rule(rules_data, rule_id):
    return next((x for x in rules_data.get("rules", []) if x.get("id") == rule_id), None)


def default_rule_category(rule_type):
    return f"3R/{RULE_TYPES[rule_type]['label']}"


def normalize_rule_form_data(rule_type, data):
    data = dict(data)
    data["type"] = rule_type
    data["id"] = data.get("id") or f"rule.{rule_type}.{slugify(data.get('name', 'new'))}"
    data["name"] = data.get("name") or data["id"]
    data["category"] = data.get("category") or default_rule_category(rule_type)
    if not isinstance(data.get("rules"), dict):
        data["rules"] = {}
    return data


def next_rule_id(rules_data, rule_type, base=None):
    base = base or f"rule.{rule_type}.new"
    rule_id = base
    index = 1
    while get_rule(rules_data, rule_id):
        index += 1
        rule_id = f"{base}_{index}"
    return rule_id


def create_rule_item(rules_data, rule_type, category=None, name="新条目"):
    rule_id = next_rule_id(rules_data, rule_type)
    rule = {
        "id": rule_id,
        "type": rule_type,
        "name": name,
        "category": category or default_rule_category(rule_type),
        "source": "",
        "rules": rule_json_template(rule_type),
    }
    for key, _label, _kind in RULE_TYPES[rule_type]["fields"]:
        if key != "rules":
            rule.setdefault(key, "")
    rules_data.setdefault("rules", []).append(rule)
    return rule


def replace_rule_category_prefix(rules, old_path, new_path):
    prefix = old_path + "/"
    changed = False
    for rule in rules:
        category = rule.get("category", "")
        if category == old_path:
            rule["category"] = new_path
            changed = True
        elif category.startswith(prefix):
            rule["category"] = new_path + category[len(old_path):]
            changed = True
    return changed


def rules_for_type(rules_data, rule_type):
    return [x for x in rules_data.get("rules", []) if x.get("type") == rule_type]
