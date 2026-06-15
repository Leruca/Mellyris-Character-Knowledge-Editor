import time
import unittest

from app.grid_map import default_grid_data, terrain_at, write_terrain
from app.map_generator import add_water_patch, add_wilderness_road, generate_grid_map


class FixedWaterRng:
    def randrange(self, *_args):
        return 5

    def randint(self, start, _stop):
        return start

    def uniform(self, _start, _stop):
        return 0.8

    def random(self):
        return 1.0


class FixedRoadRng:
    def randrange(self, *_args):
        return 5

    def randint(self, start, _stop):
        return start


class MapGeneratorTest(unittest.TestCase):
    def test_wilderness_road_is_reproducible(self):
        one = generate_grid_map("wilderness_road", 20, 12, seed="abc")
        two = generate_grid_map("wilderness_road", 20, 12, seed="abc")

        self.assertEqual(one, two)
        self.assertTrue(one["enabled"])
        self.assertEqual(one["width"], 20)
        self.assertEqual(one["height"], 12)
        self.assertIn("road", one["terrain"].values())

    def test_dungeon_has_walls_and_walkable_cells(self):
        grid = generate_grid_map("dungeon_rooms", 30, 20, seed="dungeon")

        values = set(grid["terrain"].values())
        self.assertIn("wall", values)
        self.assertTrue(any(terrain_at(grid, x, y) in {"plain", "road", "door"} for x in range(grid["width"]) for y in range(grid["height"])))

    def test_cave_has_walls(self):
        grid = generate_grid_map("cave", 24, 18, seed="cave")

        self.assertIn("wall", set(grid["terrain"].values()))

    def test_large_map_generates_quickly(self):
        start = time.perf_counter()
        grid = generate_grid_map("wilderness_road", 200, 150, seed="large")
        elapsed = time.perf_counter() - start

        self.assertEqual(grid["width"], 200)
        self.assertEqual(grid["height"], 150)
        self.assertLess(elapsed, 1.0)

    def test_water_patch_does_not_overwrite_road(self):
        grid = default_grid_data(12, 12, enabled=True)
        write_terrain(grid, 5, 5, "road")

        grid = add_water_patch(grid, FixedWaterRng(), 12, 12, "sparse")

        self.assertEqual(terrain_at(grid, 5, 5), "road")
        self.assertIn("water", set(grid["terrain"].values()))

    def test_wilderness_road_uses_gap_in_water_barrier(self):
        grid = default_grid_data(12, 12, enabled=True)
        for y in range(12):
            if y != 2:
                write_terrain(grid, 6, y, "water")

        add_wilderness_road(grid, FixedRoadRng(), 12, 12)

        self.assertEqual(terrain_at(grid, 6, 2), "road")
        for y in range(12):
            if y != 2:
                self.assertEqual(terrain_at(grid, 6, y), "water")

    def test_wilderness_road_has_vertical_variation(self):
        grid = generate_grid_map("wilderness_road", 100, 60, seed="curved-road", density="normal")
        road_rows = {
            y
            for key, terrain in grid["terrain"].items()
            if terrain == "road"
            for _x, y in [tuple(map(int, key.split(",")))]
        }

        self.assertGreater(len(road_rows), 6)


if __name__ == "__main__":
    unittest.main()
