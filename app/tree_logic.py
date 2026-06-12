def effective_level(row, rows=None, row_by_id=None, seen=None):
    parent_id = row.get("parent", "")
    if not parent_id:
        return int(row.get("level", 1) or 1)
    row_by_id = row_by_id or {x["id"]: x for x in (rows or [])}
    parent = row_by_id.get(parent_id)
    if not parent:
        return int(row.get("level", 1) or 1)
    seen = seen or set()
    if row["id"] in seen:
        return int(row.get("level", 1) or 1)
    seen.add(row["id"])
    return effective_level(parent, row_by_id=row_by_id, seen=seen) + 1


def apply_category_prefix(rows, old_path, new_path):
    prefix = old_path + "/"
    for item in rows:
        category = item.get("category", "")
        if category == old_path:
            item["category"] = new_path
        elif category.startswith(prefix):
            item["category"] = new_path + category[len(old_path):]


def affected_by_category_prefix(rows, old_path):
    prefix = old_path + "/"
    return [
        item
        for item in rows
        if item.get("category", "") == old_path or item.get("category", "").startswith(prefix)
    ]


def is_descendant_or_self(rows, candidate_id, ancestor_id):
    if candidate_id == ancestor_id:
        return True
    rows_by_id = {x["id"]: x for x in rows}
    seen = set()
    current = rows_by_id.get(candidate_id)
    while current:
        parent_id = current.get("parent", "")
        if not parent_id:
            return False
        if parent_id == ancestor_id:
            return True
        if parent_id in seen:
            return False
        seen.add(parent_id)
        current = rows_by_id.get(parent_id)
    return False


def category_child_path(base, name):
    return f"{base}/{name}" if base else name


def category_sibling_path(base, name):
    parent = "/".join(base.split("/")[:-1])
    return f"{parent}/{name}" if parent else name
