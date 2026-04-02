'use client'

import {
    Alert,
    Button,
    Drawer,
    Empty,
    Grid,
    Input,
    Layout,
    List,
    Select,
    Space,
    Spin,
    Tag,
    Typography,
    message,
} from 'antd'
import MarkdownIt from 'markdown-it'
import { LogoutOutlined } from '@ant-design/icons'
import { useRouter } from 'next/navigation'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import AuthGuard from '@/components/AuthGuard'
import {
    chatCompletionStream,
    chatSessionMessageStream,
    deleteChatSession,
    getChatSessionDetail,
    getCitationOpenTarget,
    getCitationView,
    listChatSessions,
    patchChatSessionCaseProfile,
    type CaseProfile,
    type CaseProfileCompleteness,
    type CaseProfileFieldKey,
    type CaseProfilePatch,
    type ChatHistoryMessage,
    type ChatIntent,
    type ChatResponseMode,
    type ChatSessionSummary,
    type CitationItem,
    type CitationViewData,
} from '@/lib/api/legalRag'
import { resolveApiUrl } from '@/lib/api/client'
import {
    CASE_PROFILE_FIELD_LABELS,
    CHAT_EMPTY_SUGGESTIONS,
    formatMissingCaseFields,
    getCaseProfileCompletenessText,
    getResponseModeNotice,
} from '@/lib/chat/sessionState'
import { buildScopedStorageKey, useAppSession } from '@/lib/session/AppSessionProvider'

const { Header, Sider, Content } = Layout
const { TextArea } = Input
const { useBreakpoint } = Grid
const md = new MarkdownIt({ html: false, linkify: true, typographer: true })

type SaveState = 'idle' | 'saving' | 'saved' | 'error'

interface UiMessage {
    id: string
    role: 'user' | 'assistant'
    content: string
    citations?: CitationItem[]
    intent?: ChatIntent
    responseMode?: ChatResponseMode
    evidenceCount?: number
    requestId?: string
    missingCaseFields?: CaseProfileFieldKey[]
    followUpFields?: CaseProfileFieldKey[]
    status: 'streaming' | 'completed' | 'error'
    timestamp: number
}

interface ConversationRecord extends ChatSessionSummary {
    messages: UiMessage[]
    loaded: boolean
    caseProfile?: CaseProfile | null
}

const MATTER_TYPE_OPTIONS = [
    { value: 'labor', label: '劳动争议' },
    { value: 'contract', label: '合同纠纷' },
    { value: 'loan', label: '借贷纠纷' },
    { value: 'marriage', label: '婚姻家事' },
    { value: 'tort', label: '侵权纠纷' },
    { value: 'other', label: '其他' },
]

const LABOR_ROLE_OPTIONS = [
    { value: '劳动者', label: '劳动者' },
    { value: '用人单位', label: '用人单位' },
]

const LABOR_EMPLOYMENT_OPTIONS = [
    { value: 'dismissed', label: '已被辞退/解除' },
    { value: 'resigned', label: '已离职/辞职' },
    { value: 'employed', label: '仍在职' },
]

const LABOR_CONTRACT_OPTIONS = [
    { value: 'unsigned', label: '未签劳动合同' },
    { value: 'signed', label: '已签劳动合同' },
    { value: 'unknown', label: '待确认' },
]

const LABOR_SALARY_OPTIONS = [
    { value: 'owed', label: '存在欠薪/拖欠工资' },
    { value: 'normal', label: '工资正常' },
    { value: 'unknown', label: '待确认' },
]

const LABOR_STAGE_OPTIONS = [
    { value: 'negotiation', label: '协商中' },
    { value: 'complaint', label: '投诉阶段' },
    { value: 'arbitration', label: '仲裁阶段' },
    { value: 'litigation', label: '诉讼阶段' },
    { value: 'unknown', label: '待确认' },
]

function createEmptyCaseProfile(): CaseProfile {
    return {
        version: 1,
        matter_type: null,
        incident_time: null,
        incident_region: null,
        user_role: null,
        claim_goal: null,
        facts_summary: null,
        labor: {
            employment_status: null,
            contract_status: null,
            salary_status: null,
            dispute_stage: null,
        },
        completeness: 'empty',
        missing_fields: [],
        last_updated_at: null,
        field_sources: {},
    }
}

function normalizeCaseProfile(profile?: CaseProfile | null): CaseProfile {
    return {
        ...createEmptyCaseProfile(),
        ...(profile || {}),
        labor: {
            ...createEmptyCaseProfile().labor,
            ...((profile || {}).labor || {}),
        },
        missing_fields: [...(((profile || {}).missing_fields || []) as CaseProfileFieldKey[])],
        field_sources: { ...((profile || {}).field_sources || {}) },
    }
}

function applyCaseProfilePatch(profile: CaseProfile, patch: CaseProfilePatch): CaseProfile {
    return {
        ...profile,
        ...(patch.matter_type !== undefined ? { matter_type: patch.matter_type } : {}),
        ...(patch.incident_time !== undefined ? { incident_time: patch.incident_time } : {}),
        ...(patch.incident_region !== undefined ? { incident_region: patch.incident_region } : {}),
        ...(patch.user_role !== undefined ? { user_role: patch.user_role } : {}),
        ...(patch.claim_goal !== undefined ? { claim_goal: patch.claim_goal } : {}),
        ...(patch.facts_summary !== undefined ? { facts_summary: patch.facts_summary } : {}),
        labor: {
            ...profile.labor,
            ...(patch.labor || {}),
        },
    }
}

function mergeCaseProfilePatch(base: CaseProfilePatch | null, patch: CaseProfilePatch): CaseProfilePatch {
    return {
        ...(base || {}),
        ...patch,
        labor: {
            ...((base || {}).labor || {}),
            ...(patch.labor || {}),
        },
    }
}

function getCaseProfileTagColor(completeness?: CaseProfileCompleteness) {
    if (completeness === 'ready') return 'success'
    if (completeness === 'partial') return 'processing'
    return 'default'
}

function getSaveStateText(saveState: SaveState) {
    if (saveState === 'saving') return '保存中'
    if (saveState === 'saved') return '已保存'
    if (saveState === 'error') return '保存失败'
    return '自动保存'
}

function mapServerMessage(item: ChatHistoryMessage): UiMessage | null {
    if (item.role !== 'user' && item.role !== 'assistant') return null
    return {
        id: item.message_id || item.msg_id,
        role: item.role,
        content: item.content,
        citations: item.citations,
        intent: item.meta_json?.intent,
        responseMode: item.meta_json?.response_mode,
        evidenceCount: item.meta_json?.evidence_count,
        requestId: item.request_id,
        status: (item.status as UiMessage['status']) || 'completed',
        timestamp: new Date(item.created_at).getTime(),
    }
}

function sortSessions(items: ConversationRecord[]): ConversationRecord[] {
    return [...items].sort((a, b) => new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime())
}

function sortMessages(items: UiMessage[]): UiMessage[] {
    return [...items].sort((a, b) => a.timestamp - b.timestamp)
}

function upsertSession(items: ConversationRecord[], nextItem: ConversationRecord): ConversationRecord[] {
    const exists = items.some((item) => item.session_id === nextItem.session_id)
    return sortSessions(
        exists
            ? items.map((item) => (item.session_id === nextItem.session_id ? nextItem : item))
            : [nextItem, ...items]
    )
}

function buildFallbackSession(sessionId: string, kbId: string, kbName: string | null, query: string): ConversationRecord {
    const now = new Date().toISOString()
    return {
        session_id: sessionId,
        kb_id: kbId,
        kb_name: kbName,
        title: query.slice(0, 28) || '新对话',
        status: 'active',
        preview: query.slice(0, 80),
        message_count: 2,
        created_at: now,
        updated_at: now,
        last_active_at: now,
        active_summary_id: null,
        case_profile_completeness: 'empty',
        caseProfile: null,
        messages: [],
        loaded: true,
    }
}

function resolveTargetUrl(url: string): string {
    if (!url || /^https?:\/\//.test(url) || !url.startsWith('/api/')) return url
    const hashIndex = url.indexOf('#')
    const path = hashIndex >= 0 ? url.slice(0, hashIndex) : url
    const hash = hashIndex >= 0 ? url.slice(hashIndex) : ''
    return `${resolveApiUrl(path)}${hash}`
}

function getActiveSessionStorageKey(userId: string, kbId: string): string {
    return buildScopedStorageKey(userId, `chat:${kbId}:active-session`)
}

function getDraftStorageKey(userId: string, kbId: string): string {
    return buildScopedStorageKey(userId, `chat:${kbId}:draft`)
}

function WelcomeState({ onSelect }: { onSelect: (prompt: string) => void }) {
    return (
        <Space direction="vertical" size={16} style={{ width: '100%', alignItems: 'flex-start' }}>
            <div>
                <Typography.Title level={4} style={{ marginBottom: 8 }}>
                    法律咨询工作台
                </Typography.Title>
                <Typography.Paragraph type="secondary" style={{ marginBottom: 0 }}>
                    我会优先结合当前知识库回答法律问题；如果你只是寒暄，或问题信息不足，我会先自然回应并引导你补充案情。
                </Typography.Paragraph>
            </div>
            <Space wrap>
                {CHAT_EMPTY_SUGGESTIONS.map((prompt) => (
                    <Button key={prompt} onClick={() => onSelect(prompt)}>
                        {prompt}
                    </Button>
                ))}
            </Space>
        </Space>
    )
}

interface CaseProfilePanelProps {
    profile: CaseProfile
    missingFields: CaseProfileFieldKey[]
    saveState: SaveState
    saveError: string | null
    onChange: (patch: CaseProfilePatch) => void
    onFlush: () => void
    onRetry: () => void
}

function CaseProfilePanel({ profile, missingFields, saveState, saveError, onChange, onFlush, onRetry }: CaseProfilePanelProps) {
    const missingSet = useMemo(() => new Set(missingFields), [missingFields])
    const renderLabel = useCallback(
        (fieldKey: CaseProfileFieldKey) => (
            <Typography.Text strong style={{ color: missingSet.has(fieldKey) ? '#cf1322' : undefined }}>
                {CASE_PROFILE_FIELD_LABELS[fieldKey]}
            </Typography.Text>
        ),
        [missingSet]
    )

    return (
        <Space direction="vertical" size={12} style={{ width: '100%' }}>
            <Space style={{ width: '100%', justifyContent: 'space-between' }} wrap>
                <Space wrap>
                    <Tag color={getCaseProfileTagColor(profile.completeness)}>{getCaseProfileCompletenessText(profile.completeness)}</Tag>
                    {profile.last_updated_at ? (
                        <Typography.Text type="secondary">最近保存：{new Date(profile.last_updated_at).toLocaleString('zh-CN')}</Typography.Text>
                    ) : (
                        <Typography.Text type="secondary">发送首条问题后可持续补充案情档案</Typography.Text>
                    )}
                </Space>
                <Space>
                    <Typography.Text type={saveState === 'error' ? 'danger' : 'secondary'}>{getSaveStateText(saveState)}</Typography.Text>
                    {saveState === 'error' ? (
                        <Button size="small" onClick={onRetry}>
                            重试保存
                        </Button>
                    ) : null}
                </Space>
            </Space>
            {missingFields.length ? (
                <Alert type="warning" showIcon message="还缺少这些关键信息" description={formatMissingCaseFields(missingFields)} />
            ) : null}
            {saveError ? <Alert type="error" showIcon message={saveError} /> : null}

            <Space direction="vertical" size={6} style={{ width: '100%' }}>
                {renderLabel('matter_type')}
                <Select
                    allowClear
                    value={profile.matter_type || undefined}
                    options={MATTER_TYPE_OPTIONS}
                    placeholder="选择纠纷类型"
                    onChange={(value) => onChange({ matter_type: value || null })}
                    onBlur={onFlush}
                />
            </Space>

            <Space direction="vertical" size={6} style={{ width: '100%' }}>
                {renderLabel('incident_time')}
                <Input
                    value={profile.incident_time || ''}
                    placeholder="例如：两个月前 / 2026年3月 / 2026年3月15日"
                    onChange={(event) => onChange({ incident_time: event.target.value || null })}
                    onBlur={onFlush}
                />
            </Space>

            <Space direction="vertical" size={6} style={{ width: '100%' }}>
                {renderLabel('incident_region')}
                <Input
                    value={profile.incident_region || ''}
                    placeholder="例如：深圳 / 广东深圳"
                    onChange={(event) => onChange({ incident_region: event.target.value || null })}
                    onBlur={onFlush}
                />
            </Space>

            <Space direction="vertical" size={6} style={{ width: '100%' }}>
                {renderLabel('claim_goal')}
                <Input
                    value={profile.claim_goal || ''}
                    placeholder="例如：申请赔偿 / 准备仲裁 / 投诉维权"
                    onChange={(event) => onChange({ claim_goal: event.target.value || null })}
                    onBlur={onFlush}
                />
            </Space>

            <Space direction="vertical" size={6} style={{ width: '100%' }}>
                {renderLabel('facts_summary')}
                <TextArea
                    value={profile.facts_summary || ''}
                    placeholder="补充核心事实，例如入职时间、薪资、争议经过"
                    autoSize={{ minRows: 3, maxRows: 6 }}
                    onChange={(event) => onChange({ facts_summary: event.target.value || null })}
                    onBlur={onFlush}
                />
            </Space>

            {profile.matter_type === 'labor' ? (
                <>
                    <Space direction="vertical" size={6} style={{ width: '100%' }}>
                        {renderLabel('user_role')}
                        <Select
                            allowClear
                            value={profile.user_role || undefined}
                            options={LABOR_ROLE_OPTIONS}
                            placeholder="选择身份角色"
                            onChange={(value) => onChange({ user_role: value || null })}
                            onBlur={onFlush}
                        />
                    </Space>

                    <Space direction="vertical" size={6} style={{ width: '100%' }}>
                        {renderLabel('labor.employment_status')}
                        <Select
                            allowClear
                            value={profile.labor.employment_status || undefined}
                            options={LABOR_EMPLOYMENT_OPTIONS}
                            placeholder="选择当前状态"
                            onChange={(value) => onChange({ labor: { employment_status: value || null } })}
                            onBlur={onFlush}
                        />
                    </Space>

                    <Space direction="vertical" size={6} style={{ width: '100%' }}>
                        {renderLabel('labor.contract_status')}
                        <Select
                            allowClear
                            value={profile.labor.contract_status || undefined}
                            options={LABOR_CONTRACT_OPTIONS}
                            placeholder="选择合同情况"
                            onChange={(value) => onChange({ labor: { contract_status: value || null } })}
                            onBlur={onFlush}
                        />
                    </Space>

                    <Space direction="vertical" size={6} style={{ width: '100%' }}>
                        {renderLabel('labor.salary_status')}
                        <Select
                            allowClear
                            value={profile.labor.salary_status || undefined}
                            options={LABOR_SALARY_OPTIONS}
                            placeholder="选择工资状态"
                            onChange={(value) => onChange({ labor: { salary_status: value || null } })}
                            onBlur={onFlush}
                        />
                    </Space>

                    <Space direction="vertical" size={6} style={{ width: '100%' }}>
                        {renderLabel('labor.dispute_stage')}
                        <Select
                            allowClear
                            value={profile.labor.dispute_stage || undefined}
                            options={LABOR_STAGE_OPTIONS}
                            placeholder="选择维权阶段"
                            onChange={(value) => onChange({ labor: { dispute_stage: value || null } })}
                            onBlur={onFlush}
                        />
                    </Space>
                </>
            ) : null}
        </Space>
    )
}

function ChatWorkspace() {
    const router = useRouter()
    const screens = useBreakpoint()
    const isMobile = !screens.md
    const { user, knowledgeBases, currentKnowledgeBase, currentKnowledgeBaseId, selectKnowledgeBase, logout } = useAppSession()

    const [sessions, setSessions] = useState<ConversationRecord[]>([])
    const [activeSessionId, setActiveSessionId] = useState<string | null>(null)
    const [draftMessages, setDraftMessages] = useState<UiMessage[]>([])
    const [inputValue, setInputValue] = useState('')
    const [loadingSessions, setLoadingSessions] = useState(false)
    const [streaming, setStreaming] = useState(false)
    const [citationDrawerOpen, setCitationDrawerOpen] = useState(false)
    const [citationView, setCitationView] = useState<CitationViewData | null>(null)
    const [citationLoading, setCitationLoading] = useState(false)
    const [caseProfileOpen, setCaseProfileOpen] = useState(false)
    const [caseProfileDraft, setCaseProfileDraft] = useState<CaseProfile | null>(null)
    const [caseProfileSaveState, setCaseProfileSaveState] = useState<SaveState>('idle')
    const [caseProfileSaveError, setCaseProfileSaveError] = useState<string | null>(null)
    const [highlightedFields, setHighlightedFields] = useState<CaseProfileFieldKey[]>([])

    const saveTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
    const pendingPatchRef = useRef<CaseProfilePatch | null>(null)
    const activeSessionIdRef = useRef<string | null>(null)
    activeSessionIdRef.current = activeSessionId

    const activeConversation = sessions.find((item) => item.session_id === activeSessionId) || null
    const currentMessages = activeConversation ? activeConversation.messages : draftMessages
    const currentCaseProfile = activeConversation?.caseProfile || activeConversation?.case_profile || null

    const persistDraft = useCallback(
        (value: string) => {
            if (typeof window === 'undefined' || !user?.user_id || !currentKnowledgeBaseId) return
            window.localStorage.setItem(getDraftStorageKey(user.user_id, currentKnowledgeBaseId), value)
        },
        [currentKnowledgeBaseId, user?.user_id]
    )

    const syncConversationCaseProfile = useCallback((sessionId: string, sessionPayload?: ChatSessionSummary | null, caseProfile?: CaseProfile | null) => {
        setSessions((prev) =>
            prev.map((item) =>
                item.session_id === sessionId
                    ? {
                          ...item,
                          ...(sessionPayload || {}),
                          caseProfile: caseProfile ?? sessionPayload?.case_profile ?? item.caseProfile ?? null,
                      }
                    : item
            )
        )
    }, [])

    const flushCaseProfileSave = useCallback(async () => {
        const sessionId = activeSessionIdRef.current
        const patch = pendingPatchRef.current
        if (!sessionId || !patch) return
        pendingPatchRef.current = null
        if (saveTimerRef.current) {
            clearTimeout(saveTimerRef.current)
            saveTimerRef.current = null
        }
        setCaseProfileSaveState('saving')
        setCaseProfileSaveError(null)
        try {
            const result = await patchChatSessionCaseProfile(sessionId, patch)
            syncConversationCaseProfile(sessionId, result.session, result.case_profile)
            setCaseProfileDraft(normalizeCaseProfile(result.case_profile))
            setCaseProfileSaveState('saved')
            setHighlightedFields(result.missing_fields || [])
        } catch (err: any) {
            pendingPatchRef.current = mergeCaseProfilePatch(pendingPatchRef.current, patch)
            setCaseProfileSaveState('error')
            setCaseProfileSaveError(err?.message || '案情档案保存失败')
        }
    }, [syncConversationCaseProfile])

    const scheduleCaseProfileSave = useCallback(
        (patch: CaseProfilePatch) => {
            if (!activeConversation) return
            pendingPatchRef.current = mergeCaseProfilePatch(pendingPatchRef.current, patch)
            setCaseProfileSaveState('saving')
            setCaseProfileSaveError(null)
            if (saveTimerRef.current) clearTimeout(saveTimerRef.current)
            saveTimerRef.current = setTimeout(() => {
                void flushCaseProfileSave()
            }, 600)
        },
        [activeConversation, flushCaseProfileSave]
    )

    const applySuggestedPrompt = useCallback(
        (prompt: string) => {
            setInputValue(prompt)
            persistDraft(prompt)
        },
        [persistDraft]
    )

    const hydrateCaseProfileState = useCallback((nextProfile?: CaseProfile | null) => {
        pendingPatchRef.current = null
        if (saveTimerRef.current) {
            clearTimeout(saveTimerRef.current)
            saveTimerRef.current = null
        }
        setCaseProfileDraft(nextProfile ? normalizeCaseProfile(nextProfile) : null)
        setCaseProfileSaveState('idle')
        setCaseProfileSaveError(null)
        setHighlightedFields(nextProfile?.missing_fields || [])
    }, [])

    const loadSessionDetail = useCallback(
        async (sessionId: string) => {
            const detail = await getChatSessionDetail(sessionId)
            const nextCaseProfile = detail.case_profile || detail.session.case_profile || null
            setSessions((prev) =>
                sortSessions(
                    prev.map((item) =>
                        item.session_id === sessionId
                            ? {
                                  ...item,
                                  ...detail.session,
                                  caseProfile: nextCaseProfile,
                                  messages: detail.messages.map(mapServerMessage).filter(Boolean) as UiMessage[],
                                  loaded: true,
                              }
                            : item
                    )
                )
            )
            if (activeSessionIdRef.current === sessionId) {
                hydrateCaseProfileState(nextCaseProfile)
            }
        },
        [hydrateCaseProfileState]
    )

    useEffect(() => {
        const userId = user?.user_id
        const kbId = currentKnowledgeBaseId
        if (!userId || !kbId) return
        const resolvedUserId: string = userId
        const resolvedKbId: string = kbId
        let cancelled = false

        async function bootstrapSessions() {
            setLoadingSessions(true)
            setSessions([])
            setActiveSessionId(null)
            setDraftMessages([])
            hydrateCaseProfileState(null)
            try {
                const storedDraft = window.localStorage.getItem(getDraftStorageKey(resolvedUserId, resolvedKbId)) || ''
                setInputValue(storedDraft)
                const listed = await listChatSessions(resolvedKbId)
                if (cancelled) return
                const nextSessions = sortSessions(
                    (listed.items || []).map((session) => ({
                        ...session,
                        caseProfile: session.case_profile || null,
                        messages: [],
                        loaded: false,
                    }))
                )
                setSessions(nextSessions)
                const storedActive = window.localStorage.getItem(getActiveSessionStorageKey(resolvedUserId, resolvedKbId))
                const nextActive =
                    nextSessions.find((item) => item.session_id === storedActive)?.session_id ||
                    nextSessions[0]?.session_id ||
                    null
                setActiveSessionId(nextActive)
                if (nextActive) {
                    await loadSessionDetail(nextActive)
                }
            } catch (err: any) {
                message.error(err?.message || '加载会话失败')
            } finally {
                if (!cancelled) setLoadingSessions(false)
            }
        }

        void bootstrapSessions()
        return () => {
            cancelled = true
        }
    }, [currentKnowledgeBaseId, hydrateCaseProfileState, loadSessionDetail, user?.user_id])

    useEffect(() => {
        const userId = user?.user_id
        const kbId = currentKnowledgeBaseId
        if (!userId || !kbId) return
        const activeKey = getActiveSessionStorageKey(userId, kbId)
        if (activeSessionId) {
            window.localStorage.setItem(activeKey, activeSessionId)
        } else {
            window.localStorage.removeItem(activeKey)
        }
    }, [activeSessionId, currentKnowledgeBaseId, user?.user_id])

    useEffect(() => {
        if (!activeConversation) {
            hydrateCaseProfileState(null)
            return
        }
        hydrateCaseProfileState(currentCaseProfile)
    }, [activeConversation?.session_id, currentCaseProfile?.last_updated_at, hydrateCaseProfileState, currentCaseProfile])

    useEffect(() => {
        return () => {
            if (saveTimerRef.current) clearTimeout(saveTimerRef.current)
        }
    }, [])

    const openCaseProfile = useCallback((fields?: CaseProfileFieldKey[]) => {
        if (fields?.length) setHighlightedFields(fields)
        setCaseProfileOpen(true)
    }, [])

    const handleCaseProfileChange = useCallback(
        (patch: CaseProfilePatch) => {
            if (!caseProfileDraft || !activeConversation) return
            setCaseProfileDraft((prev) => (prev ? applyCaseProfilePatch(prev, patch) : prev))
            scheduleCaseProfileSave(patch)
        },
        [activeConversation, caseProfileDraft, scheduleCaseProfileSave]
    )

    async function handleSwitchKnowledgeBase(kbId: string) {
        if (streaming) {
            message.warning('当前正在流式生成，先等它结束')
            return
        }
        selectKnowledgeBase(kbId)
    }

    async function handleSelectSession(sessionId: string) {
        if (streaming && sessionId !== activeSessionId) {
            message.warning('当前正在流式生成，暂时不能切换会话')
            return
        }
        setActiveSessionId(sessionId)
        const target = sessions.find((item) => item.session_id === sessionId)
        if (target && !target.loaded) {
            try {
                await loadSessionDetail(sessionId)
            } catch (err: any) {
                message.error(err?.message || '加载会话详情失败')
            }
        } else {
            hydrateCaseProfileState(target?.caseProfile || null)
        }
    }

    async function handleDeleteSession(sessionId: string) {
        if (streaming && sessionId === activeSessionId) {
            message.warning('当前正在流式生成，不能删除这个会话')
            return
        }
        try {
            await deleteChatSession(sessionId)
            const remaining = sessions.filter((item) => item.session_id !== sessionId)
            setSessions(sortSessions(remaining))
            if (activeSessionId === sessionId) {
                const nextSessionId = remaining[0]?.session_id || null
                setActiveSessionId(nextSessionId)
                if (nextSessionId) {
                    await loadSessionDetail(nextSessionId)
                } else {
                    hydrateCaseProfileState(null)
                }
            }
        } catch (err: any) {
            message.error(err?.message || '删除会话失败')
        }
    }

    async function handleViewCitation(citationId: string) {
        setCitationDrawerOpen(true)
        setCitationLoading(true)
        try {
            setCitationView(await getCitationView(citationId))
        } catch (err: any) {
            message.error(err?.message || '加载引用失败')
        } finally {
            setCitationLoading(false)
        }
    }

    async function handleOpenCitation(citation: CitationItem) {
        try {
            const target = await getCitationOpenTarget(citation.citation_id)
            window.open(resolveTargetUrl(target.url), '_blank', 'noopener,noreferrer')
        } catch (err: any) {
            message.error(err?.message || '打开原文失败')
        }
    }

    function shouldExpandCaseProfile(fields?: CaseProfileFieldKey[]) {
        return Boolean(fields && fields.length > 0)
    }

    function buildMetadataUpdate(
        realAssistantId: string,
        optimisticAssistantId: string,
        payload: {
            intent?: ChatIntent
            response_mode?: ChatResponseMode
            evidence_count?: number
            missing_case_fields?: CaseProfileFieldKey[]
            follow_up_fields?: CaseProfileFieldKey[]
        }
    ) {
        return (msg: UiMessage): UiMessage =>
            msg.id === realAssistantId || msg.id === optimisticAssistantId
                ? {
                      ...msg,
                      id: realAssistantId,
                      intent: payload.intent,
                      responseMode: payload.response_mode,
                      evidenceCount: payload.evidence_count,
                      missingCaseFields: payload.missing_case_fields,
                      followUpFields: payload.follow_up_fields,
                  }
                : msg
    }

    async function handleSend() {
        if (!user?.user_id || !currentKnowledgeBaseId) return
        const query = inputValue.trim()
        if (!query || streaming) return

        const requestId = `req_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`
        const optimisticUserId = `temp_user_${requestId}`
        const optimisticAssistantId = `temp_assistant_${requestId}`
        const baseTimestamp = Date.now()
        const optimisticMessages: UiMessage[] = [
            ...currentMessages,
            {
                id: optimisticUserId,
                role: 'user',
                content: query,
                requestId,
                status: 'completed',
                timestamp: baseTimestamp,
            },
            {
                id: optimisticAssistantId,
                role: 'assistant',
                content: '',
                requestId,
                status: 'streaming',
                timestamp: baseTimestamp + 1,
            },
        ]

        setStreaming(true)
        setInputValue('')
        persistDraft('')

        if (activeSessionId) {
            const currentSession = activeConversation
            if (!currentSession) {
                setStreaming(false)
                return
            }
            setSessions((prev) => upsertSession(prev, { ...currentSession, messages: optimisticMessages, loaded: true }))

            let realUserId = optimisticUserId
            let realAssistantId = optimisticAssistantId
            try {
                await chatSessionMessageStream(
                    activeSessionId,
                    { query, request_id: requestId },
                    {
                        onMetadata: (payload) => {
                            realUserId = payload.user_message_id || realUserId
                            realAssistantId = payload.assistant_message_id || realAssistantId
                            if (shouldExpandCaseProfile(payload.follow_up_fields || payload.missing_case_fields)) {
                                openCaseProfile(payload.follow_up_fields || payload.missing_case_fields)
                            }
                            if (payload.session || payload.case_profile) {
                                syncConversationCaseProfile(activeSessionId, payload.session || undefined, payload.case_profile || null)
                            }
                            setSessions((prev) =>
                                prev.map((item) =>
                                    item.session_id === activeSessionId
                                        ? {
                                              ...item,
                                              ...(payload.session || {}),
                                              caseProfile: payload.case_profile ?? payload.session?.case_profile ?? item.caseProfile ?? null,
                                              messages: item.messages
                                                  .map((msg) => (msg.id === optimisticUserId ? { ...msg, id: realUserId } : msg))
                                                  .map(buildMetadataUpdate(realAssistantId, optimisticAssistantId, payload)),
                                          }
                                        : item
                                )
                            )
                        },
                        onToken: (token) => {
                            setSessions((prev) =>
                                prev.map((item) =>
                                    item.session_id === activeSessionId
                                        ? {
                                              ...item,
                                              messages: item.messages.map((msg) =>
                                                  msg.id === realAssistantId || msg.id === optimisticAssistantId
                                                      ? { ...msg, id: realAssistantId, content: msg.content + token }
                                                      : msg
                                              ),
                                          }
                                        : item
                                )
                            )
                        },
                        onDone: async (payload) => {
                            if (payload.case_profile) {
                                setCaseProfileDraft(normalizeCaseProfile(payload.case_profile))
                            }
                            if (shouldExpandCaseProfile(payload.follow_up_fields || payload.missing_case_fields)) {
                                openCaseProfile(payload.follow_up_fields || payload.missing_case_fields)
                            }
                            await loadSessionDetail(activeSessionId)
                        },
                        onError: (errMsg) => {
                            setSessions((prev) =>
                                prev.map((item) =>
                                    item.session_id === activeSessionId
                                        ? {
                                              ...item,
                                              messages: item.messages.map((msg) =>
                                                  msg.id === realAssistantId || msg.id === optimisticAssistantId
                                                      ? { ...msg, id: realAssistantId, status: 'error', content: msg.content || errMsg }
                                                      : msg
                                              ),
                                          }
                                        : item
                                )
                            )
                        },
                    }
                )
            } catch (err: any) {
                message.error(err?.message || '发送失败')
            } finally {
                setStreaming(false)
            }
            return
        }

        setDraftMessages(optimisticMessages)
        let createdSessionId = ''
        let realUserId = optimisticUserId
        let realAssistantId = optimisticAssistantId

        try {
            await chatCompletionStream(
                { kb_id: currentKnowledgeBaseId, query, request_id: requestId },
                {
                    onMetadata: (payload) => {
                        createdSessionId = payload.session_id
                        realUserId = payload.user_message_id || realUserId
                        realAssistantId = payload.assistant_message_id || realAssistantId
                        const summary =
                            payload.session ||
                            buildFallbackSession(createdSessionId, currentKnowledgeBaseId, currentKnowledgeBase?.name || null, query)
                        const mappedMessages = optimisticMessages
                            .map((item) => (item.id === optimisticUserId ? { ...item, id: realUserId } : item))
                            .map(buildMetadataUpdate(realAssistantId, optimisticAssistantId, payload))
                        setSessions((prev) =>
                            upsertSession(prev, {
                                ...(summary as ConversationRecord),
                                caseProfile: payload.case_profile ?? summary.case_profile ?? null,
                                messages: mappedMessages,
                                loaded: true,
                            })
                        )
                        setActiveSessionId(createdSessionId)
                        setDraftMessages([])
                        if (payload.case_profile) {
                            hydrateCaseProfileState(payload.case_profile)
                        }
                        if (shouldExpandCaseProfile(payload.follow_up_fields || payload.missing_case_fields)) {
                            openCaseProfile(payload.follow_up_fields || payload.missing_case_fields)
                        }
                    },
                    onToken: (token) => {
                        if (!createdSessionId) {
                            setDraftMessages((prev) =>
                                prev.map((msg) => (msg.id === optimisticAssistantId ? { ...msg, content: msg.content + token } : msg))
                            )
                            return
                        }
                        setSessions((prev) =>
                            prev.map((item) =>
                                item.session_id === createdSessionId
                                    ? {
                                          ...item,
                                          messages: item.messages.map((msg) =>
                                              msg.id === realAssistantId || msg.id === optimisticAssistantId
                                                  ? { ...msg, id: realAssistantId, content: msg.content + token }
                                                  : msg
                                          ),
                                      }
                                    : item
                            )
                        )
                    },
                    onDone: async (payload) => {
                        if (payload.case_profile) {
                            hydrateCaseProfileState(payload.case_profile)
                        }
                        if (shouldExpandCaseProfile(payload.follow_up_fields || payload.missing_case_fields)) {
                            openCaseProfile(payload.follow_up_fields || payload.missing_case_fields)
                        }
                        if (payload.session_id) {
                            await loadSessionDetail(payload.session_id)
                        }
                    },
                    onError: (errMsg) => {
                        if (!createdSessionId) {
                            setDraftMessages((prev) =>
                                prev.map((msg) => (msg.id === optimisticAssistantId ? { ...msg, status: 'error', content: errMsg } : msg))
                            )
                            return
                        }
                        setSessions((prev) =>
                            prev.map((item) =>
                                item.session_id === createdSessionId
                                    ? {
                                          ...item,
                                          messages: item.messages.map((msg) =>
                                              msg.id === realAssistantId || msg.id === optimisticAssistantId
                                                  ? { ...msg, id: realAssistantId, status: 'error', content: msg.content || errMsg }
                                                  : msg
                                          ),
                                      }
                                    : item
                            )
                        )
                    },
                }
            )
        } catch (err: any) {
            message.error(err?.message || '发送失败')
        } finally {
            setStreaming(false)
        }
    }

    async function handleLogout() {
        await logout()
        router.replace('/login')
    }

    const caseProfileSummaryText = activeConversation
        ? getCaseProfileCompletenessText(currentCaseProfile?.completeness || activeConversation.case_profile_completeness)
        : null
    const hiddenCaseProfileNotice =
        activeConversation && !caseProfileOpen && highlightedFields.length ? formatMissingCaseFields(highlightedFields) : null

    const caseProfilePanel =
        activeConversation && caseProfileDraft ? (
            <CaseProfilePanel
                profile={caseProfileDraft}
                missingFields={highlightedFields}
                saveState={caseProfileSaveState}
                saveError={caseProfileSaveError}
                onChange={handleCaseProfileChange}
                onFlush={() => void flushCaseProfileSave()}
                onRetry={() => void flushCaseProfileSave()}
            />
        ) : null

    return (
        <Layout style={{ minHeight: '100vh' }}>
            <Sider width={320} theme="light" style={{ borderRight: '1px solid #f0f0f0', padding: 16 }}>
                <Space direction="vertical" size={16} style={{ width: '100%' }}>
                    <div>
                        <Typography.Title level={4} style={{ marginBottom: 4 }}>
                            聊天工作台
                        </Typography.Title>
                        <Typography.Text type="secondary">{user?.display_name || user?.email}</Typography.Text>
                    </div>
                    <Select
                        value={currentKnowledgeBaseId || undefined}
                        onChange={handleSwitchKnowledgeBase}
                        disabled={streaming}
                        options={knowledgeBases.map((kb) => ({
                            value: kb.kb_id,
                            label: `${kb.name}${kb.visibility === 'system' ? '（系统）' : ''}`,
                        }))}
                    />
                    <Button onClick={() => setActiveSessionId(null)} disabled={streaming}>
                        新建对话
                    </Button>
                    <List
                        bordered
                        loading={loadingSessions}
                        dataSource={sessions}
                        locale={{ emptyText: <Empty description="当前知识库还没有会话" /> }}
                        renderItem={(item) => (
                            <List.Item
                                actions={[
                                    <Button key="delete" type="link" danger onClick={() => void handleDeleteSession(item.session_id)}>
                                        删除
                                    </Button>,
                                ]}
                                style={{
                                    cursor: 'pointer',
                                    background: item.session_id === activeSessionId ? '#f5f5f5' : undefined,
                                }}
                                onClick={() => void handleSelectSession(item.session_id)}
                            >
                                <List.Item.Meta
                                    title={
                                        <Space wrap>
                                            <span>{item.title}</span>
                                            {item.case_profile_completeness ? (
                                                <Tag color={getCaseProfileTagColor(item.case_profile_completeness)}>
                                                    {getCaseProfileCompletenessText(item.case_profile_completeness)}
                                                </Tag>
                                            ) : null}
                                        </Space>
                                    }
                                    description={
                                        <Space direction="vertical" size={0}>
                                            <Typography.Text type="secondary">{item.preview || '空白会话'}</Typography.Text>
                                            <Typography.Text type="secondary">
                                                {new Date(item.updated_at).toLocaleString('zh-CN')}
                                            </Typography.Text>
                                        </Space>
                                    }
                                />
                            </List.Item>
                        )}
                    />
                </Space>
            </Sider>
            <Layout>
                <Header
                    style={{
                        background: '#fff',
                        borderBottom: '1px solid #f0f0f0',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        paddingInline: 24,
                    }}
                >
                    <div>
                        <Typography.Title level={4} style={{ margin: 0 }}>
                            {currentKnowledgeBase?.name || '未选择知识库'}
                        </Typography.Title>
                        <Typography.Text type="secondary">
                            {currentKnowledgeBase?.visibility === 'system' ? '系统共享知识库' : '私有知识库'}
                        </Typography.Text>
                    </div>
                    <Space>
                        <Button onClick={() => router.push('/knowledge')}>知识库管理</Button>
                        <Button icon={<LogoutOutlined />} onClick={() => void handleLogout()}>
                            退出登录
                        </Button>
                    </Space>
                </Header>
                <Content style={{ padding: 24, display: 'flex', flexDirection: 'column', gap: 16 }}>
                    {activeConversation ? (
                        <div style={{ background: '#fff', border: '1px solid #f0f0f0', borderRadius: 8, padding: 16 }}>
                            <Space style={{ width: '100%', justifyContent: 'space-between' }} wrap>
                                <Space wrap>
                                    <Typography.Text strong>案情档案</Typography.Text>
                                    <Tag color={getCaseProfileTagColor(currentCaseProfile?.completeness || activeConversation.case_profile_completeness)}>
                                        {caseProfileSummaryText}
                                    </Tag>
                                </Space>
                                <Button onClick={() => setCaseProfileOpen(true)}>补充案情</Button>
                            </Space>
                            {hiddenCaseProfileNotice ? (
                                <Typography.Text type="secondary" style={{ display: 'block', marginTop: 8 }}>
                                    当前还缺少：{hiddenCaseProfileNotice}
                                </Typography.Text>
                            ) : null}
                            {!isMobile && caseProfileOpen ? <div style={{ marginTop: 16 }}>{caseProfilePanel}</div> : null}
                        </div>
                    ) : null}

                    <div
                        style={{
                            flex: 1,
                            minHeight: 0,
                            background: '#fff',
                            border: '1px solid #f0f0f0',
                            borderRadius: 8,
                            padding: 16,
                            overflow: 'auto',
                        }}
                    >
                        {loadingSessions ? (
                            <div style={{ minHeight: 320, display: 'grid', placeItems: 'center' }}>
                                <Spin size="large" />
                            </div>
                        ) : currentMessages.length === 0 ? (
                            <WelcomeState onSelect={applySuggestedPrompt} />
                        ) : (
                            <Space direction="vertical" size={16} style={{ width: '100%' }}>
                                {sortMessages(currentMessages).map((msg) => (
                                    <div
                                        key={msg.id}
                                        style={{
                                            alignSelf: msg.role === 'user' ? 'flex-end' : 'stretch',
                                            background: msg.role === 'user' ? '#1677ff' : '#fafafa',
                                            color: msg.role === 'user' ? '#fff' : '#111',
                                            borderRadius: 12,
                                            padding: 16,
                                        }}
                                    >
                                        {msg.role === 'assistant' ? (
                                            <>
                                                <div
                                                    dangerouslySetInnerHTML={{
                                                        __html: md.render(msg.content || (msg.status === 'streaming' ? '...' : '')),
                                                    }}
                                                />
                                                {getResponseModeNotice(msg.responseMode, msg.evidenceCount) ? (
                                                    <Typography.Text type="secondary" style={{ display: 'block', marginTop: 8 }}>
                                                        {getResponseModeNotice(msg.responseMode, msg.evidenceCount)}
                                                    </Typography.Text>
                                                ) : null}
                                                {msg.responseMode === 'clarify' && formatMissingCaseFields(msg.followUpFields || msg.missingCaseFields) ? (
                                                    <Button
                                                        type="link"
                                                        size="small"
                                                        style={{ paddingInline: 0, marginTop: 8 }}
                                                        onClick={() => openCaseProfile(msg.followUpFields || msg.missingCaseFields)}
                                                    >
                                                        去补充：{formatMissingCaseFields(msg.followUpFields || msg.missingCaseFields)}
                                                    </Button>
                                                ) : null}
                                                {msg.citations?.length ? (
                                                    <Space direction="vertical" size={8} style={{ width: '100%', marginTop: 12 }}>
                                                        {msg.citations.map((citation) => (
                                                            <div key={citation.citation_id} style={{ border: '1px solid #f0f0f0', borderRadius: 8, padding: 12 }}>
                                                                <Typography.Text strong>{citation.source.title}</Typography.Text>
                                                                <Typography.Paragraph style={{ marginTop: 8, marginBottom: 8 }}>
                                                                    {citation.snippet}
                                                                </Typography.Paragraph>
                                                                <Space>
                                                                    <Button size="small" onClick={() => void handleViewCitation(citation.citation_id)}>
                                                                        查看摘录
                                                                    </Button>
                                                                    <Button size="small" onClick={() => void handleOpenCitation(citation)}>
                                                                        打开原文
                                                                    </Button>
                                                                </Space>
                                                            </div>
                                                        ))}
                                                    </Space>
                                                ) : null}
                                            </>
                                        ) : (
                                            <Typography.Text style={{ color: '#fff' }}>{msg.content}</Typography.Text>
                                        )}
                                    </div>
                                ))}
                            </Space>
                        )}
                    </div>
                    <div style={{ background: '#fff', border: '1px solid #f0f0f0', borderRadius: 8, padding: 16 }}>
                        <Space direction="vertical" size={12} style={{ width: '100%' }}>
                            <Typography.Text type="secondary">
                                {streaming
                                    ? '正在生成回答，暂时不能切换知识库或会话。'
                                    : '法律问题会优先检索当前知识库；寒暄或信息不足的问题会先直接回应或引导你补充案情。'}
                            </Typography.Text>
                            {!activeConversation ? (
                                <Typography.Text type="secondary">发送第一条问题后，就能继续补充结构化案情档案。</Typography.Text>
                            ) : null}
                            <TextArea
                                value={inputValue}
                                onChange={(event) => {
                                    setInputValue(event.target.value)
                                    persistDraft(event.target.value)
                                }}
                                onPressEnter={(event) => {
                                    if (!event.shiftKey) {
                                        event.preventDefault()
                                        void handleSend()
                                    }
                                }}
                                placeholder="输入问题，回车发送，Shift + Enter 换行"
                                autoSize={{ minRows: 3, maxRows: 8 }}
                                disabled={streaming || !currentKnowledgeBaseId}
                            />
                            <Space style={{ width: '100%', justifyContent: 'space-between' }}>
                                <Typography.Text type="secondary">
                                    {activeConversation ? `当前会话：${activeConversation.title}` : '新问题会自动创建会话'}
                                </Typography.Text>
                                <Button type="primary" onClick={() => void handleSend()} disabled={!inputValue.trim() || streaming || !currentKnowledgeBaseId}>
                                    发送
                                </Button>
                            </Space>
                        </Space>
                    </div>
                </Content>
            </Layout>

            <Drawer title="案情档案" open={isMobile && caseProfileOpen} onClose={() => setCaseProfileOpen(false)} width={420}>
                {caseProfilePanel || <Empty description="当前还没有可编辑的案情档案" />}
            </Drawer>

            <Drawer
                title="引用摘录"
                open={citationDrawerOpen}
                onClose={() => {
                    setCitationDrawerOpen(false)
                    setCitationView(null)
                }}
                width={560}
            >
                {citationLoading ? (
                    <div style={{ minHeight: 240, display: 'grid', placeItems: 'center' }}>
                        <Spin />
                    </div>
                ) : citationView ? (
                    <Typography.Paragraph style={{ whiteSpace: 'pre-wrap' }}>{citationView.context_text}</Typography.Paragraph>
                ) : (
                    <Empty description="暂无引用内容" />
                )}
            </Drawer>
        </Layout>
    )
}

export default function ChatPage() {
    return (
        <AuthGuard>
            <ChatWorkspace />
        </AuthGuard>
    )
}
