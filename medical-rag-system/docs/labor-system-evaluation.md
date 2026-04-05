# 劳动争议系统端到端评测报告

- 生成时间：2026-04-05 16:51:21
- 样本数：30
- dataset_version：`4753a2a90eccb295`
- 知识库：`劳动争议演示库-v2` / `kb_b811e235a3f2`
- 评测对象：真实 `/api/v1/chat/sessions/{session_id}/messages` 会话链路
- 口径说明：本报告验证系统端到端阶段识别、争议点输出、赔偿测算前提和引用命中，不等同于离线四组检索对比实验。
- 运行模式：`演示优先` / embedding=`hash` / rerank=`heuristic`

## 指标总览
- workflow stage accuracy：0.9333
- issue extraction accuracy：1.0000
- compensation eligibility accuracy：1.0000
- citation hit rate：1.0000
- citation reference rate：1.0000
- empty recall rate：0.0000
- avg retrieval ms：5.94
- avg generation ms：21738.60
- avg total ms：21760.50

## 使用说明
- 本报告用于答辩和论文里的系统级证据，不应和规则模块评测混写。
- 如果引用命中率明显低于阶段准确率，应单独分析检索和生成之间的失配。

## 失败样例
- labor_special_23：stage=evidence_checklist (expected action_plan), issues=['解除/辞退补偿'] (expected ['解除/辞退补偿']), citation_hit=True, cited=['doc_cd02054d78be', 'doc_b4c1894a7a4b', 'doc_7d60be5fe30b', 'doc_030a7bb20526', 'doc_17c8fe682764', 'doc_9f99f89a970d', 'doc_e7414a5b2ebe', 'doc_71194bee4bda'], relevant=['doc_7d60be5fe30b', 'doc_b4c1894a7a4b']
- labor_special_26：stage=clarify (expected action_plan), issues=['解除/辞退补偿'] (expected ['解除/辞退补偿']), citation_hit=True, cited=['doc_7d60be5fe30b', 'doc_cd02054d78be', 'doc_b4c1894a7a4b', 'doc_9f99f89a970d', 'doc_030a7bb20526', 'doc_17c8fe682764', 'doc_e7414a5b2ebe', 'doc_71194bee4bda'], relevant=['doc_7d60be5fe30b', 'doc_b4c1894a7a4b']