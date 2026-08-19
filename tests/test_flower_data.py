import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import flower_data  # noqa: E402
import build_database  # noqa: E402


class FlowerDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.connection = flower_data.open_db()

    @classmethod
    def tearDownClass(cls):
        cls.connection.close()

    def test_summary_matches_release_counts(self):
        summary = flower_data.database_summary(self.connection)
        self.assertEqual(summary["counts"]["flowers"], 67)
        self.assertEqual(summary["counts"]["meaning_claims"], 150)
        self.assertEqual(summary["counts"]["v_recommendation_claims"], 147)

    def test_chinese_alias_resolves_to_canonical_flower(self):
        matches = flower_data.resolve_flowers(self.connection, "月季")
        self.assertEqual([item["flower_id"] for item in matches], ["rose"])

    def test_claims_are_recommendation_eligible_by_default(self):
        result = flower_data.query_claims(
            self.connection,
            flower="玫瑰",
            color="粉色",
            regions=["CN", "global-modern"],
            romantic_fit=["high", "medium"],
            occasion="qixi",
        )
        self.assertTrue(result["ok"])
        self.assertGreater(result["count"], 0)
        self.assertTrue(all(item["use_for_recommendation"] for item in result["claims"]))

    def test_cat_lily_rule_is_a_hard_exclusion(self):
        result = flower_data.query_risks(
            self.connection,
            context={"pet": "cat", "scientific_taxa": "Lilium spp."},
            regions=["CN"],
        )
        rules = {item["rule_id"]: item for item in result["rules"]}
        self.assertEqual(rules["R-CAT-LILIUM"]["action"], "hard_exclude")

    def test_unknown_botanical_identity_matches_pet_rule(self):
        result = flower_data.query_risks(
            self.connection,
            context={"pet": "cat", "pet_present": True},
            regions=["CN"],
        )
        rule_ids = {item["rule_id"] for item in result["rules"]}
        self.assertIn("R-UNKNOWN-PET-SAFETY", rule_ids)

    def test_cn_chrysanthemum_qixi_rule_matches(self):
        result = flower_data.query_risks(
            self.connection,
            context={"flower_id": "chrysanthemum", "occasion": "qixi"},
            regions=["CN"],
        )
        rule_ids = {item["rule_id"] for item in result["rules"]}
        self.assertIn("R-CN-CHRYS-ROMANCE", rule_ids)

    def test_search_returns_results_with_runtime_fallback(self):
        result = flower_data.search_claims(self.connection, "浪漫")
        self.assertIn(result["search_mode"], {"fts5", "like"})
        self.assertGreater(result["count"], 0)

    def test_traditional_combination_lookup(self):
        result = flower_data.query_combinations(self.connection, region="CN", component="牡丹")
        combo_ids = {item["combo_id"] for item in result["combinations"]}
        self.assertIn("C-YUTANG-FUGUI", combo_ids)

    def test_release_validates(self):
        result = flower_data.validate_data(self.connection)
        self.assertTrue(result["ok"], json.dumps(result, ensure_ascii=False, indent=2))

    def test_database_can_be_rebuilt_from_jsonl(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "rebuilt.sqlite"
            result = build_database.build(flower_data.DEFAULT_JSONL, output)
            self.assertTrue(result["ok"])
            connection = flower_data.open_db(output)
            try:
                summary = flower_data.database_summary(connection)
                self.assertEqual(summary["counts"]["meaning_claims"], 150)
                self.assertEqual(summary["counts"]["risk_rules"], 21)
                table_specs = {
                    "sources": ("source_id", []),
                    "colors": ("color_id", []),
                    "flowers": ("flower_id", ["aliases_zh"]),
                    "meaning_claims": (
                        "claim_id",
                        ["suitable_occasions", "avoid_occasions", "source_ids"],
                    ),
                    "risk_rules": ("rule_id", ["trigger_json", "source_ids"]),
                    "combination_meanings": (
                        "combo_id",
                        ["components_json", "suitable_uses", "source_ids"],
                    ),
                }
                for table, (key, json_columns) in table_specs.items():
                    expected = [dict(row) for row in self.connection.execute(f"SELECT * FROM {table} ORDER BY {key}")]
                    actual = [dict(row) for row in connection.execute(f"SELECT * FROM {table} ORDER BY {key}")]
                    for collection in (expected, actual):
                        for row in collection:
                            for column in json_columns:
                                row[column] = json.loads(row[column])
                    self.assertEqual(actual, expected, table)
            finally:
                connection.close()


if __name__ == "__main__":
    unittest.main()
