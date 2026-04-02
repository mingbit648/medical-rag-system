import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.case_profile import (
    compute_case_profile_completeness,
    create_empty_case_profile,
    extract_case_profile_patch,
    merge_case_profile,
    normalize_case_profile,
)


class CaseProfileTests(unittest.TestCase):
    def test_empty_case_profile_has_expected_shape(self):
        profile = create_empty_case_profile()

        self.assertEqual(profile["version"], 1)
        self.assertEqual(profile["completeness"], "empty")
        self.assertEqual(profile["missing_fields"], [])
        self.assertIn("labor", profile)

    def test_extract_case_profile_patch_recognizes_labor_keywords(self):
        patch = extract_case_profile_patch("我在深圳被公司辞退了，而且一直没签合同，想申请赔偿")

        self.assertEqual(patch["matter_type"], "labor")
        self.assertEqual(patch["incident_region"], "深圳")
        self.assertEqual(patch["claim_goal"], "申请赔偿/补偿")
        self.assertEqual(patch["labor"]["employment_status"], "dismissed")
        self.assertEqual(patch["labor"]["contract_status"], "unsigned")

    def test_query_extract_does_not_override_user_edit_fields(self):
        current = merge_case_profile(
            None,
            {"incident_region": "上海", "labor": {"contract_status": "signed"}},
            source="user_edit",
            allow_override=True,
        )

        merged = merge_case_profile(
            current,
            {"incident_region": "深圳", "labor": {"contract_status": "unsigned"}},
            source="query_extract",
            allow_override=False,
        )

        self.assertEqual(merged["incident_region"], "上海")
        self.assertEqual(merged["labor"]["contract_status"], "signed")

    def test_completeness_and_missing_fields_follow_rules(self):
        profile = normalize_case_profile(
            {
                "matter_type": "labor",
                "incident_time": "两个月前",
                "incident_region": "深圳",
                "claim_goal": "申请赔偿/补偿",
                "user_role": "劳动者",
                "labor": {
                    "employment_status": "dismissed",
                    "contract_status": "unsigned",
                },
            }
        )

        self.assertEqual(compute_case_profile_completeness(profile, profile["missing_fields"]), "ready")
        self.assertEqual(profile["missing_fields"], [])


if __name__ == "__main__":
    unittest.main()
