def sort_order_value(item):
    try:
        return int(item.get("sortOrder", 1000000))
    except (TypeError, ValueError):
        return 1000000


def move_value(values, value, direction):
    if value not in values:
        return values
    index = values.index(value)
    target = index + direction
    if target < 0 or target >= len(values):
        return values
    values = list(values)
    values[index], values[target] = values[target], values[index]
    return values


def assign_item_orders(items):
    for index, item in enumerate(items):
        item["sortOrder"] = (index + 1) * 10
