import unittest

from app.combat_simulator import TEST_CHARACTERS, TEST_RULES, simulate_duel
from app.dnd3r import build_character_sheet_model, roll_character_hp


class CombatSimulatorTest(unittest.TestCase):
    def test_character_sheet_model_has_combat_values(self):
        rules_data = {"schema": 1, "rules": TEST_RULES}
        rules_by_id = {rule["id"]: rule for rule in TEST_RULES}

        sheet = build_character_sheet_model(TEST_CHARACTERS[0], rules_by_id.get, randint=lambda _a, b: b)

        self.assertEqual(sheet["name"], "测试角色A")
        self.assertEqual(sheet["hp"], 28)
        self.assertGreater(sheet["calculated_hp"], 0)
        self.assertGreater(sheet["armor"]["ac"], 10)
        self.assertGreaterEqual(sheet["bab"], 1)
        self.assertEqual(sheet["attacks"][0]["damage"], "1d8")
        self.assertEqual(rules_data["schema"], 1)

    def test_character_sheet_model_uses_stored_hp(self):
        rules_by_id = {rule["id"]: rule for rule in TEST_RULES}
        character = dict(TEST_CHARACTERS[0])
        character["dnd3r"] = dict(TEST_CHARACTERS[0]["dnd3r"], hp=7)

        sheet = build_character_sheet_model(character, rules_by_id.get, randint=lambda _a, b: b)

        self.assertEqual(sheet["hp"], 7)
        self.assertNotEqual(sheet["hp"], sheet["calculated_hp"])

    def test_hp_generation_uses_character_classes_and_con(self):
        rules_by_id = {rule["id"]: rule for rule in TEST_RULES}

        result = roll_character_hp(TEST_CHARACTERS[0]["dnd3r"], rules_by_id.get, randint=lambda _a, b: b)

        self.assertEqual(result["hp"], 36)
        self.assertEqual(result["parts"][0]["level"], 3)

    def test_test_characters_can_finish_duel(self):
        result = simulate_duel(TEST_CHARACTERS[0], TEST_CHARACTERS[1], {"schema": 1, "rules": TEST_RULES}, seed="fixed", max_rounds=20)

        self.assertIn(result["winner"], {TEST_CHARACTERS[0]["id"], TEST_CHARACTERS[1]["id"]})
        self.assertGreaterEqual(result["rounds"], 1)
        self.assertTrue(result["events"])
        self.assertEqual(result["events"][0]["type"], "initiative")
        self.assertTrue(any("第 1 轮" in line for line in result["log"]))
        self.assertTrue(any("倒下" in line or "达到最大轮数" in line for line in result["log"]))

    def test_attack_events_are_structured(self):
        result = simulate_duel(TEST_CHARACTERS[0], TEST_CHARACTERS[1], {"schema": 1, "rules": TEST_RULES}, seed="fixed", max_rounds=1)
        attacks = [event for event in result["events"] if event["type"] == "attack"]

        self.assertTrue(attacks)
        self.assertIn("attacker", attacks[0])
        self.assertIn("defender", attacks[0])
        self.assertIn("attackRoll", attacks[0])
        self.assertIn("hit", attacks[0])
        self.assertIn("damage", attacks[0])
        self.assertIn("defenderHpAfter", attacks[0])

    def test_attack_only_strategy_uses_only_attacks(self):
        result = simulate_duel(
            TEST_CHARACTERS[0],
            TEST_CHARACTERS[1],
            {"schema": 1, "rules": TEST_RULES},
            seed="fixed",
            max_rounds=2,
            strategy="attack_only",
        )
        action_types = {event["type"] for event in result["events"] if event["type"] in {"attack", "defend"}}

        self.assertEqual(action_types, {"attack"})

    def test_defense_only_strategy_uses_only_defense(self):
        result = simulate_duel(
            TEST_CHARACTERS[0],
            TEST_CHARACTERS[1],
            {"schema": 1, "rules": TEST_RULES},
            seed="fixed",
            max_rounds=2,
            strategy="defense_only",
        )
        action_types = {event["type"] for event in result["events"] if event["type"] in {"attack", "defend"}}

        self.assertEqual(action_types, {"defend"})

    def test_random_strategy_can_use_defense(self):
        result = simulate_duel(
            TEST_CHARACTERS[0],
            TEST_CHARACTERS[1],
            {"schema": 1, "rules": TEST_RULES},
            seed="same",
            max_rounds=5,
            strategy="random",
        )
        action_types = {event["type"] for event in result["events"] if event["type"] in {"attack", "defend"}}

        self.assertTrue(action_types.issubset({"attack", "defend"}))
        self.assertIn("attack", action_types)

    def test_duel_is_reproducible_with_seed(self):
        first = simulate_duel(TEST_CHARACTERS[0], TEST_CHARACTERS[1], {"schema": 1, "rules": TEST_RULES}, seed="same", max_rounds=20)
        second = simulate_duel(TEST_CHARACTERS[0], TEST_CHARACTERS[1], {"schema": 1, "rules": TEST_RULES}, seed="same", max_rounds=20)

        self.assertEqual(first["log"], second["log"])
        self.assertEqual(first["winner"], second["winner"])


if __name__ == "__main__":
    unittest.main()
