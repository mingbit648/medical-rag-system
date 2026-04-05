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

    def test_contract_status_extraction_prioritizes_negative_phrases(self):
        cases = [
            ("我在深圳被公司辞退了，而且一直没签合同，想申请赔偿", "unsigned"),
            ("公司一直没给我签劳动合同，现在把我辞退了", "unsigned"),
            ("入职后一直没签劳动合同，现在准备仲裁", "unsigned"),
            ("公司没有签劳动合同，还拖欠工资", "unsigned"),
            ("双方未订立书面劳动合同，我可以主张什么", "unsigned"),
            ("单位未签书面劳动合同，想问双倍工资", "unsigned"),
            ("我们已经签了劳动合同，现在被裁员", "signed"),
            ("公司已签劳动合同，但一直拖欠工资", "signed"),
            ("我和公司签订了劳动合同，最近想离职", "signed"),
            ("之前签了合同，现在被违法解除", "signed"),
            ("公司说合同之后再补签，目前只让我先上班", None),
            ("我想咨询劳动合同纠纷怎么处理", None),
        ]

        for query, expected in cases:
            with self.subTest(query=query):
                patch = extract_case_profile_patch(query)
                labor = patch.get("labor") or {}
                self.assertEqual(labor.get("contract_status"), expected)

    def test_extract_case_profile_patch_recognizes_labor_keywords(self):
        patch = extract_case_profile_patch("我在深圳被公司辞退了，而且一直没签合同，想申请赔偿")

        self.assertEqual(patch["matter_type"], "labor")
        self.assertEqual(patch["incident_region"], "深圳")
        self.assertEqual(patch["claim_goal"], "申请赔偿/补偿")
        self.assertEqual(patch["labor"]["employment_status"], "dismissed")
        self.assertEqual(patch["labor"]["contract_status"], "unsigned")

    def test_extract_case_profile_patch_covers_extended_labor_regression_samples(self):
        cases = [
            (
                "我在深圳上班，2024年3月入职，2026年1月15日被裁员，月工资8000元，公司没交社保，还拖欠工资16000元。",
                {
                    "matter_type": "labor",
                    "incident_region": "深圳",
                    "employment_start_date": "2024年3月",
                    "termination_date": "2026年1月15日",
                    "avg_month_salary": "8000",
                    "termination_reason": "裁员",
                    "social_insurance_status": "unpaid",
                    "wage_arrears_status": "owed",
                    "wage_arrears_amount_or_months": "16000",
                },
            ),
            (
                "我去年在上海入职，公司现在拖欠工资两个月，还没给我签劳动合同。",
                {
                    "matter_type": "labor",
                    "incident_region": "上海",
                    "incident_time": "去年",
                    "wage_arrears_status": "owed",
                    "wage_arrears_amount_or_months": "两个月",
                    "contract_status": "unsigned",
                },
            ),
            (
                "我想申请劳动仲裁，公司违法解除劳动合同。",
                {
                    "claim_goal": "申请劳动仲裁",
                    "dispute_stage": "arbitration",
                    "employment_status": "dismissed",
                },
            ),
            (
                "我准备去劳动监察投诉，公司拖欠工资不给。",
                {
                    "claim_goal": "投诉维权",
                    "dispute_stage": "complaint",
                    "salary_status": "owed",
                },
            ),
            (
                "我是公司HR，员工说单位没给他交社保。",
                {
                    "user_role": "用人单位",
                    "social_insurance_status": "unpaid",
                },
            ),
            (
                "我仍在上班，但最近公司说要和我协商解除。",
                {
                    "employment_status": "employed",
                    "dispute_stage": "negotiation",
                },
            ),
            (
                "我没有加班争议，就是想确认离职流程。",
                {
                    "overtime_dispute": "no",
                },
            ),
            (
                "我长期加班，公司不给加班费。",
                {
                    "overtime_dispute": "yes",
                },
            ),
            (
                "我是劳动者，公司已经签了劳动合同，也正常发工资。",
                {
                    "user_role": "劳动者",
                    "contract_status": "signed",
                    "salary_status": "normal",
                },
            ),
            (
                "怎么办",
                {},
            ),
        ]

        for query, expected in cases:
            with self.subTest(query=query):
                patch = extract_case_profile_patch(query)
                labor = patch.get("labor") or {}
                if "matter_type" in expected:
                    self.assertEqual(patch.get("matter_type"), expected["matter_type"])
                if "incident_region" in expected:
                    self.assertEqual(patch.get("incident_region"), expected["incident_region"])
                if "incident_time" in expected:
                    self.assertEqual(patch.get("incident_time"), expected["incident_time"])
                if "claim_goal" in expected:
                    self.assertEqual(patch.get("claim_goal"), expected["claim_goal"])
                if "user_role" in expected:
                    self.assertEqual(patch.get("user_role"), expected["user_role"])
                for field in (
                    "employment_start_date",
                    "termination_date",
                    "avg_month_salary",
                    "termination_reason",
                    "social_insurance_status",
                    "wage_arrears_status",
                    "wage_arrears_amount_or_months",
                    "contract_status",
                    "employment_status",
                    "salary_status",
                    "dispute_stage",
                    "overtime_dispute",
                ):
                    if field in expected:
                        self.assertEqual(labor.get(field), expected[field])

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

    def test_normalize_case_profile_preserves_extended_labor_fields(self):
        profile = normalize_case_profile(
            {
                "matter_type": "labor",
                "incident_time": "2026-01",
                "incident_region": "深圳",
                "claim_goal": "申请赔偿/补偿",
                "user_role": "劳动者",
                "labor": {
                    "employment_status": "dismissed",
                    "contract_status": "unsigned",
                    "employment_start_date": "2024-03",
                    "termination_date": "2026-01-15",
                    "avg_month_salary": "8000",
                    "termination_reason": "裁员",
                    "social_insurance_status": "unpaid",
                    "wage_arrears_status": "owed",
                    "wage_arrears_amount_or_months": "2个月",
                    "overtime_dispute": "yes",
                },
            }
        )

        self.assertEqual(profile["labor"]["employment_start_date"], "2024-03")
        self.assertEqual(profile["labor"]["termination_date"], "2026-01-15")
        self.assertEqual(profile["labor"]["avg_month_salary"], "8000")
        self.assertEqual(profile["labor"]["social_insurance_status"], "unpaid")
        self.assertEqual(profile["labor"]["wage_arrears_amount_or_months"], "2个月")
        self.assertEqual(profile["labor"]["overtime_dispute"], "yes")

    def test_merge_case_profile_query_extract_respects_allow_override_flag(self):
        current = normalize_case_profile(
            {
                "matter_type": "labor",
                "incident_region": "深圳",
                "labor": {"contract_status": "unknown"},
            }
        )

        merged = merge_case_profile(
            current,
            {"incident_region": "广州", "labor": {"contract_status": "unsigned"}},
            source="query_extract",
            allow_override=True,
        )

        self.assertEqual(merged["incident_region"], "广州")
        self.assertEqual(merged["labor"]["contract_status"], "unsigned")


if __name__ == "__main__":
    unittest.main()
