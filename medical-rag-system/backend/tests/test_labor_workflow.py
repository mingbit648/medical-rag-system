import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.labor_workflow import build_labor_workflow_payload


def make_profile(**overrides):
    labor = {
        "employment_status": "dismissed",
        "contract_status": "unsigned",
        "salary_status": "normal",
        "dispute_stage": "negotiation",
        "employment_start_date": "2024-03",
        "termination_date": "2026-01-15",
        "avg_month_salary": "8000",
        "termination_reason": "裁员",
        "social_insurance_status": "paid",
        "wage_arrears_status": "none",
        "wage_arrears_amount_or_months": None,
        "overtime_dispute": "no",
    }
    profile = {
        "matter_type": "labor",
        "incident_time": "2026-01",
        "incident_region": "深圳",
        "user_role": "劳动者",
        "claim_goal": "申请赔偿/补偿",
        "facts_summary": "劳动争议测试案情",
        "labor": labor,
        "missing_fields": [],
    }
    for key, value in overrides.items():
        if key in profile and key != "labor":
            profile[key] = value
        else:
            profile["labor"][key] = value
    return profile


class LaborWorkflowTests(unittest.TestCase):
    def build_payload(self, *, query, profile=None, intent="legal_query", response_mode="legal_without_evidence", evidence_count=0):
        return build_labor_workflow_payload(
            query=query,
            case_profile=profile or make_profile(),
            intent=intent,
            response_mode=response_mode,
            evidence_count=evidence_count,
        )

    def test_unsigned_contract_and_dismissal_can_enter_compensation_estimate(self):
        payload = self.build_payload(query="我没签劳动合同被辞退了，赔偿怎么算？")

        self.assertEqual(payload["workflow_stage"], "compensation_estimate")
        self.assertTrue(payload["can_estimate_compensation"])
        self.assertIn("未签劳动合同", payload["identified_issues"])
        self.assertGreater(len(payload["compensation_summary"]["items"]), 1)
        self.assertEqual(payload["follow_up_fields"], [])

    def test_missing_required_compensation_fields_forces_clarify(self):
        payload = self.build_payload(
            query="赔偿怎么算？",
            profile=make_profile(
                employment_start_date=None,
                termination_date=None,
                avg_month_salary=None,
            ),
        )

        self.assertEqual(payload["workflow_stage"], "clarify")
        self.assertFalse(payload["can_estimate_compensation"])
        self.assertCountEqual(
            payload["follow_up_fields"],
            [
                "labor.employment_start_date",
                "labor.termination_date",
                "labor.avg_month_salary",
            ],
        )

    def test_wage_arrears_without_amount_does_not_misreport_compensation_ready(self):
        payload = self.build_payload(
            query="公司拖欠工资",
            profile=make_profile(
                contract_status="signed",
                salary_status="owed",
                employment_status="employed",
                wage_arrears_status="owed",
                wage_arrears_amount_or_months=None,
                employment_start_date=None,
                termination_date=None,
                avg_month_salary=None,
                termination_reason=None,
            ),
        )

        self.assertEqual(payload["workflow_stage"], "issue_identification")
        self.assertFalse(payload["can_estimate_compensation"])
        self.assertEqual(payload["compensation_summary"]["items"][0]["amount"], None)
        self.assertIn("labor.wage_arrears_amount_or_months", payload["follow_up_fields"])

    def test_vague_non_labor_prompt_stays_in_intake(self):
        payload = self.build_payload(
            query="怎么办",
            profile={"matter_type": None, "labor": {}, "missing_fields": []},
            intent="clarify",
            response_mode="clarify",
        )

        self.assertEqual(payload["workflow_stage"], "intake")
        self.assertEqual(payload["identified_issues"], [])
        self.assertEqual(payload["evidence_checklist"], [])
        self.assertEqual(payload["action_plan"], [])
        self.assertIsNone(payload["consultation_summary"])

    def test_workflow_payload_changes_when_evidence_is_available(self):
        profile = make_profile(contract_status="signed")
        without_evidence = self.build_payload(
            query="公司拖欠工资怎么办？",
            profile={**profile, "labor": {**profile["labor"], "salary_status": "owed", "wage_arrears_status": "owed"}},
            response_mode="legal_without_evidence",
            evidence_count=0,
        )
        with_evidence = self.build_payload(
            query="公司拖欠工资怎么办？",
            profile={**profile, "labor": {**profile["labor"], "salary_status": "owed", "wage_arrears_status": "owed"}},
            response_mode="legal_with_evidence",
            evidence_count=2,
        )

        self.assertTrue(any(item["title"] == "补充知识库或法规依据" for item in without_evidence["action_plan"]))
        self.assertFalse(any(item["title"] == "补充知识库或法规依据" for item in with_evidence["action_plan"]))
        self.assertIn("未直接引用当前知识库材料", without_evidence["consultation_summary"])
        self.assertIn("2 条证据", with_evidence["consultation_summary"])

    def test_workflow_stage_regression_matrix(self):
        cases = [
            (
                "smalltalk stays intake",
                {
                    "query": "你好",
                    "profile": {"matter_type": None, "labor": {}, "missing_fields": []},
                    "intent": "smalltalk",
                    "response_mode": "smalltalk",
                    "expected_stage": "intake",
                },
            ),
            (
                "non labor clarify stays intake",
                {
                    "query": "借款纠纷怎么办",
                    "profile": {"matter_type": "loan", "labor": {}, "missing_fields": ["incident_time"]},
                    "intent": "clarify",
                    "response_mode": "clarify",
                    "expected_stage": "intake",
                },
            ),
            (
                "base follow-up fields do not block compensation estimate when rule prerequisites are complete",
                {
                    "query": "我被公司辞退了，赔偿怎么算",
                    "profile": {
                        **make_profile(),
                        "incident_region": None,
                        "missing_fields": ["incident_region"],
                    },
                    "expected_stage": "compensation_estimate",
                },
            ),
            (
                "signed dismissal with complete fields can enter compensation estimate",
                {
                    "query": "公司违法辞退我",
                    "profile": make_profile(contract_status="signed"),
                    "expected_stage": "compensation_estimate",
                },
            ),
            (
                "explicit evidence question enters evidence checklist",
                {
                    "query": "劳动仲裁要准备什么证据和材料？",
                    "profile": make_profile(contract_status="signed"),
                    "response_mode": "legal_with_evidence",
                    "evidence_count": 2,
                    "expected_stage": "evidence_checklist",
                },
            ),
            (
                "explicit action question enters action plan",
                {
                    "query": "下一步仲裁流程怎么办？",
                    "profile": make_profile(contract_status="signed"),
                    "response_mode": "legal_with_evidence",
                    "evidence_count": 2,
                    "expected_stage": "action_plan",
                },
            ),
            (
                "explicit summary question enters summary",
                {
                    "query": "帮我整理咨询纪要并导出",
                    "profile": make_profile(contract_status="signed"),
                    "response_mode": "legal_with_evidence",
                    "evidence_count": 2,
                    "expected_stage": "summary",
                },
            ),
            (
                "summary still blocked by missing compensation prerequisites",
                {
                    "query": "帮我整理总结并算赔偿",
                    "profile": make_profile(
                        employment_start_date=None,
                        termination_date=None,
                        avg_month_salary=None,
                    ),
                    "expected_stage": "clarify",
                },
            ),
            (
                "wage arrears with amount can enter compensation estimate",
                {
                    "query": "公司拖欠工资 24000 元，赔偿怎么算",
                    "profile": make_profile(
                        contract_status="signed",
                        employment_status="employed",
                        termination_date=None,
                        avg_month_salary=None,
                        salary_status="owed",
                        wage_arrears_status="owed",
                        wage_arrears_amount_or_months="24000",
                    ),
                    "expected_stage": "compensation_estimate",
                },
            ),
            (
                "social insurance question can enter action plan when user asks what to do",
                {
                    "query": "公司没交社保怎么办",
                    "profile": make_profile(
                        contract_status="signed",
                        employment_status="employed",
                        termination_date=None,
                        avg_month_salary=None,
                        social_insurance_status="unpaid",
                    ),
                    "expected_stage": "action_plan",
                },
            ),
            (
                "overtime question can enter action plan when user asks what to do",
                {
                    "query": "长期加班不给加班费怎么办",
                    "profile": make_profile(
                        contract_status="signed",
                        employment_status="employed",
                        termination_date=None,
                        avg_month_salary=None,
                        overtime_dispute="yes",
                    ),
                    "expected_stage": "action_plan",
                },
            ),
        ]

        for name, case in cases:
            with self.subTest(name=name):
                payload = self.build_payload(
                    query=case["query"],
                    profile=case["profile"],
                    intent=case.get("intent", "legal_query"),
                    response_mode=case.get("response_mode", "legal_without_evidence"),
                    evidence_count=case.get("evidence_count", 0),
                )
                self.assertEqual(payload["workflow_stage"], case["expected_stage"])

    def test_follow_up_fields_merge_base_and_issue_requirements(self):
        profile = make_profile(
            incident_region=None,
            employment_start_date=None,
            termination_date=None,
            avg_month_salary=None,
        )
        profile["missing_fields"] = ["incident_region"]

        payload = self.build_payload(query="赔偿怎么算", profile=profile)

        self.assertCountEqual(
            payload["follow_up_fields"],
            [
                "incident_region",
                "labor.employment_start_date",
                "labor.termination_date",
                "labor.avg_month_salary",
            ],
        )

    def test_consultation_summary_is_empty_for_uncertain_intake_only(self):
        payload = self.build_payload(
            query="嗯",
            profile={"matter_type": None, "labor": {}, "missing_fields": ["matter_type"]},
            intent="clarify",
            response_mode="clarify",
        )

        self.assertIsNone(payload["consultation_summary"])

    def test_action_plan_marks_formal_dispute_stage(self):
        payload = self.build_payload(
            query="我已经申请劳动仲裁了，接下来怎么办",
            profile=make_profile(contract_status="signed", dispute_stage="arbitration"),
            response_mode="legal_with_evidence",
            evidence_count=3,
        )

        self.assertEqual(payload["workflow_stage"], "action_plan")
        self.assertTrue(any(item["title"] == "更新当前维权进度" for item in payload["action_plan"]))

    def test_compensation_summary_only_marks_can_estimate_when_amount_exists(self):
        payload = self.build_payload(
            query="公司拖欠工资",
            profile=make_profile(
                contract_status="signed",
                employment_status="employed",
                termination_date=None,
                avg_month_salary=None,
                salary_status="owed",
                wage_arrears_status="owed",
                wage_arrears_amount_or_months="两个月",
            ),
        )

        self.assertFalse(payload["can_estimate_compensation"])
        self.assertEqual(payload["workflow_stage"], "issue_identification")

    def test_issue_identification_deduplicates_issue_labels(self):
        payload = self.build_payload(
            query="公司拖欠工资，工资一直没发",
            profile=make_profile(
                contract_status="signed",
                employment_status="employed",
                termination_date=None,
                avg_month_salary=None,
                salary_status="owed",
                wage_arrears_status="owed",
            ),
        )

        self.assertEqual(payload["identified_issues"].count("拖欠工资"), 1)


if __name__ == "__main__":
    unittest.main()
