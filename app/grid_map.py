# -*- coding: utf-8 -*-

DEFAULT_GRID_WIDTH = 20
DEFAULT_GRID_HEIGHT = 15
DEFAULT_CELL_SIZE = 32
MIN_ZOOM = 0.4
MAX_ZOOM = 3.0

TERRAIN_TYPES = {
    "plain": {"label": "普通", "color": "#F7F7F7", "moveCost": 1},
    "road": {"label": "道路", "color": "#D6D3D1", "moveCost": 1},
    "grass": {"label": "草地", "color": "#BBF7D0", "moveCost": 1},
    "forest": {"label": "树林", "color": "#86EFAC", "moveCost": 2},
    "hill": {"label": "丘陵", "color": "#D9B48F", "moveCost": 2},
    "sand": {"label": "沙地", "color": "#FDE68A", "moveCost": 2},
    "snow": {"label": "雪地", "color": "#E0F2FE", "moveCost": 2},
    "wall": {"label": "墙", "color": "#4B5563", "moveCost": None},
    "difficult": {"label": "困难", "color": "#FDE68A", "moveCost": 2},
    "water": {"label": "水", "color": "#93C5FD", "moveCost": 2},
    "deep_water": {"label": "深水", "color": "#2563EB", "moveCost": None},
    "cover": {"label": "掩体", "color": "#A7F3D0", "moveCost": 1},
    "door": {"label": "门", "color": "#92400E", "moveCost": 1},
    "stairs": {"label": "楼梯", "color": "#C4B5FD", "moveCost": 1},
    "trap": {"label": "陷阱", "color": "#FCA5A5", "moveCost": 1},
}


def default_grid_data(width=DEFAULT_GRID_WIDTH, height=DEFAULT_GRID_HEIGHT, enabled=False):
    return {
        "enabled": enabled,
        "width": width,
        "height": height,
        "cellSize": DEFAULT_CELL_SIZE,
        "terrain": {},
        "tokens": [],
    }


def normalize_grid_data(value):
    if not isinstance(value, dict):
        return default_grid_data()
    grid = default_grid_data()
    for key in grid:
        if key in value:
            grid[key] = value[key]
    grid["enabled"] = bool(grid.get("enabled", True))
    grid["width"] = clamp_int(grid.get("width"), 1, 200, DEFAULT_GRID_WIDTH)
    grid["height"] = clamp_int(grid.get("height"), 1, 200, DEFAULT_GRID_HEIGHT)
    grid["cellSize"] = clamp_int(grid.get("cellSize"), 8, 128, DEFAULT_CELL_SIZE)
    terrain = {}
    if isinstance(grid.get("terrain"), dict):
        for key, terrain_type in grid["terrain"].items():
            if terrain_type in TERRAIN_TYPES:
                terrain[str(key)] = terrain_type
    grid["terrain"] = terrain
    tokens = []
    if isinstance(grid.get("tokens"), list):
        for token in grid["tokens"]:
            normalized = normalize_token(token)
            if normalized:
                tokens.append(normalized)
    grid["tokens"] = tokens
    return grid


def normalize_token(value):
    if not isinstance(value, dict):
        return None
    token_id = str(value.get("id", "") or value.get("characterId", "")).strip()
    if not token_id:
        return None
    return {
        "id": token_id,
        "name": str(value.get("name", token_id) or token_id),
        "x": clamp_int(value.get("x"), 0, 199, 0),
        "y": clamp_int(value.get("y"), 0, 199, 0),
        "kind": str(value.get("kind", "character") or "character"),
    }


def clamp_int(value, minimum, maximum, default):
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        number = default
    return max(minimum, min(maximum, number))


def cell_key(x, y):
    return f"{int(x)},{int(y)}"


def split_cell_key(key):
    try:
        raw_x, raw_y = str(key).split(",", 1)
        return int(raw_x), int(raw_y)
    except (TypeError, ValueError):
        return None


def set_terrain(grid, x, y, terrain_type):
    grid = normalize_grid_data(grid)
    if not in_bounds(grid, x, y):
        return grid
    write_terrain(grid, x, y, terrain_type)
    return grid


def set_terrain_brush(grid, center_x, center_y, terrain_type, brush_size=1):
    grid = normalize_grid_data(grid)
    brush_size = clamp_int(brush_size, 1, 25, 1)
    radius_before = (brush_size - 1) // 2
    radius_after = brush_size // 2
    for y in range(int(center_y) - radius_before, int(center_y) + radius_after + 1):
        for x in range(int(center_x) - radius_before, int(center_x) + radius_after + 1):
            if in_bounds(grid, x, y):
                write_terrain(grid, x, y, terrain_type)
    return grid


def fill_terrain(grid, start_x, start_y, terrain_type):
    grid = normalize_grid_data(grid)
    if not in_bounds(grid, start_x, start_y):
        return grid
    source = terrain_at(grid, start_x, start_y)
    if source == terrain_type:
        return grid
    pending = [(int(start_x), int(start_y))]
    seen = set()
    while pending:
        x, y = pending.pop()
        key = (x, y)
        if key in seen or not in_bounds(grid, x, y):
            continue
        seen.add(key)
        if terrain_at(grid, x, y) != source:
            continue
        write_terrain(grid, x, y, terrain_type)
        pending.extend([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)])
    return grid


def resize_grid_data(grid, width, height):
    resized = normalize_grid_data(grid)
    resized["width"] = width
    resized["height"] = height
    resized = normalize_grid_data(resized)
    resized["terrain"] = {
        key: value
        for key, value in resized["terrain"].items()
        if (coords := split_cell_key(key)) and coords[0] < resized["width"] and coords[1] < resized["height"]
    }
    resized["tokens"] = [
        token for token in resized["tokens"] if in_bounds(resized, token.get("x", 0), token.get("y", 0))
    ]
    return resized


def terrain_at(grid, x, y):
    grid = normalize_grid_data(grid)
    return grid["terrain"].get(cell_key(x, y), "plain")


def in_bounds(grid, x, y):
    return 0 <= int(x) < int(grid.get("width", 0)) and 0 <= int(y) < int(grid.get("height", 0))


def write_terrain(grid, x, y, terrain_type):
    key = cell_key(x, y)
    if terrain_type == "plain":
        grid["terrain"].pop(key, None)
    elif terrain_type in TERRAIN_TYPES:
        grid["terrain"][key] = terrain_type
