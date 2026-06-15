import random
import unittest

from app.dnd3r import (
    build_character_sheet,
    build_dnd_class_calculation,
    build_dnd_stat_preview,
    calculate_armor_summary,
    calculate_wealth_summary,
    calculate_weapon_attacks,
)
from app.dnd_rules import (
    auto_generate_structured_rules_for_save,
    batch_generate_structured_rules,
    build_rule_structure_report,
    generate_structured_rules,
    race_languages,
    race_size,
    race_speed,
    rule_json_template,
)


class DndRulesTest(unittest.TestCase):
    def test_structured_rules_are_used_before_legacy_fields(self):
        rules = self.sample_rules()

        def get_rule(rule_id):
            return rules.get(rule_id)

        data = {
            "stats": {"str": 10, "dex": 10, "con": 10, "int": 10, "wis": 10, "cha": 10},
            "race": "rule.race.structured",
            "classes": ["rule.class.structured 2"],
            "items": ["rule.item.structured 3"],
            "wealth": 100,
        }

        stat_lines = "\n".join(build_dnd_stat_preview(data, get_rule))
        self.assertIn("力量 10 +2 = 12", stat_lines)

        class_lines = "\n".join(build_dnd_class_calculation(data, get_rule, randint=random.Random(1).randint))
        self.assertIn("BAB 合计：2", class_lines)
        self.assertIn("技能点合计：8", class_lines)
        self.assertIn("强韧 3", class_lines)
        self.assertIn("rule.skill.listen", class_lines)

        wealth = calculate_wealth_summary(data, get_rule)
        self.assertEqual(wealth["items"], 750)
        self.assertEqual(wealth["assets"], 850)
        self.assertEqual(wealth["weight"], 6)

    def test_generate_structured_class_rules_from_flat_fields(self):
        generated, problems = generate_structured_rules(
            "classes",
            {
                "hitDie": "d8",
                "bab": "中",
                "saves": "强韧高，反射低，意志低",
                "skillPoints": "2 + 智力调整值",
                "rules": {"class": {"featuresByLevel": {"1": ["custom"]}}},
            },
        )

        self.assertEqual(problems, [])
        self.assertEqual(generated["class"]["hitDie"], "d8")
        self.assertEqual(generated["class"]["bab"], "medium")
        self.assertEqual(generated["class"]["saves"], {"fort": "good", "ref": "poor", "will": "poor"})
        self.assertEqual(generated["class"]["skillPointsPerLevel"], 2)
        self.assertEqual(generated["class"]["featuresByLevel"], {"1": ["custom"]})

    def test_rule_templates_include_normalized_fields(self):
        race = rule_json_template("races")["race"]
        item = rule_json_template("items")["item"]

        self.assertEqual(race["size"], "medium")
        self.assertEqual(race["speedFt"], 30)
        self.assertEqual(race["languages"], [])
        self.assertIn("slot", item)
        self.assertIn("attackAbility", item["weapon"])
        self.assertIn("enhancement", item["weapon"])
        self.assertIn("shieldBonus", item["armor"])

    def test_generate_structured_class_rules_reports_unrecognized_fields(self):
        generated, problems = generate_structured_rules(
            "classes",
            {
                "hitDie": "d8",
                "bab": "不知道",
                "saves": "强韧高，反射低，意志低",
                "skillPoints": "2",
            },
        )

        self.assertIsNone(generated)
        self.assertTrue(any("BAB" in problem for problem in problems))

    def test_batch_generate_structured_rules_is_all_or_nothing(self):
        generated_by_id, problems = batch_generate_structured_rules(
            "classes",
            [
                {
                    "id": "rule.class.ok",
                    "hitDie": "d8",
                    "bab": "中",
                    "saves": "强韧高，反射低，意志低",
                    "skillPoints": "2",
                },
                {
                    "id": "rule.class.bad",
                    "hitDie": "d8",
                    "bab": "无法识别",
                    "saves": "强韧高，反射低，意志低",
                    "skillPoints": "2",
                },
            ],
        )

        self.assertEqual(generated_by_id, {})
        self.assertTrue(any("rule.class.bad" in problem for problem in problems))

    def test_auto_generate_for_save_allows_empty_new_rule(self):
        generated, problems = auto_generate_structured_rules_for_save("classes", {"rules": {}})

        self.assertEqual(problems, [])
        self.assertEqual(generated["class"]["hitDie"], "d8")

    def test_auto_generate_for_save_blocks_unparseable_filled_rule(self):
        generated, problems = auto_generate_structured_rules_for_save(
            "classes",
            {
                "hitDie": "d8",
                "bab": "无法识别",
                "saves": "强韧高，反射低，意志低",
                "skillPoints": "2",
            },
        )

        self.assertIsNone(generated)
        self.assertTrue(any("BAB" in problem for problem in problems))

    def test_character_sheet_includes_equipment_and_skills(self):
        rules = self.sample_rules()

        def get_rule(rule_id):
            return rules.get(rule_id)

        data = {
            "stats": {"str": 10, "dex": 12, "con": 10, "int": 14, "wis": 10, "cha": 10},
            "race": "rule.race.structured",
            "classes": ["rule.class.structured 1"],
            "items": ["rule.item.weapon 1", "rule.item.armor 1"],
            "skills": ["rule.skill.listen 4"],
            "wealth": 0,
        }
        lines = "\n".join(build_character_sheet(data, get_rule, randint=random.Random(1).randint))

        self.assertIn("# DND 人物卡汇总", lines)
        self.assertIn("武器", lines)
        self.assertIn("伤害 1d8", lines)
        self.assertIn("护甲加值 +4", lines)
        self.assertIn("AC：15", lines)
        self.assertIn("Listen：4 级", lines)

    def test_combat_values_include_armor_and_weapon_attack(self):
        rules = self.sample_rules()

        def get_rule(rule_id):
            return rules.get(rule_id)

        data = {
            "stats": {"str": 14, "dex": 18, "con": 10, "int": 10, "wis": 10, "cha": 10},
            "classes": ["rule.class.structured 2"],
            "items": ["rule.item.weapon 1", "rule.item.armor 1"],
        }

        armor = calculate_armor_summary(data, get_rule)
        attacks = calculate_weapon_attacks(data, get_rule)

        self.assertEqual(armor["effective_dex"], 4)
        self.assertEqual(armor["armor"], 4)
        self.assertEqual(armor["shield"], 1)
        self.assertEqual(armor["ac"], 19)
        self.assertEqual(armor["check_penalty"], -2)
        self.assertEqual(attacks[0]["total"], 4)

    def test_race_normalized_fields_are_read_from_rules(self):
        rule = self.sample_rules()["rule.race.structured"]

        self.assertEqual(race_size(rule), "small")
        self.assertEqual(race_speed(rule), 20)
        self.assertEqual(race_languages(rule), ["通用语", "精灵语"])

    def test_skill_total_applies_armor_check_penalty(self):
        rules = self.sample_rules()
        rules["rule.skill.listen"]["rules"]["skill"]["armorCheckPenalty"] = True

        def get_rule(rule_id):
            return rules.get(rule_id)

        data = {
            "stats": {"str": 10, "dex": 12, "con": 10, "int": 10, "wis": 12, "cha": 10},
            "classes": ["rule.class.structured 1"],
            "items": ["rule.item.armor 1"],
            "skills": ["rule.skill.listen 4"],
        }
        lines = "\n".join(build_character_sheet(data, get_rule, randint=lambda a, b: b))

        self.assertIn("Listen：4 级 + 感知调整 +1 -2 = 3", lines)

    def test_rule_structure_report_lists_missing_fields(self):
        lines = "\n".join(
            build_rule_structure_report(
                [
                    {"id": "rule.item.bad", "type": "items", "rules": {"item": {"kind": "weapon", "priceCopper": 1}}},
                ]
            )
        )
        self.assertIn("rule.item.bad", lines)
        self.assertIn("item.weightLb 缺失", lines)
        self.assertIn("weapon.damage 缺失", lines)

    def sample_rules(self):
        return {
            "rule.race.structured": {
                "id": "rule.race.structured",
                "type": "races",
                "name": "Structured Race",
                "abilityAdjustments": "力量 -2",
                "rules": {
                    "race": {
                        "abilityAdjustments": {"str": 2, "dex": 0, "con": 0, "int": 0, "wis": 0, "cha": 0},
                        "size": "small",
                        "speedFt": 20,
                        "languages": ["通用语", "精灵语"],
                    }
                },
            },
            "rule.class.structured": {
                "id": "rule.class.structured",
                "type": "classes",
                "name": "Structured Class",
                "hitDie": "d4",
                "bab": "low",
                "skillPoints": "1",
                "rules": {
                    "class": {
                        "hitDie": "d8",
                        "bab": "high",
                        "skillPointsPerLevel": 4,
                        "saves": {"fort": "good", "ref": "poor", "will": "poor"},
                        "classSkills": ["rule.skill.listen"],
                    }
                },
            },
            "rule.item.structured": {
                "id": "rule.item.structured",
                "type": "items",
                "name": "Structured Item",
                "price": "1",
                "weight": "1",
                "rules": {"item": {"priceCopper": 250, "weightLb": 2}},
            },
            "rule.item.weapon": {
                "id": "rule.item.weapon",
                "type": "items",
                "name": "Long Sword",
                "rules": {"item": {"kind": "weapon", "priceCopper": 1500, "weightLb": 4, "weapon": {"damage": "1d8", "critical": "19-20/x2"}}},
            },
            "rule.item.armor": {
                "id": "rule.item.armor",
                "type": "items",
                "name": "Chain Shirt",
                "rules": {"item": {"kind": "armor", "priceCopper": 10000, "weightLb": 25, "armor": {"armorBonus": 4, "shieldBonus": 1, "maxDex": 4, "checkPenalty": -2}}},
            },
            "rule.skill.listen": {
                "id": "rule.skill.listen",
                "type": "skills",
                "name": "Listen",
                "rules": {"skill": {"ability": "wis", "trainedOnly": False, "armorCheckPenalty": False}},
            },
        }


if __name__ == "__main__":
    unittest.main()
