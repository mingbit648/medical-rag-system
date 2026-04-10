'use client'

import { motion, AnimatePresence } from 'framer-motion'
import { 
    AlertCircle, Briefcase, ChevronRight, FileText, Loader2, LogOut, 
    Scale, Send, ShieldAlert, LayoutDashboard, PanelRightClose,
    Check, Cloud, Clock
} from 'lucide-react'
import { cn } from '@/lib/utils'
import MarkdownIt from 'markdown-it'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Badge } from '@/components/ui/badge'
import { Alert as ShadcnAlert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Sheet, SheetContent, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import { Dialog, DialogContent } from '@/components/ui/dialog'
import { Select as ShadcnSelect, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Card, CardContent } from '@/components/ui/card'
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip'
import { SidebarMobileTrigger } from '@/components/SidebarMobileTrigger'
import { ChatSidebarPanel } from '@/components/chat/ChatSidebarPanel'
import { toast } from '@/hooks/use-toast'
import { useSidebar } from '@/lib/context/sidebar-context'
import { useRouter } from 'next/navigation'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import AuthGuard from '@/components/AuthGuard'
import {
    type ActionPlanStep,
    type ArtifactType,
    type CaseArtifactDetail,
    type CaseArtifactSection,
    chatCompletionStream,
    chatSessionMessageStream,
    generateChatSessionArtifact,
    type CompensationSummary,
    type CaseWorkbenchData,
    deleteChatSession,
    type EvidenceChecklistItem,
    type EvidenceMatrixItem,
    getChatSessionArtifact,
    getChatSessionDetail,
    getCitationOpenTarget,
    getCitationView,
    getSystemHealth,
    listChatSessions,
    patchChatSessionArtifact,
    patchChatSessionCaseProfile,
    patchChatSessionCaseWorkbench,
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
    putChatSessionEvidenceMatrix,
    type SystemHealthResponse,
    type WorkflowStage,
} from '@/lib/api/legalRag'
import { resolveApiUrl } from '@/lib/api/client'
import CaseWorkbenchPanel from '@/components/cases/CaseWorkbenchPanel'
import {
    CASE_PROFILE_FIELD_LABELS,
    CHAT_EMPTY_SUGGESTIONS,
    WORKFLOW_STAGE_ORDER,
    applyAssistantMessagePayload,
    buildConsultationMemoFilename,
    buildConsultationMemoText,
    formatMissingCaseFields,
    getCaseProfileCompletenessText,
    getResponseModeNotice,
    getWorkflowStageLabel,
} from '@/lib/chat/sessionState'
import { buildScopedStorageKey, useAppSession } from '@/lib/session/AppSessionProvider'
import { useIsMobile } from '@/lib/hooks/useMediaQuery'

// Polyfills to keep massive file happy while we refactor UI
const message = { 
    error: (s:string) => toast({variant:'destructive', description:s}), 
    success: (s:string)=>toast({description:s}),
    warning: (s:string)=>toast({description:s})
}
const Spin = ({size}:any) => <Loader2 className={`animate-spin ${size==='large'?'w-8 h-8 text-primary':'w-4 h-4'}`} />
const Empty = ({description}:any) => <div className="p-8 text-center text-muted-foreground">{description}</div>
const Grid = { useBreakpoint: () => {
    const isClient = typeof window !== 'undefined';
    return { md: isClient ? window.innerWidth >= 768 : true };
} }

const Alert = ({type, variant, className, message, description, showIcon, children}:any) => {
    const isDestructive = type === 'error' || variant === 'destructive';
    const isSuccess = type === 'success';
    const isWarning = type === 'warning';
    return (
        <ShadcnAlert variant={isDestructive?'destructive':'default'} className={className || (isSuccess?'bg-green-50 text-green-800 border-green-200':isWarning?'bg-yellow-50 text-yellow-800 border-yellow-200':'')} >
            {(showIcon) && <AlertCircle className="h-4 w-4" />}
            {message && <AlertTitle>{message}</AlertTitle>}
            {description && <AlertDescription>{description}</AlertDescription>}
            {children}
        </ShadcnAlert>
    )
}

const Layout = ({children, style}:any) => <div className="flex h-screen bg-background overflow-hidden w-full flex-col md:flex-row" style={style}>{children}</div>
const Sider = ({children, width, style}:any) => <div className="hidden md:flex flex-shrink-0 bg-background/80 backdrop-blur-xl border-r border-border flex-col relative z-20" style={{width, ...style}}>{children}</div>
const Content = ({children, style}:any) => <div className="flex-1 flex flex-col min-w-0 bg-[#fbfbfd] relative lg:px-12 md:py-6" style={style}>{children}</div>
const Header = ({children, style}:any) => <header className="h-[68px] flex-shrink-0 flex items-center justify-between px-6 border-b border-border bg-background/60 backdrop-blur-2xl sticky top-0 z-10" style={style}>{children}</header>
const Space = ({children, wrap, direction, size, style}:any) => <div className={`flex ${direction==='vertical'?'flex-col':''} ${wrap?'flex-wrap':''} gap-3`} style={style}>{children}</div>
const Tag = ({children, color}:any) => <Badge variant={color==='success'?'default':color==='processing'?'secondary':'outline'}>{children}</Badge>
const Typography = {
    Title: ({children, level, style}:any) => {
        const Cmp = `h${level||1}` as any; 
        return <Cmp className="font-semibold tracking-tight text-foreground" style={style}>{children}</Cmp>
    },
    Text: ({children, type, strong, style}:any) => <span className={`${type==='secondary'?'text-muted-foreground':''} ${type==='danger'?'text-destructive':''} ${strong?'font-semibold':''} text-sm`} style={style}>{children}</span>,
    Paragraph: ({children, type, style}:any) => <p className={`${type==='secondary'?'text-muted-foreground':''} text-sm leading-relaxed`} style={style}>{children}</p>
}
const Drawer = ({title, open, onClose, children, width}:any) => (
    <Sheet open={open} onOpenChange={(o)=>!o&&onClose()}>
        <SheetContent style={{width, maxWidth:'100%'}}>
            <SheetHeader className="mb-6">
                <SheetTitle>{title}</SheetTitle>
            </SheetHeader>
            <ScrollArea className="h-[calc(100vh-100px)]">{children}</ScrollArea>
        </SheetContent>
    </Sheet>
)
const Select = ({value, onChange, onBlur, options, disabled, allowClear, placeholder}:any) => (
    <ShadcnSelect value={value} onValueChange={(v)=>{onChange(v);if(onBlur)onBlur();}} disabled={disabled}>
        <SelectTrigger className="w-full bg-white/50 backdrop-blur-sm transition-all shadow-sm">
            <SelectValue placeholder={placeholder} />
        </SelectTrigger>
        <SelectContent>
            {options?.map((o:any)=><SelectItem key={o.value} value={o.value}>{o.label}</SelectItem>)}
        </SelectContent>
    </ShadcnSelect>
)
const List = ({dataSource, renderItem, bordered, locale, size}:any) => {
    if(!dataSource?.length) return locale?.emptyText || null;
    return <ul className={`flex flex-col gap-2 ${bordered?'p-2 border rounded-lg':''}`}>{dataSource.map((item:any, i:number)=><li key={i}>{renderItem(item)}</li>)}</ul>;
}
const ListItem = ({children, actions, onClick, style}:any) => (
    <div onClick={onClick} className={`flex items-center justify-between p-3 rounded-lg hover:bg-black/5 transition-colors group ${onClick?'cursor-pointer':''}`} style={style}>
        <div className="flex-1 min-w-0">{children}</div>
        {actions&&<div className="flex-shrink-0 opacity-0 group-hover:opacity-100 transition-opacity ml-4 z-10">{actions}</div>}
    </div>
)
const ListItemMeta = ({title, description}:any) => (
    <div className="flex flex-col gap-1"><div className="font-medium text-sm truncate">{title}</div><div className="text-xs text-muted-foreground line-clamp-2">{description}</div></div>
)
const Steps = ({current, items}:any) => (
    <div className="flex items-center gap-2 mb-4 w-full overflow-x-auto pb-2 scrollbar-hide">
        {items.map((item:any, i:number) => (
            <div key={i} className="flex items-center gap-2 flex-shrink-0">
                <div className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-semibold ${i<current?'bg-primary text-white':i===current?'bg-primary/20 text-primary border border-primary':'bg-muted text-muted-foreground'}`}>{i+1}</div>
                <span className={`text-sm ${i===current?'font-medium text-foreground':'text-muted-foreground'}`}>{item.title}</span>
                {i < items.length-1 && <ChevronRight className="w-4 h-4 text-muted-foreground/40 mx-1" />}
            </div>
        ))}
    </div>
)
const TextArea = ({value, onChange, onPressEnter, placeholder, disabled}:any) => (
    <Textarea 
        value={value} 
        onChange={onChange} 
        onKeyDown={(e)=>{if(e.key==='Enter'&&onPressEnter)onPressEnter(e)}} 
        placeholder={placeholder} 
        disabled={disabled}
        className="min-h-[100px] resize-none bg-white/60 backdrop-blur-md shadow-sm border-white/20 focus-visible:ring-primary/40 text-[15px]" 
    />
)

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
    workflowStage?: WorkflowStage
    identifiedIssues?: string[]
    canEstimateCompensation?: boolean
    compensationSummary?: CompensationSummary | null
    evidenceChecklist?: EvidenceChecklistItem[]
    actionPlan?: ActionPlanStep[]
    consultationSummary?: string | null
    status: 'streaming' | 'completed' | 'error'
    timestamp: number
}

interface ConversationRecord extends ChatSessionSummary {
    messages: UiMessage[]
    loaded: boolean
    caseProfile?: CaseProfile | null
    caseWorkbench?: CaseWorkbenchData | null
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

const LABOR_SOCIAL_INSURANCE_OPTIONS = [
    { value: 'paid', label: '已缴社保' },
    { value: 'unpaid', label: '未缴社保' },
    { value: 'partial', label: '社保不完整' },
    { value: 'unknown', label: '待确认' },
]

const LABOR_WAGE_ARREARS_OPTIONS = [
    { value: 'owed', label: '存在欠薪' },
    { value: 'none', label: '暂无欠薪' },
    { value: 'unknown', label: '待确认' },
]

const LABOR_OVERTIME_OPTIONS = [
    { value: 'yes', label: '有加班争议' },
    { value: 'no', label: '无加班争议' },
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
            employment_start_date: null,
            termination_date: null,
            avg_month_salary: null,
            termination_reason: null,
            social_insurance_status: null,
            wage_arrears_status: null,
            wage_arrears_amount_or_months: null,
            overtime_dispute: null,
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
        missingCaseFields: item.meta_json?.missing_case_fields,
        followUpFields: item.meta_json?.follow_up_fields,
        workflowStage: item.meta_json?.workflow_stage,
        identifiedIssues: item.meta_json?.identified_issues,
        canEstimateCompensation: item.meta_json?.can_estimate_compensation,
        compensationSummary: item.meta_json?.compensation_summary,
        evidenceChecklist: item.meta_json?.evidence_checklist,
        actionPlan: item.meta_json?.action_plan,
        consultationSummary: item.meta_json?.consultation_summary,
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
        caseWorkbench: null,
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
        <div className="mx-auto flex w-full max-w-4xl flex-col items-center justify-center gap-8 text-center">
            <div className="space-y-4">
                <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-slate-400">Smart Legal Workspace</p>
                <h2 className="text-[2.6rem] font-semibold tracking-[-0.06em] text-slate-950">下午好，有什么法律问题需要帮助？</h2>
                <p className="mx-auto max-w-2xl text-sm leading-8 text-slate-500">
                    我会优先结合当前知识库中的劳动争议材料回答问题；如果信息不足，也会先提示你补充案情，再继续进入案件工作台。
                </p>
            </div>

            <div className="grid w-full gap-4 md:grid-cols-3">
                {CHAT_EMPTY_SUGGESTIONS.map((prompt) => (
                    <button
                        key={prompt}
                        type="button"
                        onClick={() => onSelect(prompt)}
                        className="rounded-[28px] border border-white/80 bg-white/78 px-5 py-6 text-left shadow-[0_20px_50px_rgba(15,23,42,0.06)] transition hover:-translate-y-0.5 hover:shadow-[0_28px_64px_rgba(15,23,42,0.08)]"
                    >
                        <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-2xl bg-blue-50 text-[#0b62d6]">
                            <FileText className="h-4.5 w-4.5" />
                        </div>
                        <p className="text-base font-semibold tracking-[-0.03em] text-slate-950">{prompt}</p>
                        <p className="mt-2 text-xs leading-6 text-slate-500">
                            直接填入输入框，并继续在当前知识库上下文里发起咨询。
                        </p>
                    </button>
                ))}
            </div>
        </div>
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
    
    // iOS Settings Group Component
    const SettingsGroup = useCallback(({ title, children }: any) => (
        <div className="mb-6 last:mb-0">
            {title && <div className="text-[11px] font-black uppercase tracking-[0.1em] text-slate-400 mb-2 px-3">{title}</div>}
            <div className="bg-white rounded-[20px] border border-slate-100/80 overflow-hidden divide-y divide-slate-50 shadow-[0_2px_10px_-4px_rgba(0,0,0,0.02)]">
                {children}
            </div>
        </div>
    ), [])

    const SettingsRow = useCallback(({ fieldKey, children }: { fieldKey: CaseProfileFieldKey; children: React.ReactNode }) => {
        const isMissing = missingSet.has(fieldKey)
        return (
            <div className="flex items-center justify-between px-4 py-3 transition-colors hover:bg-slate-50/50 relative">
                {isMissing && <div className="absolute left-1.5 w-1.5 h-1.5 rounded-full bg-red-500 shadow-[0_0_8px_rgba(239,68,68,0.6)] animate-pulse" />}
                <div className={cn("text-[13px] font-medium min-w-[70px]", isMissing ? "text-red-500 pl-1" : "text-slate-700")}>
                    {CASE_PROFILE_FIELD_LABELS[fieldKey]}
                </div>
                <div className="flex-1 flex justify-end min-w-0 transition-opacity">
                    {children}
                </div>
            </div>
        )
    }, [missingSet])

    const SettingsTextarea = useCallback(({ fieldKey, children }: { fieldKey: CaseProfileFieldKey; children: React.ReactNode }) => {
        const isMissing = missingSet.has(fieldKey)
        return (
            <div className="px-4 py-3 transition-colors hover:bg-slate-50/50 relative">
                {isMissing && <div className="absolute left-1.5 top-4 w-1.5 h-1.5 rounded-full bg-red-500 shadow-[0_0_8px_rgba(239,68,68,0.6)] animate-pulse" />}
                <div className={cn("text-[13px] font-medium mb-1.5", isMissing ? "text-red-500 pl-1" : "text-slate-700")}>
                    {CASE_PROFILE_FIELD_LABELS[fieldKey]}
                </div>
                <div className="w-full">
                    {children}
                </div>
            </div>
        )
    }, [missingSet])

    const inputStyle = "w-full bg-transparent text-right text-[13px] text-slate-700 font-bold focus:outline-none placeholder:text-slate-300 placeholder:font-normal truncate"
    const selectTriggerStyle = "h-auto p-0 border-none justify-end gap-1 text-[13px] text-slate-700 font-bold bg-transparent shadow-none focus:ring-0 max-w-full focus:bg-transparent hover:bg-transparent truncate"

    return (
        <div className="flex flex-col space-y-2 w-full pb-6">
            {/* Header Status Capsule */}
            <div className="flex flex-col gap-2 mb-2">
                <div className="flex items-center justify-between bg-white px-3 py-2 rounded-[20px] shadow-sm border border-slate-100">
                    <div className="flex items-center gap-2">
                        <Badge variant="outline" className={cn(
                            "border-none font-black text-[10px] px-2 h-5 flex items-center uppercase tracking-widest rounded-lg",
                            profile.completeness === 'ready' ? "bg-emerald-100 text-emerald-700" : 
                            profile.completeness === 'partial' ? "bg-amber-100 text-amber-700" : "bg-slate-100 text-slate-500"
                        )}>
                            {getCaseProfileCompletenessText(profile.completeness)}
                        </Badge>
                        <span className="text-[10px] font-bold text-slate-400">
                            {profile.last_updated_at 
                                ? `Sync: ${new Date(profile.last_updated_at).toLocaleTimeString('zh-CN', {hour:'2-digit', minute:'2-digit'})}` 
                                : 'AI is monitoring'}
                        </span>
                    </div>
                    
                    <div className="flex items-center gap-2">
                        {saveError ? (
                            <TooltipProvider>
                                <Tooltip>
                                    <TooltipTrigger asChild>
                                        <div className="flex items-center gap-1.5 text-[10px] font-bold text-red-500 bg-red-50 px-2 h-5 rounded-md cursor-pointer" onClick={onRetry}>
                                            <AlertCircle size={10} /> Retry
                                        </div>
                                    </TooltipTrigger>
                                    <TooltipContent>Error: {saveError}</TooltipContent>
                                </Tooltip>
                            </TooltipProvider>
                        ) : (
                            <div className={cn(
                                "flex items-center gap-1 text-[10px] font-bold uppercase tracking-widest",
                                saveState === 'saved' ? "text-emerald-500" : saveState === 'saving' ? "text-blue-500" : "text-slate-300"
                            )}>
                                {saveState === 'saving' && <Loader2 size={10} className="animate-spin" />}
                                {saveState === 'saved' && <Check size={10} />}
                                {saveState === 'idle' && <Cloud size={10} />}
                                {getSaveStateText(saveState)}
                            </div>
                        )}
                    </div>
                </div>

                {missingFields.length > 0 && (
                    <div className="flex items-start gap-2 bg-amber-50 rounded-[20px] p-3 border border-amber-100/50">
                        <AlertCircle className="w-4 h-4 text-amber-500 flex-shrink-0 mt-0.5" />
                        <div className="text-xs text-amber-800 leading-relaxed font-medium">
                            完善事实有助于生成更准确的方案：<span className="font-bold text-amber-900">{formatMissingCaseFields(missingFields)}</span>
                        </div>
                    </div>
                )}
            </div>

            <SettingsGroup title="基础案情 Facts">
                <SettingsRow fieldKey="matter_type">
                    <ShadcnSelect value={(profile.matter_type as any) || undefined} onValueChange={(val: any) => { onChange({ matter_type: val || null }); onFlush(); }}>
                        <SelectTrigger className={selectTriggerStyle}><SelectValue placeholder="未选择" /></SelectTrigger>
                        <SelectContent className="rounded-xl text-sm">{MATTER_TYPE_OPTIONS.map(opt => <SelectItem key={opt.value} value={opt.value} className="font-bold py-2">{opt.label}</SelectItem>)}</SelectContent>
                    </ShadcnSelect>
                </SettingsRow>
                <SettingsRow fieldKey="incident_time">
                    <input className={inputStyle} value={profile.incident_time || ''} placeholder="例如：2026年3月15日" onChange={e => onChange({ incident_time: e.target.value || null })} onBlur={onFlush} />
                </SettingsRow>
                <SettingsRow fieldKey="incident_region">
                    <input className={inputStyle} value={profile.incident_region || ''} placeholder="例如：广东深圳" onChange={e => onChange({ incident_region: e.target.value || null })} onBlur={onFlush} />
                </SettingsRow>
                <SettingsRow fieldKey="claim_goal">
                    <input className={inputStyle} value={profile.claim_goal || ''} placeholder="例如：投诉维权" onChange={e => onChange({ claim_goal: e.target.value || null })} onBlur={onFlush} />
                </SettingsRow>
                <SettingsTextarea fieldKey="facts_summary">
                    <Textarea className="min-h-[80px] bg-slate-50/50 text-slate-700 border-none shadow-none text-[13px] resize-none focus-visible:ring-0 p-2 rounded-xl" value={profile.facts_summary || ''} placeholder="补充核心争议或经过..." onChange={e => onChange({ facts_summary: e.target.value || null })} onBlur={onFlush} />
                </SettingsTextarea>
            </SettingsGroup>

            {profile.matter_type === 'labor' && (
                <>
                    <SettingsGroup title="劳动关系定性 Labor Status">
                        <SettingsRow fieldKey="user_role">
                            <ShadcnSelect value={profile.user_role || undefined} onValueChange={(val) => { onChange({ user_role: val || null }); onFlush(); }}>
                                <SelectTrigger className={selectTriggerStyle}><SelectValue placeholder="未选择" /></SelectTrigger>
                                <SelectContent className="rounded-xl text-sm">{LABOR_ROLE_OPTIONS.map(opt => <SelectItem key={opt.value} value={opt.value} className="font-bold py-2">{opt.label}</SelectItem>)}</SelectContent>
                            </ShadcnSelect>
                        </SettingsRow>
                        <SettingsRow fieldKey="labor.employment_status">
                            <ShadcnSelect value={(profile.labor.employment_status as any) || undefined} onValueChange={(val: any) => { onChange({ labor: { employment_status: val || null } }); onFlush(); }}>
                                <SelectTrigger className={selectTriggerStyle}><SelectValue placeholder="未选择" /></SelectTrigger>
                                <SelectContent className="rounded-xl text-sm">{LABOR_EMPLOYMENT_OPTIONS.map(opt => <SelectItem key={opt.value} value={opt.value} className="font-bold py-2">{opt.label}</SelectItem>)}</SelectContent>
                            </ShadcnSelect>
                        </SettingsRow>
                        <SettingsRow fieldKey="labor.contract_status">
                            <ShadcnSelect value={(profile.labor.contract_status as any) || undefined} onValueChange={(val: any) => { onChange({ labor: { contract_status: val || null } }); onFlush(); }}>
                                <SelectTrigger className={selectTriggerStyle}><SelectValue placeholder="未选择" /></SelectTrigger>
                                <SelectContent className="rounded-xl text-sm">{LABOR_CONTRACT_OPTIONS.map(opt => <SelectItem key={opt.value} value={opt.value} className="font-bold py-2">{opt.label}</SelectItem>)}</SelectContent>
                            </ShadcnSelect>
                        </SettingsRow>
                        <SettingsRow fieldKey="labor.salary_status">
                            <ShadcnSelect value={(profile.labor.salary_status as any) || undefined} onValueChange={(val: any) => { onChange({ labor: { salary_status: val || null } }); onFlush(); }}>
                                <SelectTrigger className={selectTriggerStyle}><SelectValue placeholder="未选择" /></SelectTrigger>
                                <SelectContent className="rounded-xl text-sm">{LABOR_SALARY_OPTIONS.map(opt => <SelectItem key={opt.value} value={opt.value} className="font-bold py-2">{opt.label}</SelectItem>)}</SelectContent>
                            </ShadcnSelect>
                        </SettingsRow>
                        <SettingsRow fieldKey="labor.dispute_stage">
                            <ShadcnSelect value={(profile.labor.dispute_stage as any) || undefined} onValueChange={(val: any) => { onChange({ labor: { dispute_stage: val || null } }); onFlush(); }}>
                                <SelectTrigger className={selectTriggerStyle}><SelectValue placeholder="未选择" /></SelectTrigger>
                                <SelectContent className="rounded-xl text-sm">{LABOR_STAGE_OPTIONS.map(opt => <SelectItem key={opt.value} value={opt.value} className="font-bold py-2">{opt.label}</SelectItem>)}</SelectContent>
                            </ShadcnSelect>
                        </SettingsRow>
                    </SettingsGroup>

                    <SettingsGroup title="核心追溯指标 Milestones">
                        <SettingsRow fieldKey="labor.employment_start_date">
                            <input className={inputStyle} value={profile.labor.employment_start_date || ''} placeholder="YYYY-MM" onChange={e => onChange({ labor: { employment_start_date: e.target.value || null } })} onBlur={onFlush} />
                        </SettingsRow>
                        <SettingsRow fieldKey="labor.termination_date">
                            <input className={inputStyle} value={profile.labor.termination_date || ''} placeholder="YYYY-MM-DD" onChange={e => onChange({ labor: { termination_date: e.target.value || null } })} onBlur={onFlush} />
                        </SettingsRow>
                        <SettingsRow fieldKey="labor.avg_month_salary">
                            <div className="flex items-center gap-1 justify-end text-slate-700">
                                <span className="font-bold text-[13px]">¥</span>
                                <input className={cn(inputStyle, "w-[120px]")} value={profile.labor.avg_month_salary || ''} placeholder="8000" onChange={e => onChange({ labor: { avg_month_salary: e.target.value || null } })} onBlur={onFlush} />
                            </div>
                        </SettingsRow>
                        <SettingsRow fieldKey="labor.termination_reason">
                            <input className={inputStyle} value={profile.labor.termination_reason || ''} placeholder="例如：裁员" onChange={e => onChange({ labor: { termination_reason: e.target.value || null } })} onBlur={onFlush} />
                        </SettingsRow>
                    </SettingsGroup>
                    
                    <SettingsGroup title="附加明细 Additionals">
                        <SettingsRow fieldKey="labor.social_insurance_status">
                            <ShadcnSelect value={(profile.labor.social_insurance_status as any) || undefined} onValueChange={(val: any) => { onChange({ labor: { social_insurance_status: val || null } }); onFlush(); }}>
                                <SelectTrigger className={selectTriggerStyle}><SelectValue placeholder="未选择" /></SelectTrigger>
                                <SelectContent className="rounded-xl text-sm">{LABOR_SOCIAL_INSURANCE_OPTIONS.map(opt => <SelectItem key={opt.value} value={opt.value} className="font-bold py-2">{opt.label}</SelectItem>)}</SelectContent>
                            </ShadcnSelect>
                        </SettingsRow>
                        <SettingsRow fieldKey="labor.overtime_dispute">
                            <ShadcnSelect value={(profile.labor.overtime_dispute as any) || undefined} onValueChange={(val: any) => { onChange({ labor: { overtime_dispute: val || null } }); onFlush(); }}>
                                <SelectTrigger className={selectTriggerStyle}><SelectValue placeholder="未选择" /></SelectTrigger>
                                <SelectContent className="rounded-xl text-sm">{LABOR_OVERTIME_OPTIONS.map(opt => <SelectItem key={opt.value} value={opt.value} className="font-bold py-2">{opt.label}</SelectItem>)}</SelectContent>
                            </ShadcnSelect>
                        </SettingsRow>
                        <SettingsRow fieldKey="labor.wage_arrears_status">
                            <ShadcnSelect value={(profile.labor.wage_arrears_status as any) || undefined} onValueChange={(val: any) => { onChange({ labor: { wage_arrears_status: val || null } }); onFlush(); }}>
                                <SelectTrigger className={selectTriggerStyle}><SelectValue placeholder="未选择" /></SelectTrigger>
                                <SelectContent className="rounded-xl text-sm">{LABOR_WAGE_ARREARS_OPTIONS.map(opt => <SelectItem key={opt.value} value={opt.value} className="font-bold py-2">{opt.label}</SelectItem>)}</SelectContent>
                            </ShadcnSelect>
                        </SettingsRow>
                        <SettingsRow fieldKey="labor.wage_arrears_amount_or_months">
                            <input className={inputStyle} value={profile.labor.wage_arrears_amount_or_months || ''} placeholder="例如：16000" onChange={e => onChange({ labor: { wage_arrears_amount_or_months: e.target.value || null } })} onBlur={onFlush} />
                        </SettingsRow>
                    </SettingsGroup>
                </>
            )}
        </div>
    )
}

function WorkflowPanel({
    stage,
    issues,
    compensationSummary,
    evidenceChecklist,
    actionPlan,
    consultationSummary,
}: {
    stage?: WorkflowStage
    issues?: string[]
    compensationSummary?: CompensationSummary | null
    evidenceChecklist?: EvidenceChecklistItem[]
    actionPlan?: ActionPlanStep[]
    consultationSummary?: string | null
}) {
    const stageLabel = getWorkflowStageLabel(stage)
    if (!stageLabel && !issues?.length && !compensationSummary?.items?.length && !evidenceChecklist?.length && !actionPlan?.length && !consultationSummary) {
        return null
    }

    return (
        <Space direction="vertical" size={12} style={{ width: '100%' }}>
            {stageLabel ? (
                <Space wrap>
                    <Typography.Text strong>办案工作流</Typography.Text>
                    <Tag color="processing">{stageLabel}</Tag>
                </Space>
            ) : null}

            {issues?.length ? (
                <Alert type="info" showIcon message="识别到的争议点" description={issues.join('、')} />
            ) : null}

            {compensationSummary?.items?.length ? (
                <div>
                    <Typography.Text strong>赔偿/补偿测算</Typography.Text>
                    <List
                        size="sm"
                        dataSource={compensationSummary.items}
                        renderItem={(item: any) => (
                            <ListItem>
                                <Space direction="vertical" size={2} style={{ width: '100%' }}>
                                    <Typography.Text>{item.title}</Typography.Text>
                                    <Typography.Text type="secondary">
                                        {item.formula || '待补充公式'}
                                        {item.amount ? `，预计 ${item.amount} 元` : ''}
                                    </Typography.Text>
                                    {item.detail ? <Typography.Text type="secondary">{item.detail}</Typography.Text> : null}
                                </Space>
                            </ListItem>
                        )}
                    />
                    {compensationSummary.caution ? (
                        <Typography.Text type="secondary">{compensationSummary.caution}</Typography.Text>
                    ) : null}
                </div>
            ) : null}

            {evidenceChecklist?.length ? (
                <div>
                    <Typography.Text strong>建议准备的证据</Typography.Text>
                    <List
                        size="sm"
                        dataSource={evidenceChecklist}
                        renderItem={(item: any) => (
                            <ListItem>
                                <Typography.Text>
                                    {item.title}：{item.detail}
                                </Typography.Text>
                            </ListItem>
                        )}
                    />
                </div>
            ) : null}

            {actionPlan?.length ? (
                <div>
                    <Typography.Text strong>下一步维权路径</Typography.Text>
                    <List
                        size="sm"
                        dataSource={actionPlan}
                        renderItem={(item: any) => (
                            <ListItem>
                                <Typography.Text>
                                    {item.title}：{item.detail}
                                </Typography.Text>
                            </ListItem>
                        )}
                    />
                </div>
            ) : null}

            {consultationSummary ? (
                <Alert type="success" showIcon message="咨询纪要" description={<div style={{ whiteSpace: 'pre-wrap' }}>{consultationSummary}</div>} />
            ) : null}
        </Space>
    )
}

function WorkflowPanelCard({
    stage,
    issues,
    canEstimateCompensation,
    followUpFields,
    compensationSummary,
    evidenceChecklist,
    actionPlan,
    consultationSummary,
    onOpenCaseProfile,
    onCopySummary,
    onExportSummary,
}: {
    stage?: WorkflowStage
    issues?: string[]
    canEstimateCompensation?: boolean
    followUpFields?: CaseProfileFieldKey[]
    compensationSummary?: CompensationSummary | null
    evidenceChecklist?: EvidenceChecklistItem[]
    actionPlan?: ActionPlanStep[]
    consultationSummary?: string | null
    onOpenCaseProfile?: (fields?: CaseProfileFieldKey[]) => void
    onCopySummary?: () => void
    onExportSummary?: () => void
}) {
    const stageLabel = getWorkflowStageLabel(stage)
    const currentStageIndex = Math.max(0, WORKFLOW_STAGE_ORDER.indexOf(stage || 'intake'))
    const followUpText = formatMissingCaseFields(followUpFields)
    if (!stageLabel && !issues?.length && !compensationSummary?.items?.length && !evidenceChecklist?.length && !actionPlan?.length && !consultationSummary) {
        return null
    }

    return (
        <div style={{ background: '#fffdf6', border: '1px solid #f3e2b3', borderRadius: 8, padding: 16 }}>
            <Space direction="vertical" size={16} style={{ width: '100%' }}>
                <Space wrap style={{ width: '100%', justifyContent: 'space-between' }}>
                    <Space wrap>
                        <Typography.Text strong>办案工作流</Typography.Text>
                        {stageLabel ? <Tag color="processing">{stageLabel}</Tag> : null}
                        {canEstimateCompensation ? (
                            <Tag color="success">可进入赔偿测算</Tag>
                        ) : followUpText ? (
                            <Tag color="warning">仍缺 {followUpText}</Tag>
                        ) : (
                            <Tag>继续梳理案情</Tag>
                        )}
                    </Space>
                    {followUpText && onOpenCaseProfile ? (
                        <Button size="sm" variant="link" onClick={() => onOpenCaseProfile(followUpFields)}>
                            去补充：{followUpText}
                        </Button>
                    ) : null}
                </Space>

                <Steps
                    current={currentStageIndex}
                    responsive
                    size="sm"
                    items={WORKFLOW_STAGE_ORDER.map((item, index) => ({
                        title: getWorkflowStageLabel(item),
                        status: index < currentStageIndex ? 'finish' : index === currentStageIndex ? 'process' : 'wait',
                    }))}
                />

                {issues?.length ? (
                    <Alert type="info" showIcon message="识别到的争议点" description={issues.join('、')} />
                ) : null}

                {compensationSummary?.items?.length ? (
                    <div>
                        <Typography.Text strong>赔偿/补偿测算</Typography.Text>
                        <List
                            size="sm"
                            dataSource={compensationSummary.items}
                            renderItem={(item: any) => (
                                <ListItem>
                                    <Space direction="vertical" size={2} style={{ width: '100%' }}>
                                        <Typography.Text>{item.title}</Typography.Text>
                                        <Typography.Text type="secondary">
                                            {item.formula || '待补充公式'}
                                            {item.amount !== null && item.amount !== undefined ? `，预计 ${item.amount} 元` : ''}
                                        </Typography.Text>
                                        {item.detail ? <Typography.Text type="secondary">{item.detail}</Typography.Text> : null}
                                    </Space>
                                </ListItem>
                            )}
                        />
                        {compensationSummary.caution ? (
                            <Typography.Text type="secondary">{compensationSummary.caution}</Typography.Text>
                        ) : null}
                    </div>
                ) : null}

                {evidenceChecklist?.length ? (
                    <div>
                        <Typography.Text strong>建议准备的证据</Typography.Text>
                        <List
                            size="sm"
                            dataSource={evidenceChecklist}
                            renderItem={(item: any) => (
                                <ListItem>
                                    <Typography.Text>
                                        {item.title}：{item.detail}
                                    </Typography.Text>
                                </ListItem>
                            )}
                        />
                    </div>
                ) : null}

                {actionPlan?.length ? (
                    <div>
                        <Typography.Text strong>下一步维权路径</Typography.Text>
                        <List
                            size="sm"
                            dataSource={actionPlan}
                            renderItem={(item: any) => (
                                <ListItem>
                                    <Typography.Text>
                                        {item.title}：{item.detail}
                                    </Typography.Text>
                                </ListItem>
                            )}
                        />
                    </div>
                ) : null}

                {consultationSummary ? (
                    <Alert variant="default" className="bg-green-50 text-green-800 border-green-200"
                        message="咨询纪要"
                        description={
                            <Space direction="vertical" size={12} style={{ width: '100%' }}>
                                <div style={{ whiteSpace: 'pre-wrap' }}>{consultationSummary}</div>
                                <Space wrap>
                                    {onCopySummary ? (
                                        <Button size="sm" onClick={onCopySummary}>
                                            复制纪要
                                        </Button>
                                    ) : null}
                                    {onExportSummary ? (
                                        <Button size="sm" onClick={onExportSummary}>
                                            导出 TXT
                                        </Button>
                                    ) : null}
                                </Space>
                            </Space>
                        }
                    />
                ) : null}
            </Space>
        </div>
    )
}

function ChatWorkspace() {
    const router = useRouter()
    const isMobile = useIsMobile()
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
    const [systemHealth, setSystemHealth] = useState<SystemHealthResponse | null>(null)
    const [caseProfileCollapsed, setCaseProfileCollapsed] = useState(false)
    const messagesEndRef = useRef<HTMLDivElement>(null)

    const saveTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
    const pendingPatchRef = useRef<CaseProfilePatch | null>(null)
    const activeSessionIdRef = useRef<string | null>(null)
    activeSessionIdRef.current = activeSessionId

    const activeConversation = sessions.find((item) => item.session_id === activeSessionId) || null
    const currentMessages = activeConversation ? activeConversation.messages : draftMessages
    const currentCaseProfile = activeConversation?.caseProfile || activeConversation?.case_profile || null
    const currentCaseWorkbench = activeConversation?.caseWorkbench || null
    const latestAssistantMessage = [...currentMessages].reverse().find((item) => item.role === 'assistant')
    const consultationMemoText = useMemo(
        () =>
            latestAssistantMessage
                ? buildConsultationMemoText({
                      caseProfile: currentCaseProfile,
                      assistantContent: latestAssistantMessage.content,
                      consultationSummary: latestAssistantMessage.consultationSummary,
                      identifiedIssues: latestAssistantMessage.identifiedIssues,
                      compensationSummary: latestAssistantMessage.compensationSummary,
                      evidenceChecklist: latestAssistantMessage.evidenceChecklist,
                      actionPlan: latestAssistantMessage.actionPlan,
                  })
                : '',
        [currentCaseProfile, latestAssistantMessage]
    )

    useEffect(() => {
        if (!streaming) {
            messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
        }
    }, [currentMessages, streaming])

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

    const syncConversationWorkbench = useCallback((sessionId: string, workbench?: CaseWorkbenchData | null) => {
        if (!workbench) return
        setSessions((prev) =>
            prev.map((item) =>
                item.session_id === sessionId
                    ? {
                          ...item,
                          caseWorkbench: workbench,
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
            syncConversationWorkbench(sessionId, result.case_workbench || null)
            setCaseProfileDraft(normalizeCaseProfile(result.case_profile))
            setCaseProfileSaveState('saved')
            setHighlightedFields(result.missing_fields || [])
        } catch (err: any) {
            pendingPatchRef.current = mergeCaseProfilePatch(pendingPatchRef.current, patch)
            setCaseProfileSaveState('error')
            setCaseProfileSaveError(err?.message || '案情档案保存失败')
        }
    }, [syncConversationCaseProfile, syncConversationWorkbench])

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
            const nextWorkbench = detail.case_workbench || null
            setSessions((prev) =>
                sortSessions(
                    prev.map((item) =>
                        item.session_id === sessionId
                            ? {
                                  ...item,
                                  ...detail.session,
                                  caseProfile: nextCaseProfile,
                                  caseWorkbench: nextWorkbench,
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
        let cancelled = false

        async function loadSystemHealth() {
            try {
                const payload = await getSystemHealth()
                if (!cancelled) setSystemHealth(payload)
            } catch {
                if (!cancelled) setSystemHealth(null)
            }
        }

        void loadSystemHealth()
        return () => {
            cancelled = true
        }
    }, [])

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
                        caseWorkbench: null,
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

    const handlePatchWorkbench = useCallback(
        async (payload: {
            case_profile?: Partial<CaseProfile>
            claim_items?: Array<{ claim_type: string; note?: string | null }>
            summary?: { case_title?: string | null; claimant_name?: string | null; respondent_name?: string | null; notes?: string | null }
        }) => {
            const sessionId = activeSessionIdRef.current
            if (!sessionId) {
                throw new Error('当前没有可编辑的会话')
            }
            const result = await patchChatSessionCaseWorkbench(sessionId, payload)
            syncConversationWorkbench(sessionId, result)
            return result
        },
        [syncConversationWorkbench]
    )

    const handleSaveEvidenceMatrix = useCallback(
        async (items: Array<Pick<EvidenceMatrixItem, 'evidence_item_id' | 'status' | 'note'>>) => {
            const sessionId = activeSessionIdRef.current
            if (!sessionId) {
                throw new Error('当前没有可编辑的会话')
            }
            const result = await putChatSessionEvidenceMatrix(sessionId, items)
            syncConversationWorkbench(sessionId, result)
            return result
        },
        [syncConversationWorkbench]
    )

    const handleGenerateArtifact = useCallback(
        async (artifactType: ArtifactType, regenerateFromVersion?: number) => {
            const sessionId = activeSessionIdRef.current
            if (!sessionId) {
                throw new Error('当前没有可编辑的会话')
            }
            const result = await generateChatSessionArtifact(sessionId, {
                artifact_type: artifactType,
                regenerate_from_version: regenerateFromVersion,
            })
            syncConversationWorkbench(sessionId, result.workbench)
            return result
        },
        [syncConversationWorkbench]
    )

    const handleGetArtifact = useCallback(async (artifactId: string): Promise<CaseArtifactDetail> => {
        const sessionId = activeSessionIdRef.current
        if (!sessionId) {
            throw new Error('当前没有可查看的会话')
        }
        return getChatSessionArtifact(sessionId, artifactId)
    }, [])

    const handleUpdateArtifact = useCallback(
        async (artifactId: string, payload: { title?: string; sections?: CaseArtifactSection[] }) => {
            const sessionId = activeSessionIdRef.current
            if (!sessionId) {
                throw new Error('当前没有可编辑的会话')
            }
            const result = await patchChatSessionArtifact(sessionId, artifactId, payload)
            await loadSessionDetail(sessionId)
            return result
        },
        [loadSessionDetail]
    )

    const handleSwitchKnowledgeBase = useCallback(
        async (kbId: string) => {
            if (streaming) {
                message.warning('当前正在流式生成，先等它结束')
                return
            }
            selectKnowledgeBase(kbId)
        },
        [selectKnowledgeBase, streaming]
    )

    const handleSelectSession = useCallback(
        async (sessionId: string) => {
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
        },
        [activeSessionId, hydrateCaseProfileState, loadSessionDetail, sessions, streaming]
    )

    const handleDeleteSession = useCallback(
        async (sessionId: string) => {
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
        },
        [activeSessionId, hydrateCaseProfileState, loadSessionDetail, sessions, streaming]
    )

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
    ) {
        return (msg: UiMessage): UiMessage =>
            msg.id === realAssistantId || msg.id === optimisticAssistantId
                ? applyAssistantMessagePayload(msg, payload, realAssistantId)
                : msg
    }

    const handleCopyConsultationMemo = useCallback(async () => {
        if (!consultationMemoText) return
        try {
            if (navigator?.clipboard?.writeText) {
                await navigator.clipboard.writeText(consultationMemoText)
            } else {
                const textarea = document.createElement('textarea')
                textarea.value = consultationMemoText
                textarea.style.position = 'fixed'
                textarea.style.opacity = '0'
                document.body.appendChild(textarea)
                textarea.focus()
                textarea.select()
                document.execCommand('copy')
                document.body.removeChild(textarea)
            }
            message.success('咨询纪要已复制')
        } catch (err: any) {
            message.error(err?.message || '复制咨询纪要失败')
        }
    }, [consultationMemoText])

    const handleExportConsultationMemo = useCallback(() => {
        if (!consultationMemoText) return
        const blob = new Blob([consultationMemoText], { type: 'text/plain;charset=utf-8' })
        const url = window.URL.createObjectURL(blob)
        const link = document.createElement('a')
        link.href = url
        link.download = buildConsultationMemoFilename(new Date())
        document.body.appendChild(link)
        link.click()
        document.body.removeChild(link)
        window.URL.revokeObjectURL(url)
        message.success('咨询纪要已导出')
    }, [consultationMemoText])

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
                                              caseWorkbench: payload.case_workbench ?? item.caseWorkbench ?? null,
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
                            setSessions((prev) =>
                                prev.map((item) =>
                                    item.session_id === activeSessionId
                                        ? {
                                              ...item,
                                              ...(payload.session || {}),
                                              caseProfile: payload.case_profile ?? payload.session?.case_profile ?? item.caseProfile ?? null,
                                              caseWorkbench: payload.case_workbench ?? item.caseWorkbench ?? null,
                                              messages: item.messages.map((msg) =>
                                                  msg.id === realAssistantId || msg.id === optimisticAssistantId
                                                      ? {
                                                            ...applyAssistantMessagePayload(msg, payload, realAssistantId),
                                                            status: 'completed',
                                                        }
                                                      : msg
                                              ),
                                          }
                                        : item
                                )
                            )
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
                                caseWorkbench: payload.case_workbench ?? null,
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
                            setSessions((prev) =>
                                prev.map((item) =>
                                    item.session_id === payload.session_id
                                        ? {
                                              ...item,
                                              ...(payload.session || {}),
                                              caseProfile: payload.case_profile ?? payload.session?.case_profile ?? item.caseProfile ?? null,
                                              caseWorkbench: payload.case_workbench ?? item.caseWorkbench ?? null,
                                              messages: item.messages.map((msg) =>
                                                  msg.id === realAssistantId || msg.id === optimisticAssistantId
                                                      ? {
                                                            ...applyAssistantMessagePayload(msg, payload, realAssistantId),
                                                            status: 'completed',
                                                        }
                                                      : msg
                                              ),
                                          }
                                        : item
                                )
                            )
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

    const handleToggleWorkbench = useCallback(() => {
        setCaseProfileCollapsed((prev) => !prev)
    }, [])

    async function handleLogout() {
        await logout()
        router.replace('/login')
    }

    const { setExtraContent } = useSidebar()

    // Teleport Chat sidebar content to the unified global shell
    useEffect(() => {
        setExtraContent(
            <ChatSidebarPanel
                activeSessionId={activeSessionId}
                currentKnowledgeBaseId={currentKnowledgeBaseId}
                knowledgeBases={knowledgeBases}
                sessions={sessions}
                streaming={streaming}
                userLabel={user?.display_name || user?.email || '未名用户'}
                onSwitchKnowledgeBase={handleSwitchKnowledgeBase}
                onNewChat={() => setActiveSessionId(null)}
                onSelectSession={handleSelectSession}
                onDeleteSession={handleDeleteSession}
            />
        )

        return () => setExtraContent(null)
    }, [activeSessionId, currentKnowledgeBaseId, handleDeleteSession, handleSelectSession, handleSwitchKnowledgeBase, knowledgeBases, sessions, setExtraContent, streaming, user])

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

    const workbenchPanel =
        activeConversation ? (
            <CaseWorkbenchPanel
                sessionId={activeConversation.session_id}
                caseProfile={currentCaseProfile}
                workbench={currentCaseWorkbench}
                profileContent={caseProfilePanel}
                loading={!activeConversation.loaded}
                variant={isMobile ? 'page' : 'sidebar'}
                onOpenCaseProfile={openCaseProfile}
                onPatchWorkbench={handlePatchWorkbench}
                onSaveEvidenceMatrix={handleSaveEvidenceMatrix}
                onGenerateArtifact={handleGenerateArtifact}
                onGetArtifact={handleGetArtifact}
                onUpdateArtifact={handleUpdateArtifact}
                onOpenCasePage={() => router.push(`/cases/?sessionId=${activeConversation.session_id}`)}
                onRefresh={() => loadSessionDetail(activeConversation.session_id)}
            />
        ) : null

    return (
        <div className="h-screen w-full flex overflow-hidden bg-[#f5f5f7] selection:bg-primary/10 selection:text-primary">
            {/* Main Chat Area */}
            <main className="flex-1 flex min-w-0 flex-col bg-[linear-gradient(180deg,rgba(255,255,255,0.88),rgba(248,250,252,0.94))] relative z-10">
                {/* Header */}
                <header className="h-16 flex-shrink-0 border-b border-slate-200/70 bg-white/78 backdrop-blur-xl flex items-center justify-between px-6 z-10">
                    <div className="flex items-center gap-4">
                        {isMobile && (
                            <SidebarMobileTrigger className="bg-slate-50" />
                        )}
                        <div className="flex flex-col">
                            <h1 className="font-semibold text-slate-950 text-sm leading-tight flex items-center gap-2 tracking-[-0.02em]">
                                <div className="w-2 h-2 rounded-full bg-green-500 shadow-[0_0_8px_rgba(34,197,94,0.4)]" />
                                {currentKnowledgeBase?.name || '选择法律知识库'}
                            </h1>
                            <div className="flex items-center gap-2 mt-1">
                                <span className="text-[10px] font-bold text-primary/70 uppercase tracking-tighter">
                                    {currentKnowledgeBase?.visibility === 'system' ? 'SYSTEM' : 'PRIVATE'}
                                </span>
                                <span className="text-slate-200">|</span>
                                {systemHealth?.runtime_profile && (
                                    <span className="text-[10px] text-slate-400 font-medium">
                                        {systemHealth.runtime_profile.label} • {systemHealth.runtime_profile.configured_embedding_provider}
                                    </span>
                                )}
                            </div>
                        </div>
                    </div>

                    <div className="flex items-center gap-2">
                        <Button variant="ghost" size="sm" onClick={() => router.push('/knowledge')} className="h-9 rounded-full border border-slate-200 bg-white px-4 text-xs font-semibold text-slate-600 hover:bg-slate-50 hover:text-slate-900">
                            知识库
                        </Button>
                        {!isMobile && activeConversation && (
                            <Button 
                                variant="ghost" 
                                size="sm" 
                                onClick={handleToggleWorkbench}
                                className={cn("h-9 text-xs font-semibold rounded-full transition-all border", !caseProfileCollapsed ? "border-blue-100 bg-blue-50 text-primary" : "border-slate-200 bg-white text-slate-500 hover:bg-slate-50")}
                            >
                                <LayoutDashboard className="w-3.5 h-3.5 mr-1.5" />
                                案件工作台
                            </Button>
                        )}
                        <div className="w-px h-4 bg-slate-200 mx-1" />
                        <Button variant="ghost" size="icon" onClick={() => void handleLogout()} className="h-9 w-9 text-slate-400 hover:text-destructive hover:bg-destructive/5 rounded-full transition-colors">
                            <LogOut className="w-3.5 h-3.5" />
                        </Button>
                    </div>
                </header>

                {/* Messages Container */}
                <div className="flex-1 overflow-y-auto overflow-x-hidden relative bg-[radial-gradient(circle_at_top,rgba(11,98,214,0.08),transparent_34%),linear-gradient(180deg,rgba(255,255,255,0.3),transparent)]">
                    <div className="max-w-5xl mx-auto px-6 py-10 min-h-full flex flex-col">
                        <div className="mb-10">
                            <ShadcnAlert className="bg-amber-50/60 backdrop-blur-sm border-amber-100 text-amber-900 rounded-[26px] py-3 px-5">
                                <div className="flex items-center gap-2 mb-0.5">
                                    <ShieldAlert className="w-3.5 h-3.5 text-amber-600" />
                                    <span className="text-[11px] font-bold uppercase tracking-wider text-amber-700">Legal Research Disclaimer</span>
                                </div>
                                <AlertDescription className="text-xs text-amber-800/70 font-medium leading-relaxed mt-0">
                                    本系统仅提供劳动争议法律信息辅助，不构成正式法律意见。涉及个案决策时，请结合律师或主管部门意见审慎处理。
                                </AlertDescription>
                            </ShadcnAlert>
                        </div>

                        {loadingSessions ? (
                            <div className="flex-1 flex flex-col items-center justify-center gap-3">
                                <Loader2 className="w-10 h-10 text-primary/30 animate-spin stroke-[1.5px]" />
                                <span className="text-xs font-bold text-slate-300 uppercase tracking-widest">Loading Workspace</span>
                            </div>
                        ) : currentMessages.length === 0 ? (
                            <div className="flex-1 flex items-center justify-center">
                                <WelcomeState onSelect={applySuggestedPrompt} />
                            </div>
                        ) : (
                            <div className="space-y-12 pb-36">
                                <AnimatePresence initial={false}>
                                    {sortMessages(currentMessages).map((msg, idx) => (
                                        <motion.div
                                            key={msg.id}
                                            layout
                                            initial={{ opacity: 0, y: 20, scale: 0.95 }}
                                            animate={{ opacity: 1, y: 0, scale: 1 }}
                                            transition={{ duration: 0.4, ease: [0.23, 1, 0.32, 1] }}
                                            className={cn(
                                                "flex w-full group",
                                                msg.role === 'user' ? "justify-end" : "justify-start"
                                            )}
                                        >
                                            <div className={cn(
                                                "max-w-[85%] rounded-[30px] shadow-sm relative transition-all duration-300",
                                                msg.role === 'user'
                                                    ? "bg-[#0b62d6] text-primary-foreground rounded-tr-[14px] px-6 py-4 shadow-[0_20px_40px_rgba(11,98,214,0.22)]"
                                                    : "bg-white/94 border border-white/80 rounded-tl-[14px] p-6 text-slate-900 shadow-[0_18px_44px_rgba(15,23,42,0.06)]"
                                            )}>
                                                {msg.role === 'assistant' ? (
                                                    <div className="prose prose-sm max-w-none prose-slate prose-p:leading-relaxed prose-pre:bg-slate-50 prose-pre:text-slate-900 prose-pre:rounded-2xl">
                                                        <div dangerouslySetInnerHTML={{ __html: md.render(msg.content || (msg.status === 'streaming' ? '...' : '')) }} />

                                                        {getResponseModeNotice(msg.responseMode, msg.evidenceCount) ? (
                                                            <div className="mt-5 rounded-[20px] border border-slate-100 bg-slate-50/80 px-4 py-3 text-[12px] font-medium leading-6 text-slate-600">
                                                                {getResponseModeNotice(msg.responseMode, msg.evidenceCount)}
                                                            </div>
                                                        ) : null}
                                                        {msg.citations?.length && (
                                                            <div className="mt-6 pt-6 border-t border-slate-50 space-y-4">
                                                                <div className="flex items-center gap-2 px-1">
                                                                    <div className="w-1.5 h-1.5 rounded-full bg-primary" />
                                                                    <p className="text-[10px] font-extrabold text-slate-400 uppercase tracking-widest">Verified Sources</p>
                                                                </div>
                                                                <div className="grid grid-cols-1 gap-3">
                                                                    {msg.citations.filter(Boolean).map((cit) => (
                                                                        <div key={cit.citation_id} className="bg-slate-50/50 hover:bg-slate-50 rounded-2xl p-4 border border-slate-100/60 transition-colors group/cit">
                                                                            <div className="flex items-center gap-2 mb-2">
                                                                                <div className="p-1.5 bg-white rounded-lg shadow-sm">
                                                                                    <FileText className="w-3 h-3 text-primary" />
                                                                                </div>
                                                                                <span className="text-[11px] font-bold text-slate-700 truncate">{cit.source?.title || '未命名来源'}</span>
                                                                            </div>
                                                                            <p className="text-[11px] text-slate-500 line-clamp-3 leading-relaxed mb-3 italic">{cit.snippet || '暂无摘录内容'}</p>
                                                                            <div className="flex gap-2">
                                                                                <Button 
                                                                                    variant="secondary" 
                                                                                    size="sm" 
                                                                                    className="h-7 text-[10px] font-bold px-3 rounded-xl bg-white border border-slate-100 hover:bg-primary hover:text-white transition-all shadow-none"
                                                                                    onClick={() => void handleViewCitation(cit.citation_id)}
                                                                                >
                                                                                    查阅摘录
                                                                                </Button>
                                                                                <Button 
                                                                                    variant="ghost" 
                                                                                    size="sm" 
                                                                                    className="h-7 text-[10px] font-bold px-3 rounded-xl hover:bg-slate-100"
                                                                                    onClick={() => void handleOpenCitation(cit)}
                                                                                >
                                                                                    打开原文
                                                                                </Button>
                                                                            </div>
                                                                        </div>
                                                                    ))}
                                                                </div>
                                                            </div>
                                                        )}
                                                    </div>
                                                ) : (
                                                    <p className="text-[15px] font-medium leading-relaxed whitespace-pre-wrap">{msg.content}</p>
                                                )}
                                            </div>
                                        </motion.div>
                                    ))}
                                </AnimatePresence>
                            </div>
                        )}
                        <div ref={messagesEndRef} />
                    </div>
                </div>

                {/* Fixed Input Area - Floating Capsule */}
                <div className="flex-shrink-0 px-8 pb-10 pt-2 bg-gradient-to-t from-[#f8fafc] via-[#f8fafc]/70 to-transparent sticky bottom-0 z-20 pointer-events-none">
                    <div className="max-w-3xl mx-auto w-full pointer-events-auto">
                        <motion.div 
                            initial={{ y: 20, opacity: 0 }}
                            animate={{ y: 0, opacity: 1 }}
                            className="relative bg-white/88 backdrop-blur-2xl rounded-[34px] shadow-[0_28px_68px_rgba(15,23,42,0.12)] border border-white/90 p-3 ring-1 ring-slate-200/60"
                        >
                            <Textarea
                                value={inputValue}
                                onChange={(e) => { setInputValue(e.target.value); persistDraft(e.target.value); }}
                                onKeyDown={(e) => { 
                                    if (e.key === 'Enter' && !e.shiftKey) { 
                                        e.preventDefault(); 
                                        void handleSend(); 
                                    } 
                                }}
                                placeholder="描述您的问题，系统会结合案情分析并检索相关法律依据..."
                                className="min-h-[64px] max-h-48 bg-transparent border-0 focus-visible:ring-0 resize-none px-6 py-4 text-[15px] font-medium placeholder:text-slate-400 placeholder:italic scrollbar-hide w-full"
                                disabled={streaming || !currentKnowledgeBaseId}
                            />
                            <div className="flex items-center justify-between pl-6 pr-2 pb-1">
                                <div className="flex items-center gap-3">
                                <div className="text-[10px] font-semibold text-slate-400/70 uppercase tracking-[0.18em] px-1">
                                        {streaming ? (
                                            <div className="flex items-center gap-2">
                                                <div className="w-1 h-1 rounded-full bg-primary animate-pulse" />
                                                <span>Assistant is Thinking</span>
                                            </div>
                                        ) : "Labor Law RAG Workbench"}
                                    </div>
                                </div>
                                <Button 
                                    size="icon" 
                                    onClick={() => void handleSend()} 
                                    disabled={!inputValue.trim() || streaming || !currentKnowledgeBaseId}
                                    className="w-12 h-12 rounded-[22px] shadow-[0_18px_36px_rgba(11,98,214,0.28)] transition-all hover:scale-105 active:scale-95 bg-primary hover:bg-primary/90"
                                >
                                    {streaming ? <Loader2 className="w-5 h-5 animate-spin" /> : <Send className="w-5 h-5" />}
                                </Button>
                            </div>
                        </motion.div>
                    </div>
                </div>
            </main>

            {/* Right Sidebar - Workbench */}
            {!isMobile && activeConversation && (
                <motion.aside
                    initial={false}
                    animate={{ 
                        width: caseProfileCollapsed ? 0 : 460,
                        opacity: caseProfileCollapsed ? 0 : 1,
                        x: caseProfileCollapsed ? 20 : 0
                    }}
                    transition={{ type: 'spring', stiffness: 300, damping: 32 }}
                    className="flex-shrink-0 bg-white/60 backdrop-blur-xl border-l border-slate-200/70 overflow-hidden relative z-10"
                >
                    <div className="w-[460px] h-full flex flex-col">
                        <header className="h-16 flex-shrink-0 border-b border-slate-200/60 flex items-center px-8 justify-between bg-white/80">
                            <div className="flex items-center gap-2">
                                <div className="p-1.5 bg-primary/10 rounded-xl">
                                    <Briefcase className="w-4 h-4 text-primary" />
                                </div>
                                <span className="font-semibold text-slate-800 text-sm tracking-tight text-[11px] uppercase tracking-[0.18em]">Case Workbench</span>
                            </div>
                            <Button variant="ghost" size="icon" onClick={handleToggleWorkbench} className="rounded-full hover:bg-slate-100 h-8 w-8">
                                <PanelRightClose className="w-4 h-4 text-slate-400" />
                            </Button>
                        </header>
                        <ScrollArea className="flex-1 bg-[#f7f8fb]">
                            <div className="p-5">
                                <AnimatePresence mode="wait">
                                    <motion.div
                                        key={activeSessionId}
                                        initial={{ opacity: 0, x: 10 }}
                                        animate={{ opacity: 1, x: 0 }}
                                        exit={{ opacity: 0, x: -10 }}
                                    >
                                        {workbenchPanel || (
                                            <div className="flex flex-col items-center justify-center py-20 text-center space-y-4">
                                                <div className="w-16 h-16 rounded-full bg-slate-100 flex items-center justify-center">
                                                    <Briefcase className="w-8 h-8 text-slate-300" />
                                                </div>
                                                <p className="text-slate-400 text-sm font-medium">当前会话暂无结构化工作台数据</p>
                                            </div>
                                        )}
                                    </motion.div>
                                </AnimatePresence>
                            </div>
                        </ScrollArea>
                    </div>
                </motion.aside>
            )}

            {/* Mobile Drawer remains but upgraded */}
            <Drawer title="案件办理工作台" open={isMobile && caseProfileOpen} onClose={() => setCaseProfileOpen(false)} width={460}>
                <div className="px-1">
                    {workbenchPanel || <Empty description="当前还没有可编辑的案件工作台" />}
                </div>
            </Drawer>

            <Dialog open={citationDrawerOpen} onOpenChange={(o) => { if(!o) { setCitationDrawerOpen(false); setCitationView(null); } }}>
                <DialogContent className="max-w-2xl max-h-[85vh] flex flex-col p-0 overflow-hidden rounded-[32px] border-0 shadow-2xl">
                    <header className="p-8 border-b border-slate-50 flex items-center justify-between bg-white flex-shrink-0">
                        <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-2xl bg-primary/10 flex items-center justify-center">
                                <FileText className="w-5 h-5 text-primary" />
                            </div>
                            <div>
                                <h2 className="text-lg font-bold text-slate-900 tracking-tight">引用原文详述</h2>
                                <p className="text-[10px] text-slate-400 font-bold uppercase tracking-widest mt-0.5">Context & Source Details</p>
                            </div>
                        </div>
                    </header>
                    <ScrollArea className="flex-1 bg-slate-50/50">
                        <div className="p-8">
                            {citationLoading ? (
                                <div className="min-h-[300px] flex flex-col items-center justify-center gap-4">
                                    <Loader2 className="w-12 h-12 animate-spin text-primary/20 stroke-[1.5px]" />
                                    <span className="text-[10px] font-bold text-slate-300 uppercase tracking-[0.2em]">Retrospective Loading</span>
                                </div>
                            ) : citationView ? (
                                <motion.div 
                                    initial={{ opacity: 0, y: 10 }}
                                    animate={{ opacity: 1, y : 0 }}
                                    className="bg-white rounded-[24px] p-8 shadow-sm border border-slate-100 text-[15px] leading-relaxed text-slate-700 whitespace-pre-wrap selection:bg-primary/10"
                                >
                                    {citationView.context_text}
                                </motion.div>
                            ) : null}
                        </div>
                    </ScrollArea>
                </DialogContent>
            </Dialog>
        </div>
    );

}

export default function ChatPage() {
    return (
        <AuthGuard>
            <ChatWorkspace />
        </AuthGuard>
    )
}
