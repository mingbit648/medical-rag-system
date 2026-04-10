import type {
    ActionPlanStep,
    CaseProfile,
    CaseProfileCompleteness,
    CaseProfileFieldKey,
    CompensationSummary,
    EvidenceChecklistItem,
    CitationItem,
    ChatIntent,
    ChatResponseMode,
    ChatSessionSummary,
    WorkflowStage,
} from '@/lib/api/legalRag'

export const DRAFT_VIEW_KEY = '__draft__'
export const CHAT_EMPTY_SUGGESTIONS = [
    '未签劳动合同怎么维权？',
    '被辞退可以要求哪些赔偿？',
    '欠薪怎么投诉？',
] as const

export const CASE_PROFILE_FIELD_LABELS: Record<CaseProfileFieldKey, string> = {
    matter_type: '纠纷类型',
    incident_time: '发生时间',
    incident_region: '发生地区',
    user_role: '身份角色',
    claim_goal: '核心诉求',
    facts_summary: '案情简述',
    'labor.employment_status': '当前状态',
    'labor.contract_status': '合同情况',
    'labor.salary_status': '工资状态',
    'labor.dispute_stage': '维权阶段',
    'labor.employment_start_date': '入职时间',
    'labor.termination_date': '解除/离职时间',
    'labor.avg_month_salary': '月平均工资',
    'labor.termination_reason': '解除/辞退原因',
    'labor.social_insurance_status': '社保情况',
    'labor.wage_arrears_status': '欠薪情况',
    'labor.wage_arrears_amount_or_months': '欠薪金额/月份',
    'labor.overtime_dispute': '加班费争议',
}

export const WORKFLOW_STAGE_LABELS: Record<WorkflowStage, string> = {
    intake: '案情接收',
    clarify: '补充信息',
    issue_identification: '争议识别',
    compensation_estimate: '赔偿测算',
    evidence_checklist: '证据梳理',
    action_plan: '维权路径',
    summary: '咨询纪要',
}

export const WORKFLOW_STAGE_ORDER: WorkflowStage[] = [
    'intake',
    'clarify',
    'issue_identification',
    'compensation_estimate',
    'evidence_checklist',
    'action_plan',
    'summary',
]

export interface ChatMessage {
    id: string
    role: 'user' | 'assistant'
    content: string
    citations?: CitationItem[]
    intent?: ChatIntent
    responseMode?: ChatResponseMode
    evidenceCount?: number
    missingCaseFields?: CaseProfileFieldKey[]
    followUpFields?: CaseProfileFieldKey[]
    workflowStage?: WorkflowStage
    identifiedIssues?: string[]
    canEstimateCompensation?: boolean
    compensationSummary?: CompensationSummary | null
    evidenceChecklist?: EvidenceChecklistItem[]
    actionPlan?: ActionPlanStep[]
    consultationSummary?: string | null
    timestamp: number
    requestId?: string
    sessionSeq?: number
    status: 'streaming' | 'completed' | 'error'
}

export interface AssistantMessagePayload {
    citations?: CitationItem[]
    intent?: ChatIntent
    response_mode?: ChatResponseMode
    evidence_count?: number
    missing_case_fields?: CaseProfileFieldKey[]
    follow_up_fields?: CaseProfileFieldKey[]
    workflow_stage?: WorkflowStage
    identified_issues?: string[]
    can_estimate_compensation?: boolean
    compensation_summary?: CompensationSummary | null
    evidence_checklist?: EvidenceChecklistItem[]
    action_plan?: ActionPlanStep[]
    consultation_summary?: string | null
}

export interface ConversationRecord extends ChatSessionSummary {
    messages: ChatMessage[]
    loaded: boolean
}

export interface DraftState {
    input: string
    messages: ChatMessage[]
}

export type ActiveView = { kind: 'draft' } | { kind: 'session'; sessionId: string }

function previewText(text: string, maxChars: number) {
    const normalized = (text || '').replace(/\s+/g, ' ').trim()
    return normalized.slice(0, maxChars)
}

export function sortConversations(items: ConversationRecord[]) {
    return [...items].sort((a, b) => new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime())
}

export function sortChatMessages(messages: ChatMessage[]) {
    return [...messages].sort((a, b) => {
        const requestIdA = a.requestId || ''
        const requestIdB = b.requestId || ''

        if (requestIdA && requestIdA === requestIdB && a.role !== b.role) {
            return a.role === 'user' ? -1 : 1
        }
        if (a.timestamp !== b.timestamp) return a.timestamp - b.timestamp
        if (a.role !== b.role) return a.role === 'user' ? -1 : 1
        return a.id.localeCompare(b.id)
    })
}

export function resolveInitialActiveView(conversations: ConversationRecord[], storedActive: string): ActiveView {
    if (storedActive && conversations.some((item) => item.session_id === storedActive)) {
        return { kind: 'session', sessionId: storedActive }
    }
    if (conversations.length > 0) {
        return { kind: 'session', sessionId: conversations[0].session_id }
    }
    return { kind: 'draft' }
}

export function buildFallbackSessionSummary(
    sessionId: string,
    query: string,
    timestamp: number,
    kbId = 'kb_unknown'
): ChatSessionSummary {
    const iso = new Date(timestamp).toISOString()
    const preview = previewText(query, 80)
    return {
        session_id: sessionId,
        kb_id: kbId,
        kb_name: null,
        title: previewText(query, 28) || '新对话',
        status: 'active',
        preview,
        message_count: 2,
        created_at: iso,
        updated_at: iso,
        last_active_at: iso,
        active_summary_id: null,
    }
}

export function remapOptimisticMessages(
    messages: ChatMessage[],
    {
        optimisticUserId,
        optimisticAssistantId,
        userMessageId,
        assistantMessageId,
        assistantContent,
        citations,
        assistantStatus,
        intent,
        responseMode,
        evidenceCount,
    }: {
        optimisticUserId?: string
        optimisticAssistantId?: string
        userMessageId?: string
        assistantMessageId?: string
        assistantContent?: string
        citations?: CitationItem[]
        assistantStatus?: ChatMessage['status']
        intent?: ChatIntent
        responseMode?: ChatResponseMode
        evidenceCount?: number
    }
) {
    return messages.map((item) => {
        if (userMessageId && item.id === optimisticUserId) {
            return { ...item, id: userMessageId }
        }
        if (assistantMessageId && item.id === optimisticAssistantId) {
            return {
                ...item,
                id: assistantMessageId,
                content: assistantContent ?? item.content,
                citations: citations ?? item.citations,
                status: assistantStatus ?? item.status,
                intent: intent ?? item.intent,
                responseMode: responseMode ?? item.responseMode,
                evidenceCount: evidenceCount ?? item.evidenceCount,
            }
        }
        return item
    })
}

export function upsertConversation(conversations: ConversationRecord[], nextConversation: ConversationRecord) {
    const exists = conversations.some((item) => item.session_id === nextConversation.session_id)
    const merged = exists
        ? conversations.map((item) => (item.session_id === nextConversation.session_id ? nextConversation : item))
        : [nextConversation, ...conversations]
    return sortConversations(merged)
}

export function getResponseModeNotice(responseMode?: ChatResponseMode, evidenceCount = 0) {
    if (responseMode === 'legal_without_evidence') {
        return '本回答未引用当前知识库材料，请结合具体事实和当地规则再核实。'
    }
    if (responseMode === 'clarify') {
        return '当前信息还不够，先补充事件类型、发生时间/地区和你的核心诉求。'
    }
    if (responseMode === 'legal_with_evidence' && evidenceCount > 0) {
        return `本回答已引用当前知识库中的 ${evidenceCount} 条证据。`
    }
    return null
}

export function getCaseProfileCompletenessText(completeness?: CaseProfileCompleteness) {
    if (completeness === 'ready') return '已完善'
    if (completeness === 'partial') return '已补充部分'
    return '未完善'
}

export function formatMissingCaseFields(fields?: CaseProfileFieldKey[]) {
    const normalized = (fields || []).filter((field) => field in CASE_PROFILE_FIELD_LABELS)
    if (normalized.length === 0) return null
    return normalized.map((field) => CASE_PROFILE_FIELD_LABELS[field]).join('、')
}

export function getWorkflowStageLabel(stage?: WorkflowStage | null) {
    if (!stage) return null
    return WORKFLOW_STAGE_LABELS[stage] || stage
}

export function applyAssistantMessagePayload(message: ChatMessage, payload: AssistantMessagePayload, persistedId?: string): ChatMessage {
    return {
        ...message,
        ...(persistedId ? { id: persistedId } : {}),
        citations: payload.citations ?? message.citations,
        intent: payload.intent,
        responseMode: payload.response_mode,
        evidenceCount: payload.evidence_count,
        missingCaseFields: payload.missing_case_fields,
        followUpFields: payload.follow_up_fields,
        workflowStage: payload.workflow_stage,
        identifiedIssues: payload.identified_issues,
        canEstimateCompensation: payload.can_estimate_compensation,
        compensationSummary: payload.compensation_summary,
        evidenceChecklist: payload.evidence_checklist,
        actionPlan: payload.action_plan,
        consultationSummary: payload.consultation_summary,
    }
}

export function buildConsultationMemoFilename(now: Date = new Date()) {
    const year = now.getFullYear()
    const month = String(now.getMonth() + 1).padStart(2, '0')
    const day = String(now.getDate()).padStart(2, '0')
    const hours = String(now.getHours()).padStart(2, '0')
    const minutes = String(now.getMinutes()).padStart(2, '0')
    const seconds = String(now.getSeconds()).padStart(2, '0')
    return `咨询纪要-${year}${month}${day}-${hours}${minutes}${seconds}.txt`
}

export function buildConsultationMemoText({
    caseProfile,
    assistantContent,
    consultationSummary,
    identifiedIssues,
    compensationSummary,
    evidenceChecklist,
    actionPlan,
}: {
    caseProfile?: CaseProfile | null
    assistantContent?: string | null
    consultationSummary?: string | null
    identifiedIssues?: string[]
    compensationSummary?: CompensationSummary | null
    evidenceChecklist?: EvidenceChecklistItem[]
    actionPlan?: ActionPlanStep[]
}) {
    const sections = [
        ['案情摘要', buildCaseFactsText(caseProfile, consultationSummary)],
        ['争议焦点', buildIssuesText(identifiedIssues)],
        ['初步法律判断', extractLegalAnalysisText(assistantContent)],
        ['赔偿/补偿估算', formatCompensationText(compensationSummary)],
        ['建议准备的证据', formatChecklistText(evidenceChecklist)],
        ['建议的下一步维权路径', formatActionPlanText(actionPlan)],
    ] as const

    return sections
        .map(([title, body]) => `${title}\n${body || '待补充'}`)
        .join('\n\n')
}

function buildCaseFactsText(caseProfile?: CaseProfile | null, consultationSummary?: string | null) {
    const facts: string[] = []
    if (caseProfile?.incident_region) facts.push(`地区：${caseProfile.incident_region}`)
    if (caseProfile?.incident_time) facts.push(`时间：${caseProfile.incident_time}`)
    if (caseProfile?.claim_goal) facts.push(`诉求：${caseProfile.claim_goal}`)
    if (caseProfile?.facts_summary) facts.push(`案情：${caseProfile.facts_summary}`)
    if (caseProfile?.labor?.termination_reason) facts.push(`解除原因：${caseProfile.labor.termination_reason}`)
    if (facts.length > 0) return facts.join('；')
    return consultationSummary || '待补充'
}

function buildIssuesText(identifiedIssues?: string[]) {
    if (!identifiedIssues?.length) return '待补充'
    return identifiedIssues.join('、')
}

function formatCompensationText(summary?: CompensationSummary | null) {
    if (!summary?.items?.length) return '暂不具备明确测算条件'
    const lines = summary.items.map((item) => {
        const amountText = item.amount !== null && item.amount !== undefined ? `，预计 ${item.amount} 元` : ''
        return `- ${item.title}：${item.formula || '待补充'}${amountText}`
    })
    if (summary.caution) {
        lines.push(`- 说明：${summary.caution}`)
    }
    return lines.join('\n')
}

function formatChecklistText(items?: EvidenceChecklistItem[]) {
    if (!items?.length) return '待补充'
    return items.map((item) => `- ${item.title}：${item.detail}`).join('\n')
}

function formatActionPlanText(items?: ActionPlanStep[]) {
    if (!items?.length) return '待补充'
    return items.map((item) => `- ${item.title}：${item.detail}`).join('\n')
}

function extractLegalAnalysisText(content?: string | null) {
    const normalized = (content || '').trim()
    if (!normalized) return '待补充'
    const legalAnalysis = normalized.includes('## 法律分析')
        ? normalized.split('## 法律分析').slice(1).join('## 法律分析')
        : normalized
    const plainText = legalAnalysis
        .replace(/^#+\s*/gm, '')
        .replace(/^>\s*/gm, '')
        .replace(/^\-\s*/gm, '')
        .replace(/\[(\d+)\]/g, '$1')
        .replace(/\n{3,}/g, '\n\n')
        .trim()
    return plainText || '待补充'
}
