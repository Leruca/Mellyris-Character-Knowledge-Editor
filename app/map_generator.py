# -*- coding: utf-8 -*-
import heapq
import random

from app.grid_map import default_grid_data, write_terrain


GENERATOR_TYPES = {
    "wilderness_road": "野外道路",
    "dungeon_rooms": "简单地牢",
    "cave": "洞穴",
}


def generate_grid_map(kind="wilderness_road", width=30, height=20, seed="", density="normal"):
    rng = random.Random(str(seed)) if str(seed).strip() else random.Random()
    width = clamp_int(width, 5, 200, 30)
    height = clamp_int(height, 5, 200, 20)
    if kind == "dungeon_rooms":
        return generate_dungeon_rooms(width, height, rng, density)
    if kind == "cave":
        return generate_cave(width, height, rng, density)
    return generate_wilderness_road(width, height, rng, density)


def generate_wilderness_road(width, height, rng, density="normal"):
    grid = default_grid_data(width, height, enabled=True)
    for y in range(height):
        for x in range(width):
            write_terrain(grid, x, y, "grass")
    add_scattered_hills(grid, rng, width, height, density)
    grid = add_water_patch(grid, rng, width, height, density)
    add_wilderness_road(grid, rng, width, height)
    add_scattered_forest(grid, rng, width, height, density)
    return grid


def generate_dungeon_rooms(width, height, rng, density="normal"):
    grid = default_grid_data(width, height, enabled=True)
    for y in range(height):
        for x in range(width):
            write_terrain(grid, x, y, "wall")
    room_count = density_value(density, 4, 7, 11)
    rooms = []
    for _ in range(room_count):
        room_w = rng.randint(4, max(4, min(10, width // 3)))
        room_h = rng.randint(4, max(4, min(8, height // 3)))
        x = rng.randint(1, max(1, width - room_w - 1))
        y = rng.randint(1, max(1, height - room_h - 1))
        rooms.append((x, y, room_w, room_h))
        for yy in range(y, y + room_h):
            for xx in range(x, x + room_w):
                write_terrain(grid, xx, yy, "plain")
    centers = [(x + w // 2, y + h // 2) for x, y, w, h in rooms]
    for (x1, y1), (x2, y2) in zip(centers, centers[1:]):
        for x in range(min(x1, x2), max(x1, x2) + 1):
            write_terrain(grid, x, y1, "road")
        for y in range(min(y1, y2), max(y1, y2) + 1):
            write_terrain(grid, x2, y, "road")
    for x, y, w, h in rooms[: max(1, len(rooms) // 3)]:
        write_terrain(grid, x + w // 2, y, "door")
    return grid


def generate_cave(width, height, rng, density="normal"):
    grid = default_grid_data(width, height, enabled=True)
    wall_chance = density_value(density, 0.40, 0.46, 0.53)
    cells = {}
    for y in range(height):
        for x in range(width):
            if x in {0, width - 1} or y in {0, height - 1} or rng.random() < wall_chance:
                cells[(x, y)] = "wall"
            else:
                cells[(x, y)] = "plain"
    for _ in range(4):
        next_cells = {}
        for y in range(height):
            for x in range(width):
                walls = count_neighbor_walls(cells, x, y)
                next_cells[(x, y)] = "wall" if walls >= 5 else "plain"
        cells = next_cells
    for (x, y), terrain in cells.items():
        if terrain == "wall":
            write_terrain(grid, x, y, "wall")
    for _ in range(max(1, width * height // 80)):
        x = rng.randrange(1, width - 1)
        y = rng.randrange(1, height - 1)
        if rng.random() < 0.45:
            write_terrain(grid, x, y, "water")
        else:
            write_terrain(grid, x, y, "difficult")
    return grid


def add_water_patch(grid, rng, width, height, density):
    patches = density_value(density, 1, 2, 3)
    for _ in range(patches):
        cx = rng.randrange(width)
        cy = rng.randrange(height)
        radius_x = rng.randint(3, max(3, min(width, height) // 5))
        radius_y = rng.randint(2, max(2, min(width, height) // 8))
        wobble = rng.uniform(0.65, 0.95)
        for y in range(cy - radius_x - 1, cy + radius_x + 2):
            for x in range(cx - radius_x - 1, cx + radius_x + 2):
                if not (0 <= x < width and 0 <= y < height):
                    continue
                if grid["terrain"].get(f"{x},{y}") == "road":
                    continue
                dx = (x - cx) / max(1, radius_x)
                dy = (y - cy) / max(1, radius_y)
                edge_noise = rng.uniform(-0.28, 0.28)
                shore_noise = rng.random() < 0.18
                if dx * dx + dy * dy <= wobble + edge_noise or shore_noise and abs(dx) + abs(dy) < 1.35:
                    write_terrain(grid, x, y, "water")
    return grid


def add_scattered_hills(grid, rng, width, height, density):
    chance = density_value(density, 0.025, 0.045, 0.075)
    for y in range(height):
        for x in range(width):
            if rng.random() < chance:
                write_terrain(grid, x, y, "hill")


def add_wilderness_road(grid, rng, width, height):
    start = (0, rng.randrange(max(1, height // 4), max(2, height * 3 // 4)))
    goal = (width - 1, rng.randrange(max(1, height // 4), max(2, height * 3 // 4)))
    waypoints = [start]
    waypoint_count = max(1, min(5, width // 35))
    for index in range(1, waypoint_count + 1):
        x = max(1, min(width - 2, round(width * index / (waypoint_count + 1) + rng.randint(-width // 12, width // 12))))
        y = rng.randrange(max(1, height // 5), max(2, height * 4 // 5))
        waypoints.append((x, y))
    waypoints.append(goal)
    path = []
    for current, target in zip(waypoints, waypoints[1:]):
        segment = find_road_path(grid, width, height, current, target)
        if not segment:
            path = []
            break
        if path:
            segment = segment[1:]
        path.extend(segment)
    if not path:
        path = [(x, start[1]) for x in range(width)]
    for x, y in path:
        for dy in (-1, 0, 1):
            yy = y + dy
            if 0 <= yy < height and grid["terrain"].get(f"{x},{yy}") != "water":
                write_terrain(grid, x, yy, "road")


def find_road_path(grid, width, height, start, goal):
    pending = [(0, start)]
    came_from = {}
    best_cost = {start: 0}
    while pending:
        _priority, current = heapq.heappop(pending)
        if current == goal:
            break
        x, y = current
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if not (0 <= nx < width and 0 <= ny < height):
                continue
            terrain = grid["terrain"].get(f"{nx},{ny}", "plain")
            if terrain == "water":
                continue
            cost = best_cost[current] + road_step_cost(terrain) + abs(ny - goal[1]) * 0.02
            neighbor = (nx, ny)
            if cost >= best_cost.get(neighbor, float("inf")):
                continue
            best_cost[neighbor] = cost
            came_from[neighbor] = current
            priority = cost + abs(goal[0] - nx) + abs(goal[1] - ny)
            heapq.heappush(pending, (priority, neighbor))
    if goal not in came_from and goal != start:
        return []
    path = [goal]
    while path[-1] != start:
        path.append(came_from[path[-1]])
    path.reverse()
    return path


def road_step_cost(terrain):
    if terrain == "hill":
        return 8
    if terrain == "forest":
        return 4
    return 1


def add_scattered_forest(grid, rng, width, height, density):
    chance = density_value(density, 0.035, 0.065, 0.105)
    for y in range(height):
        for x in range(width):
            if grid["terrain"].get(f"{x},{y}") != "grass":
                continue
            if rng.random() < chance:
                write_terrain(grid, x, y, "forest")


def count_neighbor_walls(cells, x, y):
    count = 0
    for yy in range(y - 1, y + 2):
        for xx in range(x - 1, x + 2):
            if xx == x and yy == y:
                continue
            if cells.get((xx, yy), "wall") == "wall":
                count += 1
    return count


def density_value(density, sparse, normal, dense):
    if density == "sparse":
        return sparse
    if density == "dense":
        return dense
    return normal


def clamp_int(value, minimum, maximum, default):
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        number = default
    return max(minimum, min(maximum, number))
