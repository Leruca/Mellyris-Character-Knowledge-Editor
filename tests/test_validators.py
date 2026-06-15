import unittest

from app.validators import build_validation_report, validate_workspace, validate_workspace_for_save


class ValidatorTest(unittest.TestCase):
    def test_workspace_validation_reports_rule_structure_as_warning(self):
        result = validate_workspace(
            {"entries": [], "characters": [], "maps": []},
            rules_data={
                "rules": [
                    {"id": "rule.item.bad", "type": "items", "rules": {"item": {"kind": "weapon", "priceCopper": 1}}},
                ]
            },
        )

        self.assertEqual(result.problems, [])
        self.assertTrue(any("rule.item.bad" in warning for warning in result.warnings))
        _title, message = build_validation_report(result, [])
        self.assertIn("规则结构提示", message)

    def test_save_validation_does_not_block_structure_warnings(self):
        result = validate_workspace_for_save(
            {"entries": [], "characters": [], "maps": []},
            rules_data={
                "rules": [
                    {"id": "rule.item.bad", "type": "items", "rules": {"item": {"kind": "weapon", "priceCopper": 1}}},
                ]
            },
        )

        self.assertEqual(result.problems, [])


if __name__ == "__main__":
    unittest.main()
