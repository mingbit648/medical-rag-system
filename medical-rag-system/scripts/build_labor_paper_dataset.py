from __future__ import annotations

import copy
import json
from pathlib import Path


OUTPUT_PATH = Path(__file__).resolve().parent / "labor_paper_dataset.json"

VARIANT_TEMPLATES = (
    "{prompt}",
    "请问{prompt}",
    "我想确认一下，{prompt}",
    "如果按我的情况，{prompt}",
    "麻烦结合劳动法规说明：{prompt}",
)


SCENARIOS = [
    {
        "slug": "unsigned_contract_rights",
        "prompt": "未签劳动合同可以主张哪些权利",
        "relevant_doc_ids": ["中华人民共和国劳动合同法"],
        "expected_categories": ["劳动法规"],
        "expected_workflow_stage": "issue_identification",
        "expected_issue_codes": ["unsigned_contract"],
        "expected_can_estimate_compensation": False,
        "profile": {
            "matter_type": "labor",
            "incident_time": "2026-02",
            "incident_region": "深圳",
            "claim_goal": "确认赔偿/补偿",
            "labor": {
                "contract_status": "unsigned",
                "employment_status": "employed",
                "employment_start_date": "2025-03",
                "avg_month_salary": "9000",
            },
            "missing_fields": ["labor.termination_date"],
        },
    },
    {
        "slug": "unsigned_contract_dismissal",
        "prompt": "公司没签劳动合同又把我辞退了，维权路径怎么走",
        "relevant_doc_ids": ["中华人民共和国劳动合同法", "中华人民共和国劳动法"],
        "expected_categories": ["劳动法规"],
        "expected_workflow_stage": "action_plan",
        "expected_issue_codes": ["unsigned_contract", "dismissal_compensation"],
        "expected_can_estimate_compensation": True,
        "profile": {
            "matter_type": "labor",
            "incident_time": "2026-03",
            "incident_region": "广州",
            "claim_goal": "申请赔偿/补偿",
            "labor": {
                "contract_status": "unsigned",
                "employment_status": "dismissed",
                "employment_start_date": "2024-03",
                "termination_date": "2026-03-18",
                "avg_month_salary": "8500",
            },
            "missing_fields": [],
        },
    },
    {
        "slug": "economic_layoff_compensation",
        "prompt": "经济性裁员的经济补偿怎么算",
        "relevant_doc_ids": ["中华人民共和国劳动合同法", "中华人民共和国劳动法"],
        "expected_categories": ["劳动法规"],
        "expected_workflow_stage": "compensation_estimate",
        "expected_issue_codes": ["dismissal_compensation"],
        "expected_can_estimate_compensation": True,
        "profile": {
            "matter_type": "labor",
            "incident_time": "2026-01",
            "incident_region": "上海",
            "claim_goal": "申请赔偿/补偿",
            "labor": {
                "contract_status": "signed",
                "employment_status": "dismissed",
                "employment_start_date": "2022-06",
                "termination_date": "2026-01-20",
                "avg_month_salary": "12000",
                "termination_reason": "裁员",
            },
            "missing_fields": [],
        },
    },
    {
        "slug": "dismissal_comp_missing_info",
        "prompt": "我被辞退了，赔偿怎么算",
        "relevant_doc_ids": ["中华人民共和国劳动合同法"],
        "expected_categories": ["劳动法规"],
        "expected_workflow_stage": "clarify",
        "expected_issue_codes": ["dismissal_compensation"],
        "expected_can_estimate_compensation": False,
        "profile": {
            "matter_type": "labor",
            "incident_time": "2026-02",
            "incident_region": "深圳",
            "claim_goal": "申请赔偿/补偿",
            "labor": {
                "contract_status": "signed",
                "employment_status": "dismissed",
            },
            "missing_fields": ["labor.employment_start_date", "labor.termination_date", "labor.avg_month_salary"],
        },
    },
    {
        "slug": "overtime_compensation",
        "prompt": "加班费怎么测算",
        "relevant_doc_ids": ["中华人民共和国劳动法"],
        "expected_categories": ["劳动法规"],
        "expected_workflow_stage": "compensation_estimate",
        "expected_issue_codes": ["overtime_pay"],
        "expected_can_estimate_compensation": True,
        "profile": {
            "matter_type": "labor",
            "incident_time": "2026-03",
            "incident_region": "杭州",
            "claim_goal": "申请赔偿/补偿",
            "labor": {
                "contract_status": "signed",
                "employment_status": "employed",
                "avg_month_salary": "10000",
                "overtime_dispute": "yes",
            },
            "missing_fields": [],
        },
    },
    {
        "slug": "overtime_evidence",
        "prompt": "主张加班费前要先准备哪些证据",
        "relevant_doc_ids": ["中华人民共和国劳动法"],
        "expected_categories": ["劳动法规"],
        "expected_workflow_stage": "evidence_checklist",
        "expected_issue_codes": ["overtime_pay"],
        "expected_can_estimate_compensation": False,
        "profile": {
            "matter_type": "labor",
            "incident_time": "2026-03",
            "incident_region": "杭州",
            "claim_goal": "收集证据",
            "labor": {
                "contract_status": "signed",
                "employment_status": "employed",
                "overtime_dispute": "yes",
            },
            "missing_fields": ["labor.avg_month_salary"],
        },
    },
    {
        "slug": "wage_arrears_known_amount",
        "prompt": "拖欠工资 24000 元该怎么主张",
        "relevant_doc_ids": ["中华人民共和国劳动法", "劳动保障监察条例"],
        "expected_categories": ["劳动法规"],
        "expected_workflow_stage": "compensation_estimate",
        "expected_issue_codes": ["wage_arrears"],
        "expected_can_estimate_compensation": True,
        "profile": {
            "matter_type": "labor",
            "incident_time": "2026-02",
            "incident_region": "广州",
            "claim_goal": "追讨拖欠工资",
            "labor": {
                "contract_status": "signed",
                "employment_status": "employed",
                "salary_status": "owed",
                "wage_arrears_status": "owed",
                "wage_arrears_amount_or_months": "24000",
            },
            "missing_fields": [],
        },
    },
    {
        "slug": "wage_arrears_unknown_amount",
        "prompt": "工资被拖欠了，但金额还没完全算清，先怎么判断",
        "relevant_doc_ids": ["中华人民共和国劳动法", "劳动保障监察条例"],
        "expected_categories": ["劳动法规"],
        "expected_workflow_stage": "issue_identification",
        "expected_issue_codes": ["wage_arrears"],
        "expected_can_estimate_compensation": False,
        "profile": {
            "matter_type": "labor",
            "incident_time": "2026-02",
            "incident_region": "佛山",
            "claim_goal": "追讨拖欠工资",
            "labor": {
                "contract_status": "signed",
                "employment_status": "employed",
                "salary_status": "owed",
                "wage_arrears_status": "owed",
                "wage_arrears_amount_or_months": "两个月",
            },
            "missing_fields": [],
        },
    },
    {
        "slug": "arbitration_limitation",
        "prompt": "劳动仲裁时效一般怎么计算",
        "relevant_doc_ids": ["中华人民共和国劳动争议调解仲裁法"],
        "expected_categories": ["劳动法规"],
        "expected_workflow_stage": "action_plan",
        "expected_issue_codes": [],
        "expected_can_estimate_compensation": False,
        "profile": {
            "matter_type": "labor",
            "incident_time": "2026-01",
            "incident_region": "深圳",
            "claim_goal": "申请劳动仲裁",
            "labor": {
                "contract_status": "signed",
            },
            "missing_fields": ["user_role"],
        },
    },
    {
        "slug": "arbitration_application_materials",
        "prompt": "申请劳动仲裁前要准备哪些材料和证据",
        "relevant_doc_ids": ["中华人民共和国劳动争议调解仲裁法", "中华人民共和国劳动法"],
        "expected_categories": ["劳动法规"],
        "expected_workflow_stage": "evidence_checklist",
        "expected_issue_codes": ["dismissal_compensation"],
        "expected_can_estimate_compensation": False,
        "profile": {
            "matter_type": "labor",
            "incident_time": "2026-02",
            "incident_region": "深圳",
            "claim_goal": "申请劳动仲裁",
            "labor": {
                "contract_status": "signed",
                "employment_status": "dismissed",
            },
            "missing_fields": ["labor.employment_start_date", "labor.termination_date", "labor.avg_month_salary"],
        },
    },
    {
        "slug": "arbitration_jurisdiction",
        "prompt": "劳动仲裁应该向哪里的仲裁委员会申请",
        "relevant_doc_ids": ["中华人民共和国劳动争议调解仲裁法"],
        "expected_categories": ["劳动法规"],
        "expected_workflow_stage": "action_plan",
        "expected_issue_codes": [],
        "expected_can_estimate_compensation": False,
        "profile": {
            "matter_type": "labor",
            "incident_time": "2026-01",
            "incident_region": "东莞",
            "claim_goal": "申请劳动仲裁",
            "labor": {
                "contract_status": "signed",
                "employment_status": "dismissed",
            },
            "missing_fields": [],
        },
    },
    {
        "slug": "female_maternity_leave",
        "prompt": "女职工产假和生育保护有哪些基本规定",
        "relevant_doc_ids": ["女职工劳动保护特别规定"],
        "expected_categories": ["劳动法规"],
        "expected_workflow_stage": "action_plan",
        "expected_issue_codes": [],
        "expected_can_estimate_compensation": False,
        "profile": {
            "matter_type": "labor",
            "incident_time": "2026-03",
            "incident_region": "南京",
            "claim_goal": "确认劳动保护权益",
            "labor": {
                "contract_status": "signed",
                "employment_status": "employed",
            },
            "missing_fields": [],
        },
    },
    {
        "slug": "female_pregnancy_dismissal",
        "prompt": "怀孕期间被公司要求离职，下一步怎么维权",
        "relevant_doc_ids": ["女职工劳动保护特别规定", "中华人民共和国劳动合同法"],
        "expected_categories": ["劳动法规"],
        "expected_workflow_stage": "action_plan",
        "expected_issue_codes": ["dismissal_compensation"],
        "expected_can_estimate_compensation": False,
        "profile": {
            "matter_type": "labor",
            "incident_time": "2026-03",
            "incident_region": "苏州",
            "claim_goal": "维权处理",
            "labor": {
                "contract_status": "signed",
                "employment_status": "dismissed",
                "termination_reason": "单位提出解除/辞退",
            },
            "missing_fields": ["labor.employment_start_date", "labor.termination_date", "labor.avg_month_salary"],
        },
    },
    {
        "slug": "female_night_work",
        "prompt": "女职工在夜班和高强度劳动方面有哪些限制",
        "relevant_doc_ids": ["女职工劳动保护特别规定"],
        "expected_categories": ["劳动法规"],
        "expected_workflow_stage": "action_plan",
        "expected_issue_codes": [],
        "expected_can_estimate_compensation": False,
        "profile": {
            "matter_type": "labor",
            "incident_time": "2026-03",
            "incident_region": "成都",
            "claim_goal": "确认劳动保护权益",
            "labor": {
                "contract_status": "signed",
                "employment_status": "employed",
            },
            "missing_fields": [],
        },
    },
    {
        "slug": "inspection_complaint_channel",
        "prompt": "单位拖欠工资，我能通过劳动监察怎么投诉",
        "relevant_doc_ids": ["劳动保障监察条例", "中华人民共和国劳动法"],
        "expected_categories": ["劳动法规"],
        "expected_workflow_stage": "action_plan",
        "expected_issue_codes": ["wage_arrears"],
        "expected_can_estimate_compensation": False,
        "profile": {
            "matter_type": "labor",
            "incident_time": "2026-02",
            "incident_region": "深圳",
            "claim_goal": "投诉维权",
            "labor": {
                "contract_status": "signed",
                "employment_status": "employed",
                "salary_status": "owed",
                "wage_arrears_status": "owed",
            },
            "missing_fields": ["labor.wage_arrears_amount_or_months"],
        },
    },
    {
        "slug": "inspection_penalty_scope",
        "prompt": "劳动监察一般会重点检查用人单位哪些违法行为",
        "relevant_doc_ids": ["劳动保障监察条例"],
        "expected_categories": ["劳动法规"],
        "expected_workflow_stage": "issue_identification",
        "expected_issue_codes": [],
        "expected_can_estimate_compensation": False,
        "profile": {
            "matter_type": "labor",
            "incident_time": "2026-02",
            "incident_region": "武汉",
            "claim_goal": "确认维权路径",
            "labor": {
                "contract_status": "signed",
                "employment_status": "employed",
            },
            "missing_fields": [],
        },
    },
    {
        "slug": "employment_service_conditions",
        "prompt": "劳动就业服务企业设立一般要满足什么条件",
        "relevant_doc_ids": ["劳动就业服务企业管理规定"],
        "expected_categories": ["劳动法规"],
        "expected_workflow_stage": "action_plan",
        "expected_issue_codes": [],
        "expected_can_estimate_compensation": False,
        "profile": {
            "matter_type": "labor",
            "incident_time": "2026-01",
            "incident_region": "北京",
            "claim_goal": "确认设立条件",
            "labor": {
                "contract_status": "signed",
            },
            "missing_fields": [],
        },
    },
    {
        "slug": "employment_service_fee",
        "prompt": "就业服务机构违规收费时应该怎么判断和处理",
        "relevant_doc_ids": ["劳动就业服务企业管理规定", "劳动保障监察条例"],
        "expected_categories": ["劳动法规"],
        "expected_workflow_stage": "action_plan",
        "expected_issue_codes": [],
        "expected_can_estimate_compensation": False,
        "profile": {
            "matter_type": "labor",
            "incident_time": "2026-01",
            "incident_region": "北京",
            "claim_goal": "确认维权路径",
            "labor": {
                "contract_status": "signed",
            },
            "missing_fields": [],
        },
    },
    {
        "slug": "arbitration_summary",
        "prompt": "请把我现在准备劳动仲裁的处理思路整理成一份咨询纪要",
        "relevant_doc_ids": ["中华人民共和国劳动争议调解仲裁法", "中华人民共和国劳动合同法"],
        "expected_categories": ["劳动法规"],
        "expected_workflow_stage": "summary",
        "expected_issue_codes": ["dismissal_compensation"],
        "expected_can_estimate_compensation": True,
        "profile": {
            "matter_type": "labor",
            "incident_time": "2026-03",
            "incident_region": "深圳",
            "claim_goal": "申请劳动仲裁",
            "labor": {
                "contract_status": "signed",
                "employment_status": "dismissed",
                "employment_start_date": "2023-04",
                "termination_date": "2026-02-18",
                "avg_month_salary": "11000",
            },
            "missing_fields": [],
        },
    },
]


def build_dataset() -> dict:
    cases = []
    case_index = 1
    for scenario in SCENARIOS:
        for variant_index, template in enumerate(VARIANT_TEMPLATES, start=1):
            query = template.format(prompt=scenario["prompt"])
            scenario_copy = copy.deepcopy(scenario)
            scenario_copy.pop("slug", None)
            scenario_copy.pop("prompt", None)
            scenario_copy["case_id"] = f"paper_labor_{case_index:03d}"
            scenario_copy["query"] = query
            scenario_copy["notes"] = f"paper_profile::{scenario['slug']}::variant_{variant_index}"
            cases.append(scenario_copy)
            case_index += 1
    return {
        "schema_version": "paper_dataset_v1",
        "description": "劳动争议论文语料评测数据集，覆盖劳动合同、劳动法、仲裁、监察、女职工保护和就业服务规定，并用于 full scope 语料下的干扰项检索评测。",
        "dataset": cases,
    }


def main() -> None:
    payload = build_dataset()
    OUTPUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"写入 {OUTPUT_PATH}，样本数={len(payload['dataset'])}")


if __name__ == "__main__":
    main()
