import {
    CASE_PROFILE_FIELD_LABELS,
    CHAT_EMPTY_SUGGESTIONS,
    applyAssistantMessagePayload,
    buildFallbackSessionSummary,
    buildConsultationMemoFilename,
    buildConsultationMemoText,
    formatMissingCaseFields,
    getCaseProfileCompletenessText,
    getResponseModeNotice,
    getWorkflowStageLabel,
    remapOptimisticMessages,
    resolveInitialActiveView,
    sortChatMessages,
    upsertConversation,
    type ChatMessage,
    type ConversationRecord,
} from '@/lib/chat/sessionState'

function makeConversation(sessionId: string, updatedAt: string): ConversationRecord {
    return {
        session_id: sessionId,
        kb_id: 'kb_1',
        kb_name: '测试知识库',
        title: sessionId,
        status: 'active',
        preview: '',
        message_count: 2,
        created_at: updatedAt,
        updated_at: updatedAt,
        last_active_at: updatedAt,
        active_summary_id: null,
        messages: [],
        loaded: true,
    }
}

describe('chat session state helpers', () => {
    test('resolveInitialActiveView falls back to draft when no persisted sessions exist', () => {
        expect(resolveInitialActiveView([], 's_missing')).toEqual({ kind: 'draft' })
    })

    test('resolveInitialActiveView prefers stored active session when available', () => {
        const conversations = [
            makeConversation('s_old', '2026-03-14T10:00:00.000Z'),
            makeConversation('s_keep', '2026-03-14T11:00:00.000Z'),
        ]

        expect(resolveInitialActiveView(conversations, 's_keep')).toEqual({ kind: 'session', sessionId: 's_keep' })
    })

    test('remapOptimisticMessages promotes temp ids into persisted ids', () => {
        const optimistic: ChatMessage[] = [
            { id: 'temp_user_req_1', role: 'user', content: '你好', timestamp: 1, status: 'completed' },
            { id: 'temp_assistant_req_1', role: 'assistant', content: '', timestamp: 2, status: 'streaming' },
        ]

        expect(
            remapOptimisticMessages(optimistic, {
                optimisticUserId: 'temp_user_req_1',
                optimisticAssistantId: 'temp_assistant_req_1',
                userMessageId: 'msg_user_real',
                assistantMessageId: 'msg_assistant_real',
                assistantContent: '已生成',
                assistantStatus: 'completed',
                responseMode: 'clarify',
                evidenceCount: 0,
            })
        ).toEqual([
            { id: 'msg_user_real', role: 'user', content: '你好', timestamp: 1, status: 'completed' },
            {
                id: 'msg_assistant_real',
                role: 'assistant',
                content: '已生成',
                timestamp: 2,
                status: 'completed',
                citations: undefined,
                responseMode: 'clarify',
                evidenceCount: 0,
            },
        ])
    })

    test('upsertConversation inserts new sessions and keeps latest updated session first', () => {
        const older = makeConversation('s_old', '2026-03-14T10:00:00.000Z')
        const newer = makeConversation('s_new', '2026-03-14T12:00:00.000Z')

        const result = upsertConversation([older], newer)

        expect(result.map((item) => item.session_id)).toEqual(['s_new', 's_old'])
    })

    test('buildFallbackSessionSummary derives a persisted summary from the first query', () => {
        const summary = buildFallbackSessionSummary('s_created', '公司拖欠工资怎么办？', Date.UTC(2026, 2, 15, 0, 0, 0), 'kb_1')

        expect(summary).toMatchObject({
            session_id: 's_created',
            kb_id: 'kb_1',
            title: '公司拖欠工资怎么办？',
            preview: '公司拖欠工资怎么办？',
            message_count: 2,
            status: 'active',
        })
    })

    test('sortChatMessages keeps the user message first within a turn', () => {
        const messages: ChatMessage[] = [
            { id: 'msg_assistant', role: 'assistant', content: '回复', timestamp: 200, requestId: 'req_1', status: 'completed' },
            { id: 'msg_user', role: 'user', content: '问题', timestamp: 200, requestId: 'req_1', status: 'completed' },
        ]

        expect(sortChatMessages(messages).map((item) => item.id)).toEqual(['msg_user', 'msg_assistant'])
    })

    test('getResponseModeNotice returns copy for clarify and no-evidence modes', () => {
        expect(getResponseModeNotice('clarify')).toContain('信息还不够')
        expect(getResponseModeNotice('legal_without_evidence')).toContain('未引用当前知识库材料')
        expect(getResponseModeNotice('smalltalk')).toBeNull()
    })

    test('case profile helpers expose labels and completeness copy', () => {
        expect(CASE_PROFILE_FIELD_LABELS['labor.contract_status']).toContain('合同')
        expect(CASE_PROFILE_FIELD_LABELS['labor.avg_month_salary']).toContain('工资')
        expect(getCaseProfileCompletenessText('empty')).toBe('未完善')
        expect(getCaseProfileCompletenessText('partial')).toBe('已补充部分')
        expect(getCaseProfileCompletenessText('ready')).toBe('已完善')
    })

    test('formatMissingCaseFields joins readable labels', () => {
        expect(formatMissingCaseFields(['incident_region', 'claim_goal'])).toBe('发生地区、核心诉求')
        expect(formatMissingCaseFields([])).toBeNull()
    })

    test('chat empty suggestions exposes three starter prompts', () => {
        expect(CHAT_EMPTY_SUGGESTIONS).toEqual([
            '未签劳动合同怎么维权？',
            '被辞退可以要求哪些赔偿？',
            '欠薪怎么投诉？',
        ])
    })

    test('workflow helpers expose readable stage labels', () => {
        expect(getWorkflowStageLabel('compensation_estimate')).toBe('赔偿测算')
        expect(getWorkflowStageLabel(undefined)).toBeNull()
    })

    test('applyAssistantMessagePayload maps workflow metadata into the assistant message shape', () => {
        const updated = applyAssistantMessagePayload(
            {
                id: 'temp_assistant',
                role: 'assistant',
                content: '',
                timestamp: 1,
                status: 'streaming',
            },
            {
                response_mode: 'legal_without_evidence',
                evidence_count: 0,
                missing_case_fields: ['incident_time'],
                follow_up_fields: ['incident_time', 'labor.avg_month_salary'],
                workflow_stage: 'clarify',
                identified_issues: ['未签劳动合同'],
                can_estimate_compensation: false,
                consultation_summary: '案情摘要：待补充',
            },
            'msg_assistant_real'
        )

        expect(updated).toMatchObject({
            id: 'msg_assistant_real',
            responseMode: 'legal_without_evidence',
            evidenceCount: 0,
            missingCaseFields: ['incident_time'],
            followUpFields: ['incident_time', 'labor.avg_month_salary'],
            workflowStage: 'clarify',
            identifiedIssues: ['未签劳动合同'],
            canEstimateCompensation: false,
            consultationSummary: '案情摘要：待补充',
        })
    })

    test('consultation memo helpers build deterministic text output', () => {
        const memo = buildConsultationMemoText({
            caseProfile: {
                version: 1,
                matter_type: 'labor',
                incident_time: '2026-01',
                incident_region: '深圳',
                user_role: '劳动者',
                claim_goal: '申请赔偿/补偿',
                facts_summary: '未签劳动合同后被辞退',
                labor: {
                    employment_status: 'dismissed',
                    contract_status: 'unsigned',
                    salary_status: 'normal',
                    dispute_stage: 'negotiation',
                    employment_start_date: '2024-03',
                    termination_date: '2026-01-15',
                    avg_month_salary: '8000',
                    termination_reason: '裁员',
                    social_insurance_status: 'paid',
                    wage_arrears_status: 'none',
                    wage_arrears_amount_or_months: null,
                    overtime_dispute: 'no',
                },
                completeness: 'ready',
                missing_fields: [],
                last_updated_at: null,
                field_sources: {},
            },
            assistantContent: '## 当前阶段\n赔偿测算\n\n## 法律分析\n建议主张未签劳动合同双倍工资。',
            consultationSummary: '案情摘要：深圳劳动争议',
            identifiedIssues: ['未签劳动合同', '解除/辞退补偿'],
            compensationSummary: {
                currency: 'CNY',
                items: [{ title: '未签劳动合同双倍工资提示', amount: 88000, formula: '8000 × 11 月' }],
                caution: '仅作演示用途',
            },
            evidenceChecklist: [{ title: '劳动关系证明', detail: '工资转账记录' }],
            actionPlan: [{ title: '准备劳动仲裁路径', detail: '整理证据清单' }],
        })

        expect(memo).toContain('案情摘要')
        expect(memo).toContain('初步法律判断')
        expect(memo).toContain('建议主张未签劳动合同双倍工资')
        expect(memo).toContain('未签劳动合同双倍工资提示')
        expect(buildConsultationMemoFilename(new Date('2026-04-02T08:09:10'))).toBe('咨询纪要-20260402-080910.txt')
    })
})
