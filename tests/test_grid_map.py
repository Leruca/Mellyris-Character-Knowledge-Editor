import unittest

from app.grid_map import TERRAIN_TYPES, default_grid_data, fill_terrain, normalize_grid_data, resize_grid_data, set_terrain, set_terrain_brush, terrain_at
from app.validators import validate_workspace_for_save


class GridMapTest(unittest.TestCase):
    def test_normalize_grid_data_keeps_small_schema(self):
        grid = normalize_grid_data(
            {
                "width": "30",
                "height": "20",
                "cellSize": "40",
                "terrain": {"1,2": "wall", "2,2": "road", "3,4": "invalid"},
                "tokens": [{"id": "character.a", "x": "2", "y": "3"}],
                "unused": "ignored",
            }
        )

        self.assertFalse(default_grid_data()["enabled"])
        self.assertFalse(grid["enabled"])
        self.assertTrue(normalize_grid_data({"enabled": True})["enabled"])
        self.assertEqual(grid["width"], 30)
        self.assertEqual(grid["height"], 20)
        self.assertEqual(grid["cellSize"], 40)
        self.assertIn("road", TERRAIN_TYPES)
        self.assertEqual(grid["terrain"], {"1,2": "wall", "2,2": "road"})
        self.assertEqual(grid["tokens"][0]["id"], "character.a")
        self.assertNotIn("unused", grid)

    def test_set_terrain_removes_plain_cells(self):
        grid = default_grid_data(width=5, height=5)

        grid = set_terrain(grid, 1, 1, "wall")
        self.assertEqual(terrain_at(grid, 1, 1), "wall")

        grid = set_terrain(grid, 1, 1, "plain")
        self.assertEqual(terrain_at(grid, 1, 1), "plain")
        self.assertEqual(grid["terrain"], {})

    def test_set_terrain_brush_paints_square_area(self):
        grid = default_grid_data(width=5, height=5)

        grid = set_terrain_brush(grid, 2, 2, "water", 3)

        self.assertEqual(terrain_at(grid, 1, 1), "water")
        self.assertEqual(terrain_at(grid, 2, 2), "water")
        self.assertEqual(terrain_at(grid, 3, 3), "water")
        self.assertEqual(terrain_at(grid, 0, 0), "plain")

    def test_fill_terrain_replaces_connected_area_only(self):
        grid = default_grid_data(width=4, height=3)
        grid = set_terrain_brush(grid, 1, 0, "wall", 1)
        grid = set_terrain_brush(grid, 1, 1, "wall", 1)
        grid = set_terrain_brush(grid, 1, 2, "wall", 1)

        grid = fill_terrain(grid, 0, 0, "water")

        self.assertEqual(terrain_at(grid, 0, 0), "water")
        self.assertEqual(terrain_at(grid, 0, 2), "water")
        self.assertEqual(terrain_at(grid, 2, 0), "plain")
        self.assertEqual(terrain_at(grid, 1, 1), "wall")

    def test_save_validation_normalizes_grid_data(self):
        data = {
            "entries": [],
            "characters": [],
            "maps": [
                {
                    "id": "map.test",
                    "name": "Test",
                    "parent": "",
                    "level": 1,
                    "relatedCharacters": [],
                    "grid": {"width": "999", "height": "0", "terrain": {"1,1": "wall"}},
                }
            ],
        }

        result = validate_workspace_for_save(data, {"rules": []})

        self.assertEqual(result.problems, [])
        self.assertEqual(data["maps"][0]["grid"]["width"], 200)
        self.assertEqual(data["maps"][0]["grid"]["height"], 1)

    def test_resize_grid_data_applies_dimensions_and_drops_out_of_bounds(self):
        grid = {
            "width": 10,
            "height": 10,
            "terrain": {"1,1": "wall", "8,8": "water"},
            "tokens": [{"id": "character.a", "x": 1, "y": 1}, {"id": "character.b", "x": 8, "y": 8}],
        }

        resized = resize_grid_data(grid, "5", "5")

        self.assertEqual(resized["width"], 5)
        self.assertEqual(resized["height"], 5)
        self.assertEqual(resized["terrain"], {"1,1": "wall"})
        self.assertEqual([token["id"] for token in resized["tokens"]], ["character.a"])


if __name__ == "__main__":
    unittest.main()
