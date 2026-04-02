import type {
    CaseProfileCompleteness,
    CaseProfileFieldKey,
    CitationItem,
    ChatIntent,
    ChatResponseMode,
    ChatSessionSummary,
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
}

export interface ChatMessage {
    id: string
    role: 'user' | 'assistant'
    content: string
    citations?: CitationItem[]
    intent?: ChatIntent
    responseMode?: ChatResponseMode
    evidenceCount?: number
    timestamp: number
    requestId?: string
    sessionSeq?: number
    status: 'streaming' | 'completed' | 'error'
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
