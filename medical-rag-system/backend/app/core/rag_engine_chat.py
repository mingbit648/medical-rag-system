"""会话与聊天 mixin。"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.core.case_profile import extract_case_profile_patch, get_case_profile_summary
from app.core.chat_intent import classify_query_intent, resolve_response_mode, should_title_from_query
from app.core.config import settings
from app.core.generator import inspect_citation_coverage
from app.core.labor_workflow import build_labor_workflow_payload


class LegalRagChatMixin:
    def chat(self, user_id, session_id, kb_id, query, topn, fusion, rerank, llm, request_id=None):
        intent = classify_query_intent(query)
        case_profile_patch = extract_case_profile_patch(query) if intent != "smalltalk" else {}
        turn = self.session_service.start_turn(
            user_id=user_id,
            kb_id=kb_id,
            session_id=session_id,
            query=query,
            request_id=request_id,
            title_from_query=should_title_from_query(intent),
            case_profile_patch=case_profile_patch,
        )
        case_profile = turn.session.get("case_profile") or {}
        case_profile_summary = get_case_profile_summary(case_profile)
        pre_workflow = build_labor_workflow_payload(
            query=query,
            case_profile=case_profile,
            intent=intent,
            response_mode=resolve_response_mode(intent, 0),
            evidence_count=0,
        )
        follow_up_fields = pre_workflow.get("follow_up_fields") or []
        try:
            result = self.retrieve(
                query=turn.retrieval_query,
                kb_id=turn.session["kb_id"],
                bm25_topn=topn.get("bm25", settings.TOPN_BM25),
                vector_topn=topn.get("vector", settings.TOPN_VECTOR),
                fusion_k=fusion.get("k", settings.FUSION_K),
                rerank_topk=rerank.get("topk", settings.RERANK_TOPK),
                rerank_topm=rerank.get("topm", settings.RERANK_TOPM),
                save_citations=True,
                llm=llm,
                history_messages=turn.prompt_context["recent_messages"],
                summary_text=turn.prompt_context["summary_text"],
                user_query_for_answer=query,
                generate_answer_flag=True,
                assistant_message_id=turn.assistant_message["msg_id"],
                intent=intent,
                case_profile_summary=case_profile_summary,
                follow_up_fields=follow_up_fields,
                case_profile=case_profile,
                workflow_stage=pre_workflow["workflow_stage"],
            )
            result["debug"]["retrieval_query"] = turn.retrieval_query
            result["debug"]["case_profile_summary"] = case_profile_summary
            result["debug"]["workflow_stage"] = result["workflow"]["workflow_stage"]
            completion = self.session_service.complete_turn(
                session_id=turn.session["session_id"],
                assistant_message_id=turn.assistant_message["msg_id"],
                answer_md=result["answer_md"],
                citations=result["citations"],
                debug=result["debug"],
                intent=result["intent"],
                response_mode=result["response_mode"],
                evidence_count=result["evidence_count"],
                missing_case_fields=result["workflow"].get("missing_case_fields"),
                follow_up_fields=result["workflow"].get("follow_up_fields"),
                workflow_stage=result["workflow"]["workflow_stage"],
                identified_issues=result["workflow"]["identified_issues"],
                can_estimate_compensation=result["workflow"]["can_estimate_compensation"],
                claim_items=result["workflow"].get("claim_items"),
                evidence_requirements=result["workflow"].get("evidence_requirements"),
                compensation_summary=result["workflow"]["compensation_summary"],
                evidence_checklist=result["workflow"]["evidence_checklist"],
                action_plan=result["workflow"]["action_plan"],
                consultation_summary=result["workflow"]["consultation_summary"],
            )
            return {
                "session_id": turn.session["session_id"],
                "user_message_id": turn.user_message["msg_id"],
                "assistant_message_id": turn.assistant_message["msg_id"],
                "answer_md": result["answer_md"],
                "citations": result["citations"],
                "intent": result["intent"],
                "response_mode": result["response_mode"],
                "evidence_count": result["evidence_count"],
                "case_profile": completion["session"].get("case_profile"),
                "case_profile_completeness": completion["session"].get("case_profile_completeness"),
                "missing_case_fields": list((completion["session"].get("case_profile") or {}).get("missing_fields") or []),
                "follow_up_fields": result["workflow"].get("follow_up_fields") or follow_up_fields,
                "workflow_stage": result["workflow"]["workflow_stage"],
                "identified_issues": result["workflow"]["identified_issues"],
                "can_estimate_compensation": result["workflow"]["can_estimate_compensation"],
                "claim_items": result["workflow"].get("claim_items") or [],
                "evidence_requirements": result["workflow"].get("evidence_requirements") or [],
                "compensation_summary": result["workflow"]["compensation_summary"],
                "evidence_checklist": result["workflow"]["evidence_checklist"],
                "action_plan": result["workflow"]["action_plan"],
                "consultation_summary": result["workflow"]["consultation_summary"],
                "debug": result["debug"],
                "session": completion["session"],
                "case_workbench": completion.get("case_workbench"),
            }
        except Exception as exc:
            self.session_service.fail_turn(
                session_id=turn.session["session_id"],
                assistant_message_id=turn.assistant_message["msg_id"],
                error_message=str(exc),
            )
            raise

    async def chat_stream(self, user_id, session_id, kb_id, query, topn, fusion, rerank, llm, request_id=None):
        intent = classify_query_intent(query)
        case_profile_patch = extract_case_profile_patch(query) if intent != "smalltalk" else {}
        turn = self.session_service.start_turn(
            user_id=user_id,
            kb_id=kb_id,
            session_id=session_id,
            query=query,
            request_id=request_id,
            title_from_query=should_title_from_query(intent),
            case_profile_patch=case_profile_patch,
        )
        case_profile = turn.session.get("case_profile") or {}
        case_profile_summary = get_case_profile_summary(case_profile)
        pre_workflow = build_labor_workflow_payload(
            query=query,
            case_profile=case_profile,
            intent=intent,
            response_mode=resolve_response_mode(intent, 0),
            evidence_count=0,
        )
        follow_up_fields = pre_workflow.get("follow_up_fields") or []
        full_answer: List[str] = []
        citations = []
        response_mode = resolve_response_mode(intent, 0)
        evidence_count = 0
        debug_info: Dict[str, Any] = {}
        workflow_payload = pre_workflow

        try:
            async for item in self.retrieve_stream(
                query=turn.retrieval_query,
                kb_id=turn.session["kb_id"],
                bm25_topn=topn.get("bm25", settings.TOPN_BM25),
                vector_topn=topn.get("vector", settings.TOPN_VECTOR),
                fusion_k=fusion.get("k", settings.FUSION_K),
                rerank_topk=rerank.get("topk", settings.RERANK_TOPK),
                rerank_topm=rerank.get("topm", settings.RERANK_TOPM),
                save_citations=True,
                llm=llm,
                history_messages=turn.prompt_context["recent_messages"],
                summary_text=turn.prompt_context["summary_text"],
                user_query_for_answer=query,
                assistant_message_id=turn.assistant_message["msg_id"],
                intent=intent,
                case_profile_summary=case_profile_summary,
                follow_up_fields=follow_up_fields,
                case_profile=case_profile,
                workflow_stage=pre_workflow["workflow_stage"],
            ):
                if getattr(item, "get", None) and item.get("type") == "metadata":
                    citations = item.get("citations", [])
                    response_mode = item.get("response_mode", response_mode)
                    evidence_count = item.get("evidence_count", evidence_count)
                    workflow_payload = item.get("workflow", workflow_payload)
                    debug_info = item.get("debug", {})
                    debug_info["retrieval_query"] = turn.retrieval_query
                    debug_info["case_profile_summary"] = case_profile_summary
                    debug_info["workflow_stage"] = workflow_payload.get("workflow_stage")
                    yield {
                        "type": "metadata",
                        "session_id": turn.session["session_id"],
                        "user_message_id": turn.user_message["msg_id"],
                        "assistant_message_id": turn.assistant_message["msg_id"],
                        "citations": citations,
                        "intent": intent,
                        "response_mode": response_mode,
                        "evidence_count": evidence_count,
                        "case_profile": case_profile,
                        "case_profile_completeness": turn.session.get("case_profile_completeness"),
                        "missing_case_fields": list(case_profile.get("missing_fields") or []),
                        "follow_up_fields": workflow_payload.get("follow_up_fields") or follow_up_fields,
                        "workflow_stage": workflow_payload.get("workflow_stage"),
                        "identified_issues": workflow_payload.get("identified_issues"),
                        "can_estimate_compensation": workflow_payload.get("can_estimate_compensation"),
                        "claim_items": workflow_payload.get("claim_items") or [],
                        "evidence_requirements": workflow_payload.get("evidence_requirements") or [],
                        "compensation_summary": workflow_payload.get("compensation_summary"),
                        "evidence_checklist": workflow_payload.get("evidence_checklist"),
                        "action_plan": workflow_payload.get("action_plan"),
                        "consultation_summary": workflow_payload.get("consultation_summary"),
                        "debug": debug_info,
                        "session": turn.session,
                        "case_workbench": None,
                    }
                elif getattr(item, "get", None) and item.get("type") == "chunk":
                    chunk_str = item.get("content", "")
                    full_answer.append(chunk_str)
                    yield {"type": "chunk", "content": chunk_str}

            final_answer_md = "".join(full_answer)
            debug_info["citation_coverage"] = inspect_citation_coverage(final_answer_md, citations)
            completion = self.session_service.complete_turn(
                session_id=turn.session["session_id"],
                assistant_message_id=turn.assistant_message["msg_id"],
                answer_md=final_answer_md,
                citations=citations,
                debug=debug_info,
                intent=intent,
                response_mode=response_mode,
                evidence_count=evidence_count,
                missing_case_fields=workflow_payload.get("missing_case_fields"),
                follow_up_fields=workflow_payload.get("follow_up_fields"),
                workflow_stage=workflow_payload.get("workflow_stage"),
                identified_issues=workflow_payload.get("identified_issues"),
                can_estimate_compensation=workflow_payload.get("can_estimate_compensation"),
                claim_items=workflow_payload.get("claim_items"),
                evidence_requirements=workflow_payload.get("evidence_requirements"),
                compensation_summary=workflow_payload.get("compensation_summary"),
                evidence_checklist=workflow_payload.get("evidence_checklist"),
                action_plan=workflow_payload.get("action_plan"),
                consultation_summary=workflow_payload.get("consultation_summary"),
            )
            yield {
                "type": "completed",
                "session_id": turn.session["session_id"],
                "assistant_message_id": turn.assistant_message["msg_id"],
                "intent": intent,
                "response_mode": response_mode,
                "evidence_count": evidence_count,
                "case_profile": completion["session"].get("case_profile"),
                "case_profile_completeness": completion["session"].get("case_profile_completeness"),
                "missing_case_fields": list((completion["session"].get("case_profile") or {}).get("missing_fields") or []),
                "follow_up_fields": workflow_payload.get("follow_up_fields") or follow_up_fields,
                "workflow_stage": workflow_payload.get("workflow_stage"),
                "identified_issues": workflow_payload.get("identified_issues"),
                "can_estimate_compensation": workflow_payload.get("can_estimate_compensation"),
                "claim_items": workflow_payload.get("claim_items") or [],
                "evidence_requirements": workflow_payload.get("evidence_requirements") or [],
                "compensation_summary": workflow_payload.get("compensation_summary"),
                "evidence_checklist": workflow_payload.get("evidence_checklist"),
                "action_plan": workflow_payload.get("action_plan"),
                "consultation_summary": workflow_payload.get("consultation_summary"),
                "session": completion["session"],
                "case_workbench": completion.get("case_workbench"),
            }
        except Exception as exc:
            self.session_service.fail_turn(
                session_id=turn.session["session_id"],
                assistant_message_id=turn.assistant_message["msg_id"],
                error_message=str(exc),
                partial_content="".join(full_answer),
            )
            raise

    def get_session_history(self, user_id, session_id, limit=50):
        return {"session_id": session_id, "messages": self.session_service.list_messages(user_id=user_id, session_id=session_id, limit=limit)}

    def create_session(self, user_id, kb_id, title=None):
        self._ensure_knowledge_base_exists(kb_id)
        return self.session_service.create_session(user_id=user_id, kb_id=kb_id, title=title)

    def list_sessions(self, user_id, kb_id, limit=20, status="active"):
        return {"items": self.session_service.list_sessions(user_id=user_id, kb_id=kb_id, limit=limit, status=status)}

    def get_session_detail(self, user_id, session_id, message_limit=50):
        return self.session_service.get_session_detail(user_id=user_id, session_id=session_id, message_limit=message_limit)

    def update_session(self, user_id, session_id, title=None, status=None):
        return self.session_service.update_session(user_id=user_id, session_id=session_id, title=title, status=status)

    def delete_session(self, user_id, session_id):
        return self.session_service.delete_session(user_id=user_id, session_id=session_id)

    def update_case_profile(self, user_id, session_id, patch):
        return self.session_service.update_case_profile(user_id=user_id, session_id=session_id, patch=patch)

    def get_case_workbench(self, user_id, session_id):
        return self.session_service.get_case_workbench(user_id=user_id, session_id=session_id)

    def update_case_workbench(self, user_id, session_id, payload):
        return self.session_service.update_case_workbench(user_id=user_id, session_id=session_id, payload=payload)

    def update_evidence_matrix(self, user_id, session_id, items):
        return self.session_service.update_evidence_matrix(user_id=user_id, session_id=session_id, items=items)

    def generate_case_artifact(self, user_id, session_id, artifact_type, regenerate_from_version=None):
        return self.session_service.generate_case_artifact(
            user_id=user_id,
            session_id=session_id,
            artifact_type=artifact_type,
            regenerate_from_version=regenerate_from_version,
        )

    def get_case_artifact(self, user_id, session_id, artifact_id):
        return self.session_service.get_case_artifact(user_id=user_id, session_id=session_id, artifact_id=artifact_id)

    def update_case_artifact(self, user_id, session_id, artifact_id, payload):
        return self.session_service.update_case_artifact(
            user_id=user_id,
            session_id=session_id,
            artifact_id=artifact_id,
            payload=payload,
        )

    def export_case_artifact(self, user_id, session_id, artifact_id, export_format):
        return self.session_service.export_case_artifact(
            user_id=user_id,
            session_id=session_id,
            artifact_id=artifact_id,
            export_format=export_format,
        )

