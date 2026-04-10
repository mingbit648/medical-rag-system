'use client'

import { useEffect, useMemo, useState, type ReactNode } from 'react'
import {
    AlertCircle,
    ArrowUpRight,
    BookOpen,
    Download,
    FileEdit,
    FileText,
    Info,
    LayoutDashboard,
    Loader2,
    RefreshCcw,
    Save,
    Scale,
    Sparkles,
    Wand2,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { ScrollArea } from '@/components/ui/scroll-area'
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from '@/components/ui/select'
import { Label } from '@/components/ui/label'
import { Separator } from '@/components/ui/separator'
import type {
    ArtifactType,
    CaseArtifactDetail,
    CaseArtifactSection,
    CaseProfile,
    CaseProfileFieldKey,
    CaseWorkbenchData,
    CaseWorkbenchSummary,
    ClaimItem,
    EvidenceMatrixItem,
} from '@/lib/api/legalRag'
import { exportCaseArtifact, type ArtifactExportFormat } from '@/lib/chat/caseArtifactExport'
import {
    formatMissingCaseFields,
    getCaseProfileCompletenessText,
    getWorkflowStageLabel,
    WORKFLOW_STAGE_ORDER,
} from '@/lib/chat/sessionState'
import { useToast } from '@/hooks/use-toast'

export type WorkbenchTabKey = 'profile' | 'claims' | 'evidence' | 'artifacts'

const EMPTY_CLAIM_ITEMS: ClaimItem[] = []
const EMPTY_EVIDENCE_ITEMS: EvidenceMatrixItem[] = []
const EMPTY_ARTIFACT_SUMMARIES: CaseWorkbenchData['artifacts'] = []

const ARTIFACT_TYPE_LABELS: Record<ArtifactType, string> = {
    consultation_memo: '咨询纪要',
    evidence_directory: '证据目录',
    arbitration_application: '劳动仲裁申请书草稿',
}

const CLAIM_STATUS_META: Record<string, { label: string; className: string }> = {
    ready: { label: '可主张', className: 'bg-emerald-100 text-emerald-700' },
    needs_info: { label: '待补事实', className: 'bg-amber-100 text-amber-700' },
}

const EVIDENCE_STATUS_OPTIONS = [
    { value: 'missing', label: '待补材料' },
    { value: 'ready', label: '已具备' },
    { value: 'weak', label: '证据薄弱' },
    { value: 'not_applicable', label: '暂不适用' },
] as const

const EVIDENCE_STATUS_META: Record<string, { label: string; className: string }> = {
    missing: { label: '待补材料', className: 'bg-amber-100 text-amber-700' },
    ready: { label: '已具备', className: 'bg-emerald-100 text-emerald-700' },
    weak: { label: '证据薄弱', className: 'bg-red-100 text-red-700' },
    not_applicable: { label: '暂不适用', className: 'bg-slate-100 text-slate-700' },
}

const STAGE_TO_TAB: Record<string, WorkbenchTabKey> = {
    intake: 'profile',
    clarify: 'profile',
    issue_identification: 'claims',
    compensation_estimate: 'claims',
    evidence_checklist: 'evidence',
    action_plan: 'artifacts',
    summary: 'artifacts',
}

const MATTER_TYPE_OPTIONS = [
    { value: 'labor', label: '劳动争议' },
    { value: 'contract', label: '合同纠纷' },
    { value: 'loan', label: '借贷纠纷' },
    { value: 'marriage', label: '婚姻家事' },
    { value: 'tort', label: '侵权纠纷' },
    { value: 'other', label: '其他' },
]

const EMPLOYMENT_STATUS_OPTIONS = [
    { value: 'employed', label: '在职' },
    { value: 'dismissed', label: '被辞退/解除' },
    { value: 'resigned', label: '主动离职' },
]

const CONTRACT_STATUS_OPTIONS = [
    { value: 'signed', label: '已签书面合同' },
    { value: 'unsigned', label: '未签书面合同' },
    { value: 'unknown', label: '暂不明确' },
]

const SALARY_STATUS_OPTIONS = [
    { value: 'normal', label: '正常发放' },
    { value: 'owed', label: '存在拖欠' },
    { value: 'unknown', label: '暂不明确' },
]

const DISPUTE_STAGE_OPTIONS = [
    { value: 'negotiation', label: '协商阶段' },
    { value: 'complaint', label: '投诉/监察阶段' },
    { value: 'arbitration', label: '仲裁阶段' },
    { value: 'litigation', label: '诉讼阶段' },
    { value: 'unknown', label: '暂不明确' },
]

const SOCIAL_INSURANCE_OPTIONS = [
    { value: 'paid', label: '正常缴纳' },
    { value: 'partial', label: '部分缴纳' },
    { value: 'unpaid', label: '未缴纳' },
    { value: 'unknown', label: '暂不明确' },
]

const WAGE_ARREARS_OPTIONS = [
    { value: 'owed', label: '存在欠薪' },
    { value: 'none', label: '不存在欠薪' },
    { value: 'unknown', label: '暂不明确' },
]

const OVERTIME_OPTIONS = [
    { value: 'yes', label: '存在加班争议' },
    { value: 'no', label: '暂未涉及' },
    { value: 'unknown', label: '暂不明确' },
]

function normalizeSummary(summary?: CaseWorkbenchSummary | null): CaseWorkbenchSummary {
    return {
        case_title: summary?.case_title || '',
        claimant_name: summary?.claimant_name || '',
        respondent_name: summary?.respondent_name || '',
        notes: summary?.notes || '',
    }
}

function buildClaimDraftMap(items: ClaimItem[]) {
    return items.reduce<Record<string, string>>((acc, item) => {
        acc[item.claim_type] = item.note || ''
        return acc
    }, {})
}

function buildEvidenceDraft(items: EvidenceMatrixItem[]) {
    return items.map((item) => ({ ...item, note: item.note || '', status: item.status || 'missing' }))
}

function getEvidenceCounts(items: EvidenceMatrixItem[]) {
    return items.reduce<Record<string, number>>((acc, item) => {
        const status = item.status || 'missing'
        acc[status] = (acc[status] || 0) + 1
        return acc
    }, {})
}

function getWorkflowProgress(stage?: string) {
    const index = Math.max(0, WORKFLOW_STAGE_ORDER.indexOf((stage as any) || 'intake'))
    return Math.round(((index + 1) / WORKFLOW_STAGE_ORDER.length) * 100)
}

function cloneProfile(profile?: CaseProfile | null): Partial<CaseProfile> {
    if (!profile) {
        return {
            labor: {},
        }
    }

    return {
        ...profile,
        labor: { ...(profile.labor || {}) },
    }
}

export interface CaseWorkbenchPanelProps {
    sessionId: string
    caseProfile?: CaseProfile | null
    workbench?: CaseWorkbenchData | null
    profileContent?: ReactNode
    profileAction?: ReactNode
    loading?: boolean
    variant?: 'sidebar' | 'page'
    onOpenCaseProfile?: (fields?: CaseProfileFieldKey[]) => void
    onPatchWorkbench?: (payload: {
        case_profile?: Partial<CaseProfile>
        claim_items?: Array<Pick<ClaimItem, 'claim_type' | 'note'>>
        summary?: Partial<CaseWorkbenchSummary>
    }) => Promise<CaseWorkbenchData>
    onSaveEvidenceMatrix?: (items: Array<Pick<EvidenceMatrixItem, 'evidence_item_id' | 'status' | 'note'>>) => Promise<CaseWorkbenchData>
    onGenerateArtifact?: (artifactType: ArtifactType, regenerateFromVersion?: number) => Promise<{ artifact: CaseArtifactDetail; workbench: CaseWorkbenchData }>
    onGetArtifact?: (artifactId: string) => Promise<CaseArtifactDetail>
    onUpdateArtifact?: (artifactId: string, payload: { title?: string; sections?: CaseArtifactSection[] }) => Promise<CaseArtifactDetail>
    onOpenCasePage?: () => void
    onRefresh?: () => Promise<void> | void
}

export default function CaseWorkbenchPanel({
    sessionId,
    caseProfile,
    workbench,
    profileContent,
    profileAction,
    loading = false,
    variant = 'sidebar',
    onOpenCaseProfile,
    onPatchWorkbench,
    onSaveEvidenceMatrix,
    onGenerateArtifact,
    onGetArtifact,
    onUpdateArtifact,
    onOpenCasePage,
    onRefresh,
}: CaseWorkbenchPanelProps) {
    const { toast } = useToast()
    const caseRecord = workbench?.case_record ?? null
    const claimItems = workbench?.claim_items ?? EMPTY_CLAIM_ITEMS
    const evidenceItems = workbench?.evidence_items ?? EMPTY_EVIDENCE_ITEMS
    const artifactSummaries = workbench?.artifacts ?? EMPTY_ARTIFACT_SUMMARIES

    const [activeTab, setActiveTab] = useState<WorkbenchTabKey>('profile')
    const [profileData, setProfileData] = useState<Partial<CaseProfile>>(cloneProfile(caseProfile))
    const [summaryDraft, setSummaryDraft] = useState<CaseWorkbenchSummary>(normalizeSummary(caseRecord?.summary))
    const [claimDrafts, setClaimDrafts] = useState<Record<string, string>>(buildClaimDraftMap(claimItems))
    const [evidenceDrafts, setEvidenceDrafts] = useState<EvidenceMatrixItem[]>(buildEvidenceDraft(evidenceItems))
    const [selectedArtifactId, setSelectedArtifactId] = useState<string | null>(artifactSummaries[0]?.artifact_id || null)
    const [artifactCache, setArtifactCache] = useState<Record<string, CaseArtifactDetail>>({})
    const [artifactDetail, setArtifactDetail] = useState<CaseArtifactDetail | null>(null)
    const [profileSaving, setProfileSaving] = useState(false)
    const [claimsSaving, setClaimsSaving] = useState(false)
    const [evidenceSaving, setEvidenceSaving] = useState(false)
    const [artifactSaving, setArtifactSaving] = useState(false)
    const [artifactLoading, setArtifactLoading] = useState(false)
    const [generatingType, setGeneratingType] = useState<ArtifactType | null>(null)

    const workflow = caseRecord?.workflow
    const workflowStage = workflow?.workflow_stage || 'intake'
    const followUpFields = workflow?.follow_up_fields || workflow?.missing_case_fields || caseProfile?.missing_fields || []
    const evidenceCounts = useMemo(() => getEvidenceCounts(evidenceDrafts), [evidenceDrafts])
    const workflowProgress = getWorkflowProgress(workflowStage)
    const artifactSections = artifactDetail?.content.sections || []
    const completenessText = getCaseProfileCompletenessText(caseProfile?.completeness)

    useEffect(() => {
        setProfileData(cloneProfile(caseProfile))
    }, [caseProfile])

    useEffect(() => {
        setSummaryDraft(normalizeSummary(caseRecord?.summary))
        setClaimDrafts(buildClaimDraftMap(claimItems))
        setEvidenceDrafts(buildEvidenceDraft(evidenceItems))
        setSelectedArtifactId((current) => {
            if (current && artifactSummaries.some((item) => item.artifact_id === current)) {
                return current
            }
            return artifactSummaries[0]?.artifact_id || null
        })
    }, [caseRecord?.summary, claimItems, evidenceItems, artifactSummaries])

    useEffect(() => {
        setActiveTab(STAGE_TO_TAB[workflowStage] || 'profile')
    }, [workflowStage, sessionId])

    useEffect(() => {
        let cancelled = false

        async function loadArtifactDetail() {
            if (!selectedArtifactId || !onGetArtifact) {
                setArtifactDetail(null)
                return
            }
            if (artifactCache[selectedArtifactId]) {
                setArtifactDetail(artifactCache[selectedArtifactId])
                return
            }

            setArtifactLoading(true)
            try {
                const detail = await onGetArtifact(selectedArtifactId)
                if (cancelled) return
                setArtifactCache((prev) => ({ ...prev, [selectedArtifactId]: detail }))
                setArtifactDetail(detail)
            } catch (err: any) {
                if (!cancelled) {
                    toast({ variant: 'destructive', description: err?.message || '加载案件产物失败' })
                }
            } finally {
                if (!cancelled) setArtifactLoading(false)
            }
        }

        void loadArtifactDetail()
        return () => {
            cancelled = true
        }
    }, [artifactCache, onGetArtifact, selectedArtifactId, toast])

    const missingFieldsText = formatMissingCaseFields(followUpFields)

    const profileOverview = useMemo(
        () => [
            { label: '案情完整度', value: completenessText },
            { label: '当前阶段', value: getWorkflowStageLabel(workflowStage) || '案情接收' },
            { label: '纠纷地区', value: caseProfile?.incident_region || '待补充' },
            { label: '月平均工资', value: caseProfile?.labor?.avg_month_salary ? `¥ ${caseProfile.labor.avg_month_salary}` : '待补充' },
        ],
        [caseProfile?.incident_region, caseProfile?.labor?.avg_month_salary, completenessText, workflowStage]
    )

    const updateLabor = (field: keyof NonNullable<CaseProfile['labor']>, value: string | null) => {
        setProfileData((prev) => ({
            ...prev,
            labor: {
                ...(prev.labor || {}),
                [field]: value,
            },
        }))
    }

    async function handleSaveProfile() {
        if (!onPatchWorkbench) return
        setProfileSaving(true)
        try {
            await onPatchWorkbench({
                case_profile: profileData,
                summary: summaryDraft,
            })
            toast({ description: '案情档案已保存' })
        } catch (err: any) {
            toast({ variant: 'destructive', description: err?.message || '保存案情档案失败' })
        } finally {
            setProfileSaving(false)
        }
    }

    async function handleSaveClaims() {
        if (!onPatchWorkbench || !claimItems.length) return
        setClaimsSaving(true)
        try {
            await onPatchWorkbench({
                claim_items: claimItems.map((item) => ({
                    claim_type: item.claim_type,
                    note: claimDrafts[item.claim_type] || '',
                })),
            })
            toast({ description: '请求事项备注已保存' })
        } catch (err: any) {
            toast({ variant: 'destructive', description: err?.message || '保存请求事项失败' })
        } finally {
            setClaimsSaving(false)
        }
    }

    async function handleSaveEvidence() {
        if (!onSaveEvidenceMatrix) return
        setEvidenceSaving(true)
        try {
            await onSaveEvidenceMatrix(
                evidenceDrafts.map((item) => ({
                    evidence_item_id: item.evidence_item_id,
                    status: item.status,
                    note: item.note || '',
                }))
            )
            toast({ description: '证据矩阵已保存' })
        } catch (err: any) {
            toast({ variant: 'destructive', description: err?.message || '保存证据矩阵失败' })
        } finally {
            setEvidenceSaving(false)
        }
    }

    async function handleGenerateArtifact(artifactType: ArtifactType, regenerateFromVersion?: number) {
        if (!onGenerateArtifact) return
        setGeneratingType(artifactType)
        try {
            const result = await onGenerateArtifact(artifactType, regenerateFromVersion)
            setArtifactCache((prev) => ({ ...prev, [result.artifact.artifact_id]: result.artifact }))
            setSelectedArtifactId(result.artifact.artifact_id)
            setArtifactDetail(result.artifact)
            setActiveTab('artifacts')
            toast({ description: `${ARTIFACT_TYPE_LABELS[artifactType]}已生成` })
        } catch (err: any) {
            toast({ variant: 'destructive', description: err?.message || `生成${ARTIFACT_TYPE_LABELS[artifactType]}失败` })
        } finally {
            setGeneratingType(null)
        }
    }

    async function handleSaveArtifact() {
        if (!artifactDetail || !onUpdateArtifact) return
        setArtifactSaving(true)
        try {
            const saved = await onUpdateArtifact(artifactDetail.artifact_id, {
                title: artifactDetail.title,
                sections: artifactSections,
            })
            setArtifactCache((prev) => ({ ...prev, [saved.artifact_id]: saved }))
            setArtifactDetail(saved)
            toast({ description: '案件产物已保存' })
        } catch (err: any) {
            toast({ variant: 'destructive', description: err?.message || '保存案件产物失败' })
        } finally {
            setArtifactSaving(false)
        }
    }

    async function handleExportArtifact(format: ArtifactExportFormat) {
        if (!artifactDetail) return
        try {
            await exportCaseArtifact(artifactDetail, format)
            toast({ description: `${artifactDetail.title} 已导出为 ${format.toUpperCase()}` })
        } catch (err: any) {
            toast({ variant: 'destructive', description: err?.message || '导出案件产物失败' })
        }
    }

    const renderSelectField = (
        label: string,
        value: string | null | undefined,
        onValueChange: (value: string) => void,
        options: Array<{ value: string; label: string }>
    ) => (
        <div className="space-y-2">
            <Label className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-400">{label}</Label>
            <Select value={value || undefined} onValueChange={onValueChange}>
                <SelectTrigger className="h-11 rounded-2xl border-slate-200 bg-white px-4 text-sm font-medium">
                    <SelectValue placeholder="请选择" />
                </SelectTrigger>
                <SelectContent className="rounded-2xl border-slate-200 shadow-xl">
                    {options.map((option) => (
                        <SelectItem key={option.value} value={option.value} className="rounded-xl text-sm font-medium">
                            {option.label}
                        </SelectItem>
                    ))}
                </SelectContent>
            </Select>
        </div>
    )

    const renderInputField = (
        label: string,
        value: string | null | undefined,
        onChange: (value: string) => void,
        placeholder: string
    ) => (
        <div className="space-y-2">
            <Label className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-400">{label}</Label>
            <Input
                value={value || ''}
                onChange={(event) => onChange(event.target.value)}
                placeholder={placeholder}
                className="h-11 rounded-2xl border-slate-200 bg-white px-4 text-sm font-medium"
            />
        </div>
    )

    return (
        <section
            className={cn(
                'flex h-full min-h-0 flex-col overflow-hidden rounded-[32px] border border-white/80 bg-[linear-gradient(180deg,rgba(255,255,255,0.92),rgba(248,250,252,0.88))] shadow-[0_24px_72px_rgba(15,23,42,0.08)] backdrop-blur-2xl',
                variant === 'page' ? 'w-full' : 'h-full'
            )}
        >
            <header className="flex items-center justify-between gap-4 border-b border-slate-200/70 px-6 py-5">
                <div className="space-y-1">
                    <div className="inline-flex items-center gap-2 rounded-full bg-blue-50 px-3 py-1 text-[10px] font-semibold uppercase tracking-[0.22em] text-blue-700">
                        <Sparkles className="h-3.5 w-3.5" />
                        Current Workspace
                    </div>
                    <div className="flex items-center gap-3">
                        <h2 className="text-lg font-semibold tracking-[-0.03em] text-slate-950">业务协作台</h2>
                        <Badge className="rounded-full border-0 bg-slate-100 px-2.5 py-1 text-[10px] font-semibold text-slate-600">
                            {getWorkflowStageLabel(workflowStage) || '案情接收'}
                        </Badge>
                    </div>
                </div>

                <div className="flex items-center gap-2">
                    {onRefresh ? (
                        <Button
                            variant="ghost"
                            size="icon"
                            onClick={() => void onRefresh()}
                            className="h-10 w-10 rounded-2xl text-slate-500 hover:bg-slate-100 hover:text-slate-900"
                        >
                            <RefreshCcw className="h-4 w-4" />
                        </Button>
                    ) : null}
                    {onOpenCasePage && variant === 'sidebar' ? (
                        <Button
                            variant="ghost"
                            size="icon"
                            onClick={onOpenCasePage}
                            className="h-10 w-10 rounded-2xl text-slate-500 hover:bg-slate-100 hover:text-slate-900"
                        >
                            <LayoutDashboard className="h-4 w-4" />
                        </Button>
                    ) : null}
                </div>
            </header>

            <div className="flex-1 min-h-0 overflow-hidden px-4 pb-4 pt-4">
                {loading ? (
                    <div className="flex h-full flex-col items-center justify-center gap-4 rounded-[28px] border border-dashed border-slate-200 bg-white/60">
                        <Loader2 className="h-8 w-8 animate-spin text-[#0b62d6]" />
                        <p className="text-sm font-medium text-slate-500">正在准备案件工作台...</p>
                    </div>
                ) : !workbench ? (
                    <div className="flex h-full flex-col items-center justify-center gap-5 rounded-[28px] border border-dashed border-slate-200 bg-white/60 px-8 text-center">
                        <div className="flex h-16 w-16 items-center justify-center rounded-[24px] bg-slate-100 text-slate-300">
                            <Scale className="h-8 w-8" />
                        </div>
                        <div className="space-y-2">
                            <h3 className="text-base font-semibold text-slate-900">暂无案件数据</h3>
                            <p className="max-w-sm text-sm leading-7 text-slate-500">
                                请先在聊天工作台发起劳动争议咨询。系统会在回答过程中逐步构建案情、主张、证据矩阵和案件产物。
                            </p>
                        </div>
                    </div>
                ) : (
                    <Tabs value={activeTab} onValueChange={(value) => setActiveTab(value as WorkbenchTabKey)} className="flex h-full min-h-0 flex-col">
                        <div className="mb-4 rounded-[28px] border border-white/80 bg-white/80 px-4 py-4 shadow-[0_12px_32px_rgba(15,23,42,0.04)]">
                            <div className="mb-4 flex flex-wrap items-start justify-between gap-4">
                                <div className="space-y-2">
                                    <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-400">
                                        Workflow Progress
                                    </p>
                                    <div className="flex flex-wrap items-center gap-2">
                                        <span className="text-sm font-semibold text-slate-950">
                                            {workflow?.identified_issues?.length
                                                ? `核心争议：${workflow.identified_issues.join('、')}`
                                                : '系统正在根据当前事实持续更新案件结构。'}
                                        </span>
                                    </div>
                                </div>
                                <div className="text-right">
                                    <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-400">Profile Readiness</p>
                                    <p className="mt-1 text-sm font-semibold text-slate-950">{workflowProgress}%</p>
                                </div>
                            </div>

                            <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                                <div className="h-full rounded-full bg-[#0b62d6]" style={{ width: `${workflowProgress}%` }} />
                            </div>

                            <div className="mt-4 flex flex-wrap gap-2">
                                {WORKFLOW_STAGE_ORDER.map((stage) => {
                                    const currentIndex = Math.max(0, WORKFLOW_STAGE_ORDER.indexOf(workflowStage as any))
                                    const index = WORKFLOW_STAGE_ORDER.indexOf(stage)
                                    const active = stage === workflowStage
                                    const done = index < currentIndex

                                    return (
                                        <div
                                            key={stage}
                                            className={cn(
                                                'inline-flex items-center gap-2 rounded-full px-3 py-1.5 text-[11px] font-medium',
                                                active
                                                    ? 'bg-blue-50 text-blue-700'
                                                    : done
                                                      ? 'bg-slate-100 text-slate-700'
                                                      : 'bg-slate-50 text-slate-400'
                                            )}
                                        >
                                            <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-white text-[10px] font-semibold shadow-sm">
                                                {index + 1}
                                            </span>
                                            {getWorkflowStageLabel(stage)}
                                        </div>
                                    )
                                })}
                            </div>
                        </div>

                        {missingFieldsText ? (
                            <Alert className="mb-4 rounded-[24px] border-amber-200 bg-amber-50 text-amber-900">
                                <AlertCircle className="h-4 w-4 text-amber-600" />
                                <AlertDescription className="flex flex-wrap items-center justify-between gap-3 text-sm leading-6">
                                    <span>当前仍缺少关键信息：{missingFieldsText}</span>
                                    {onOpenCaseProfile ? (
                                        <Button
                                            type="button"
                                            variant="ghost"
                                            className="h-9 rounded-full bg-white/90 px-4 text-xs font-semibold text-amber-800 hover:bg-white"
                                            onClick={() => onOpenCaseProfile(followUpFields)}
                                        >
                                            去补充
                                            <ArrowUpRight className="ml-1.5 h-3.5 w-3.5" />
                                        </Button>
                                    ) : null}
                                </AlertDescription>
                            </Alert>
                        ) : null}

                        <TabsList className="grid h-auto grid-cols-4 rounded-[22px] bg-slate-100/80 p-1">
                            <TabsTrigger value="profile" className="rounded-[18px] py-2.5 text-sm font-medium data-[state=active]:bg-white data-[state=active]:text-slate-950 data-[state=active]:shadow-sm">
                                案情
                            </TabsTrigger>
                            <TabsTrigger value="claims" className="rounded-[18px] py-2.5 text-sm font-medium data-[state=active]:bg-white data-[state=active]:text-slate-950 data-[state=active]:shadow-sm">
                                主张
                            </TabsTrigger>
                            <TabsTrigger value="evidence" className="rounded-[18px] py-2.5 text-sm font-medium data-[state=active]:bg-white data-[state=active]:text-slate-950 data-[state=active]:shadow-sm">
                                证据
                            </TabsTrigger>
                            <TabsTrigger value="artifacts" className="rounded-[18px] py-2.5 text-sm font-medium data-[state=active]:bg-white data-[state=active]:text-slate-950 data-[state=active]:shadow-sm">
                                产物
                            </TabsTrigger>
                        </TabsList>

                        <div className="mt-4 flex-1 min-h-0 overflow-hidden rounded-[28px] border border-white/80 bg-white/80 shadow-[0_12px_32px_rgba(15,23,42,0.04)]">
                            <TabsContent value="profile" className="m-0 h-full">
                                <ScrollArea className="h-full px-5 py-5">
                                    <div className="space-y-6">
                                        <div className="grid gap-3 md:grid-cols-2">
                                            {profileOverview.map((item) => (
                                                <div key={item.label} className="rounded-[22px] border border-slate-100 bg-slate-50/90 px-4 py-4">
                                                    <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-400">{item.label}</p>
                                                    <p className="mt-2 text-sm font-semibold text-slate-950">{item.value || '待补充'}</p>
                                                </div>
                                            ))}
                                        </div>

                                        <div className="rounded-[26px] border border-slate-100 bg-slate-50/70 p-5">
                                            <div className="mb-5 flex items-center justify-between gap-4">
                                                <div>
                                                    <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-400">Case Summary</p>
                                                    <h3 className="mt-1 text-base font-semibold text-slate-950">结构化案情档案</h3>
                                                </div>
                                                {profileAction}
                                            </div>

                                            <div className="grid gap-4 md:grid-cols-2">
                                                {renderInputField('案件标题', summaryDraft.case_title, (value) => setSummaryDraft((prev) => ({ ...prev, case_title: value })), '例如：违法解除劳动合同')}
                                                {renderInputField('申请人', summaryDraft.claimant_name, (value) => setSummaryDraft((prev) => ({ ...prev, claimant_name: value })), '劳动者姓名')}
                                                {renderInputField('被申请人', summaryDraft.respondent_name, (value) => setSummaryDraft((prev) => ({ ...prev, respondent_name: value })), '公司名称')}
                                                {renderSelectField('纠纷类型', profileData.matter_type, (value) => setProfileData((prev) => ({ ...prev, matter_type: value as any })), MATTER_TYPE_OPTIONS)}
                                                {renderInputField('发生地区', profileData.incident_region, (value) => setProfileData((prev) => ({ ...prev, incident_region: value })), '例如：广东深圳')}
                                                {renderInputField('发生时间', profileData.incident_time, (value) => setProfileData((prev) => ({ ...prev, incident_time: value })), '例如：2024年10月')}
                                                {renderInputField('核心诉求', profileData.claim_goal, (value) => setProfileData((prev) => ({ ...prev, claim_goal: value })), '例如：主张违法解除赔偿金')}
                                                {renderInputField('月平均工资', profileData.labor?.avg_month_salary, (value) => updateLabor('avg_month_salary', value), '例如：15000')}
                                                {renderInputField('解除/辞退原因', profileData.labor?.termination_reason, (value) => updateLabor('termination_reason', value), '例如：经营性裁员')}
                                                {renderInputField('入职时间', profileData.labor?.employment_start_date, (value) => updateLabor('employment_start_date', value), '例如：2021-03')}
                                                {renderInputField('解除时间', profileData.labor?.termination_date, (value) => updateLabor('termination_date', value), '例如：2024-10-18')}
                                                {renderInputField('欠薪金额/月份', profileData.labor?.wage_arrears_amount_or_months, (value) => updateLabor('wage_arrears_amount_or_months', value), '例如：两个月/16000 元')}
                                                {renderSelectField('劳动状态', profileData.labor?.employment_status, (value) => updateLabor('employment_status', value as any), EMPLOYMENT_STATUS_OPTIONS)}
                                                {renderSelectField('合同状态', profileData.labor?.contract_status, (value) => updateLabor('contract_status', value as any), CONTRACT_STATUS_OPTIONS)}
                                                {renderSelectField('工资状态', profileData.labor?.salary_status, (value) => updateLabor('salary_status', value as any), SALARY_STATUS_OPTIONS)}
                                                {renderSelectField('维权阶段', profileData.labor?.dispute_stage, (value) => updateLabor('dispute_stage', value as any), DISPUTE_STAGE_OPTIONS)}
                                                {renderSelectField('社保情况', profileData.labor?.social_insurance_status, (value) => updateLabor('social_insurance_status', value as any), SOCIAL_INSURANCE_OPTIONS)}
                                                {renderSelectField('欠薪情况', profileData.labor?.wage_arrears_status, (value) => updateLabor('wage_arrears_status', value as any), WAGE_ARREARS_OPTIONS)}
                                                {renderSelectField('加班争议', profileData.labor?.overtime_dispute, (value) => updateLabor('overtime_dispute', value as any), OVERTIME_OPTIONS)}
                                            </div>

                                            <div className="mt-4 grid gap-4">
                                                <div className="space-y-2">
                                                    <Label className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-400">案情摘要</Label>
                                                    <Textarea
                                                        value={profileData.facts_summary || ''}
                                                        onChange={(event) => setProfileData((prev) => ({ ...prev, facts_summary: event.target.value }))}
                                                        placeholder="补充事实经过、劳动关系状态、争议起因和当前证据情况。"
                                                        className="min-h-[132px] rounded-[22px] border-slate-200 bg-white px-4 py-3 text-sm leading-7"
                                                    />
                                                </div>
                                                <div className="space-y-2">
                                                    <Label className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-400">工作台备注</Label>
                                                    <Textarea
                                                        value={summaryDraft.notes || ''}
                                                        onChange={(event) => setSummaryDraft((prev) => ({ ...prev, notes: event.target.value }))}
                                                        placeholder="记录当前阶段判断、补充提问方向或人工审核提醒。"
                                                        className="min-h-[112px] rounded-[22px] border-slate-200 bg-white px-4 py-3 text-sm leading-7"
                                                    />
                                                </div>
                                            </div>
                                        </div>

                                        {profileContent ? (
                                            <div className="rounded-[26px] border border-slate-100 bg-white p-5">
                                                <div className="mb-4">
                                                    <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-400">Quick Workbench</p>
                                                    <h3 className="mt-1 text-base font-semibold text-slate-950">聊天侧快速档案</h3>
                                                </div>
                                                {profileContent}
                                            </div>
                                        ) : null}
                                    </div>
                                </ScrollArea>
                            </TabsContent>

                            <TabsContent value="claims" className="m-0 h-full">
                                <ScrollArea className="h-full px-5 py-5">
                                    <div className="space-y-4">
                                        {claimItems.length ? (
                                            claimItems.map((item) => {
                                                const statusMeta = CLAIM_STATUS_META[item.status] || {
                                                    label: item.status,
                                                    className: 'bg-slate-100 text-slate-700',
                                                }

                                                return (
                                                    <div key={item.claim_type} className="rounded-[24px] border border-slate-100 bg-slate-50/80 p-5">
                                                        <div className="flex flex-wrap items-start justify-between gap-3">
                                                            <div className="space-y-2">
                                                                <div className="flex items-center gap-2">
                                                                    <h3 className="text-base font-semibold text-slate-950">{item.title}</h3>
                                                                    <Badge className={cn('rounded-full border-0 px-2.5 py-1 text-[10px] font-semibold', statusMeta.className)}>
                                                                        {statusMeta.label}
                                                                    </Badge>
                                                                </div>
                                                                <p className="text-sm leading-7 text-slate-500">
                                                                    {item.reasoning || '当前还没有更细的法律推导，请补充事实后再次生成。'}
                                                                </p>
                                                            </div>
                                                            <div className="rounded-[20px] bg-white px-4 py-3 text-right shadow-sm">
                                                                <p className="text-[10px] font-semibold uppercase tracking-[0.16em] text-slate-400">估算金额</p>
                                                                <p className="mt-1 text-sm font-semibold text-slate-950">
                                                                    {item.estimated_amount !== null && item.estimated_amount !== undefined
                                                                        ? `¥ ${item.estimated_amount}`
                                                                        : '待测算'}
                                                                </p>
                                                            </div>
                                                        </div>

                                                        {item.formula ? (
                                                            <div className="mt-4 rounded-[18px] bg-white px-4 py-3 text-sm text-slate-600 shadow-sm">
                                                                计算逻辑：{item.formula}
                                                            </div>
                                                        ) : null}

                                                        {item.blocking_fields?.length ? (
                                                            <div className="mt-4 flex flex-wrap gap-2">
                                                                {item.blocking_fields.map((field) => (
                                                                    <Badge key={field} className="rounded-full border-0 bg-red-100 px-2.5 py-1 text-[10px] font-semibold text-red-700">
                                                                        缺失：{field}
                                                                    </Badge>
                                                                ))}
                                                            </div>
                                                        ) : null}

                                                        <div className="mt-4 space-y-2">
                                                            <Label className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-400">人工备注</Label>
                                                            <Textarea
                                                                value={claimDrafts[item.claim_type] || ''}
                                                                onChange={(event) =>
                                                                    setClaimDrafts((prev) => ({
                                                                        ...prev,
                                                                        [item.claim_type]: event.target.value,
                                                                    }))
                                                                }
                                                                placeholder="记录补充材料、审查意见或与当事人确认后的口径。"
                                                                className="min-h-[110px] rounded-[22px] border-slate-200 bg-white px-4 py-3 text-sm leading-7"
                                                            />
                                                        </div>
                                                    </div>
                                                )
                                            })
                                        ) : (
                                            <EmptyPlaceholder
                                                title="暂未识别出明确请求事项"
                                                description="继续补充事实，工作台会在识别争议点和测算条件后自动生成主张清单。"
                                            />
                                        )}

                                        <Button
                                            variant="ghost"
                                            className="h-12 w-full rounded-[20px] border border-dashed border-slate-200 bg-white text-sm font-semibold text-slate-500 hover:bg-slate-50"
                                        >
                                            <Wand2 className="mr-2 h-4 w-4" />
                                            录入手动主张
                                        </Button>
                                    </div>
                                </ScrollArea>
                            </TabsContent>
                            <TabsContent value="evidence" className="m-0 h-full">
                                <ScrollArea className="h-full px-5 py-5">
                                    <div className="space-y-4">
                                        <div className="grid gap-3 md:grid-cols-4">
                                            {EVIDENCE_STATUS_OPTIONS.map((option) => (
                                                <div key={option.value} className="rounded-[22px] border border-slate-100 bg-slate-50/80 px-4 py-4">
                                                    <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-400">{option.label}</p>
                                                    <p className="mt-2 text-lg font-semibold text-slate-950">{evidenceCounts[option.value] || 0}</p>
                                                </div>
                                            ))}
                                        </div>

                                        {evidenceDrafts.length ? (
                                            evidenceDrafts.map((item) => {
                                                const statusMeta = EVIDENCE_STATUS_META[item.status] || EVIDENCE_STATUS_META.missing

                                                return (
                                                    <div key={item.evidence_item_id} className="rounded-[24px] border border-slate-100 bg-slate-50/80 p-5">
                                                        <div className="flex flex-wrap items-start justify-between gap-3">
                                                            <div className="space-y-2">
                                                                <div className="flex items-center gap-2">
                                                                    <h3 className="text-base font-semibold text-slate-950">{item.title}</h3>
                                                                    <Badge className={cn('rounded-full border-0 px-2.5 py-1 text-[10px] font-semibold', statusMeta.className)}>
                                                                        {statusMeta.label}
                                                                    </Badge>
                                                                </div>
                                                                <p className="text-sm leading-7 text-slate-500">
                                                                    证明目的：{item.purpose || '待补充证明目的'}
                                                                </p>
                                                            </div>

                                                            <div className="w-full max-w-[220px] space-y-2">
                                                                <Label className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-400">材料状态</Label>
                                                                <Select
                                                                    value={item.status}
                                                                    onValueChange={(value) =>
                                                                        setEvidenceDrafts((prev) =>
                                                                            prev.map((draft) =>
                                                                                draft.evidence_item_id === item.evidence_item_id
                                                                                    ? { ...draft, status: value as any }
                                                                                    : draft
                                                                            )
                                                                        )
                                                                    }
                                                                >
                                                                    <SelectTrigger className="h-11 rounded-2xl border-slate-200 bg-white px-4 text-sm font-medium">
                                                                        <SelectValue placeholder="选择状态" />
                                                                    </SelectTrigger>
                                                                    <SelectContent className="rounded-2xl border-slate-200 shadow-xl">
                                                                        {EVIDENCE_STATUS_OPTIONS.map((option) => (
                                                                            <SelectItem key={option.value} value={option.value} className="rounded-xl text-sm font-medium">
                                                                                {option.label}
                                                                            </SelectItem>
                                                                        ))}
                                                                    </SelectContent>
                                                                </Select>
                                                            </div>
                                                        </div>

                                                        <div className="mt-4 grid gap-4 md:grid-cols-2">
                                                            <div className="rounded-[20px] bg-white px-4 py-4 shadow-sm">
                                                                <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-400">材料提示</p>
                                                                <p className="mt-2 text-sm leading-7 text-slate-600">
                                                                    {item.source_hint || '待补充证据来源提示'}
                                                                </p>
                                                            </div>
                                                            <div className="space-y-2">
                                                                <Label className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-400">人工备注</Label>
                                                                <Textarea
                                                                    value={item.note || ''}
                                                                    onChange={(event) =>
                                                                        setEvidenceDrafts((prev) =>
                                                                            prev.map((draft) =>
                                                                                draft.evidence_item_id === item.evidence_item_id
                                                                                    ? { ...draft, note: event.target.value }
                                                                                    : draft
                                                                            )
                                                                        )
                                                                    }
                                                                    placeholder="记录现有材料、补证计划或风险判断。"
                                                                    className="min-h-[110px] rounded-[22px] border-slate-200 bg-white px-4 py-3 text-sm leading-7"
                                                                />
                                                            </div>
                                                        </div>
                                                    </div>
                                                )
                                            })
                                        ) : (
                                            <EmptyPlaceholder
                                                title="证据矩阵尚未生成"
                                                description="当系统识别出争议点并具备足够案情后，会自动生成对应的证据准备清单。"
                                            />
                                        )}
                                    </div>
                                </ScrollArea>
                            </TabsContent>

                            <TabsContent value="artifacts" className="m-0 h-full">
                                <div className="grid h-full min-h-0 gap-0 lg:grid-cols-[320px_minmax(0,1fr)]">
                                    <div className="border-b border-slate-100 px-5 py-5 lg:border-b-0 lg:border-r">
                                        <div className="space-y-4">
                                            <div>
                                                <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-400">Generate</p>
                                                <h3 className="mt-1 text-base font-semibold text-slate-950">案件产物</h3>
                                            </div>

                                            <div className="space-y-3">
                                                {(Object.keys(ARTIFACT_TYPE_LABELS) as ArtifactType[]).map((artifactType) => (
                                                    <Button
                                                        key={artifactType}
                                                        variant="ghost"
                                                        className="h-auto w-full justify-between rounded-[20px] border border-slate-200 bg-white px-4 py-4 text-left hover:bg-slate-50"
                                                        onClick={() => void handleGenerateArtifact(artifactType)}
                                                        disabled={generatingType === artifactType}
                                                    >
                                                        <div>
                                                            <p className="text-sm font-semibold text-slate-950">{ARTIFACT_TYPE_LABELS[artifactType]}</p>
                                                            <p className="mt-1 text-xs leading-5 text-slate-500">
                                                                {artifactType === 'consultation_memo'
                                                                    ? '沉淀当前咨询结论与下一步建议。'
                                                                    : artifactType === 'evidence_directory'
                                                                      ? '按争议点整理证据目录与证明目的。'
                                                                      : '生成劳动仲裁申请书初稿。'}
                                                            </p>
                                                        </div>
                                                        {generatingType === artifactType ? (
                                                            <Loader2 className="h-4 w-4 animate-spin text-[#0b62d6]" />
                                                        ) : (
                                                            <Sparkles className="h-4 w-4 text-[#0b62d6]" />
                                                        )}
                                                    </Button>
                                                ))}
                                            </div>

                                            <Separator />

                                            <div className="space-y-3">
                                                {artifactSummaries.length ? (
                                                    artifactSummaries.map((item) => (
                                                        <button
                                                            type="button"
                                                            key={item.artifact_id}
                                                            onClick={() => setSelectedArtifactId(item.artifact_id)}
                                                            className={cn(
                                                                'w-full rounded-[20px] border px-4 py-4 text-left transition-all',
                                                                selectedArtifactId === item.artifact_id
                                                                    ? 'border-blue-100 bg-blue-50/60'
                                                                    : 'border-slate-200 bg-white hover:bg-slate-50'
                                                            )}
                                                        >
                                                            <div className="flex items-start justify-between gap-3">
                                                                <div className="min-w-0">
                                                                    <p className="truncate text-sm font-semibold text-slate-950">{item.title}</p>
                                                                    <p className="mt-1 text-xs leading-5 text-slate-500">
                                                                        版本 {item.version} · {ARTIFACT_TYPE_LABELS[item.artifact_type]}
                                                                    </p>
                                                                </div>
                                                                <FileText className="h-4 w-4 shrink-0 text-slate-400" />
                                                            </div>
                                                        </button>
                                                    ))
                                                ) : (
                                                    <EmptyPlaceholder
                                                        title="还没有生成案件产物"
                                                        description="在事实、主张和证据较完整时生成纪要、证据目录和仲裁申请书。"
                                                    />
                                                )}
                                            </div>
                                        </div>
                                    </div>

                                    <div className="min-h-0">
                                        <ScrollArea className="h-full px-5 py-5">
                                            {artifactLoading ? (
                                                <div className="flex h-full min-h-[320px] flex-col items-center justify-center gap-4">
                                                    <Loader2 className="h-8 w-8 animate-spin text-[#0b62d6]" />
                                                    <p className="text-sm font-medium text-slate-500">正在加载产物详情...</p>
                                                </div>
                                            ) : artifactDetail ? (
                                                <div className="space-y-5">
                                                    <div className="flex flex-wrap items-start justify-between gap-4">
                                                        <div className="space-y-2">
                                                            <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-400">Detail Editor</p>
                                                            <Input
                                                                value={artifactDetail.title}
                                                                onChange={(event) =>
                                                                    setArtifactDetail((prev) =>
                                                                        prev ? { ...prev, title: event.target.value, content: { ...prev.content, title: event.target.value } } : prev
                                                                    )
                                                                }
                                                                className="h-11 rounded-2xl border-slate-200 bg-white px-4 text-sm font-semibold"
                                                            />
                                                        </div>

                                                        <div className="flex flex-wrap items-center gap-2">
                                                            <Button type="button" variant="ghost" className="h-10 rounded-full border border-slate-200 bg-white px-4 text-xs font-semibold text-slate-600 hover:bg-slate-50" onClick={() => void handleExportArtifact('txt')}>
                                                                <Download className="mr-2 h-4 w-4" />
                                                                TXT
                                                            </Button>
                                                            <Button type="button" variant="ghost" className="h-10 rounded-full border border-slate-200 bg-white px-4 text-xs font-semibold text-slate-600 hover:bg-slate-50" onClick={() => void handleExportArtifact('docx')}>
                                                                <Download className="mr-2 h-4 w-4" />
                                                                DOCX
                                                            </Button>
                                                            <Button type="button" variant="ghost" className="h-10 rounded-full border border-slate-200 bg-white px-4 text-xs font-semibold text-slate-600 hover:bg-slate-50" onClick={() => void handleExportArtifact('pdf')}>
                                                                <Download className="mr-2 h-4 w-4" />
                                                                PDF
                                                            </Button>
                                                        </div>
                                                    </div>

                                                    <div className="space-y-4">
                                                        {artifactSections.map((section, index) => (
                                                            <div key={section.id || index} className="rounded-[24px] border border-slate-100 bg-slate-50/80 p-5">
                                                                <div className="mb-3 flex items-center gap-2">
                                                                    <FileEdit className="h-4 w-4 text-slate-400" />
                                                                    <Input
                                                                        value={section.title}
                                                                        onChange={(event) =>
                                                                            setArtifactDetail((prev) =>
                                                                                prev
                                                                                    ? {
                                                                                          ...prev,
                                                                                          content: {
                                                                                              ...prev.content,
                                                                                              sections: prev.content.sections.map((item, itemIndex) =>
                                                                                                  itemIndex === index ? { ...item, title: event.target.value } : item
                                                                                              ),
                                                                                          },
                                                                                      }
                                                                                    : prev
                                                                            )
                                                                        }
                                                                        className="h-10 rounded-2xl border-slate-200 bg-white px-4 text-sm font-semibold"
                                                                    />
                                                                </div>
                                                                <Textarea
                                                                    value={section.body}
                                                                    onChange={(event) =>
                                                                        setArtifactDetail((prev) =>
                                                                            prev
                                                                                ? {
                                                                                      ...prev,
                                                                                      content: {
                                                                                          ...prev.content,
                                                                                          sections: prev.content.sections.map((item, itemIndex) =>
                                                                                              itemIndex === index ? { ...item, body: event.target.value } : item
                                                                                          ),
                                                                                      },
                                                                                  }
                                                                                : prev
                                                                        )
                                                                    }
                                                                    className="min-h-[180px] rounded-[22px] border-slate-200 bg-white px-4 py-3 text-sm leading-7"
                                                                />
                                                            </div>
                                                        ))}
                                                    </div>
                                                </div>
                                            ) : (
                                                <EmptyPlaceholder
                                                    title="请选择左侧产物查看详情"
                                                    description="你也可以直接在左侧生成新的咨询纪要、证据目录或劳动仲裁申请书草稿。"
                                                />
                                            )}
                                        </ScrollArea>
                                    </div>
                                </div>
                            </TabsContent>
                        </div>
                    </Tabs>
                )}
            </div>

            {!loading && workbench ? (
                <footer className="border-t border-slate-200/70 bg-white/90 px-5 py-4">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                        <div className="flex items-center gap-2 text-xs text-slate-500">
                            <Info className="h-4 w-4" />
                            <span>当前编辑内容与聊天工作台共用同一案件模型。</span>
                        </div>

                        <div className="flex flex-wrap items-center gap-2">
                            {activeTab === 'profile' ? (
                                <Button onClick={() => void handleSaveProfile()} disabled={profileSaving} className="h-11 rounded-full bg-[#0b62d6] px-5 text-sm font-semibold text-white shadow-[0_16px_36px_rgba(11,98,214,0.28)] hover:bg-[#0a58c3]">
                                    {profileSaving ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Save className="mr-2 h-4 w-4" />}
                                    保存案情档案
                                </Button>
                            ) : null}

                            {activeTab === 'claims' ? (
                                <Button onClick={() => void handleSaveClaims()} disabled={claimsSaving || !claimItems.length} className="h-11 rounded-full bg-[#0b62d6] px-5 text-sm font-semibold text-white shadow-[0_16px_36px_rgba(11,98,214,0.28)] hover:bg-[#0a58c3]">
                                    {claimsSaving ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Save className="mr-2 h-4 w-4" />}
                                    保存主张备注
                                </Button>
                            ) : null}

                            {activeTab === 'evidence' ? (
                                <Button onClick={() => void handleSaveEvidence()} disabled={evidenceSaving || !evidenceDrafts.length} className="h-11 rounded-full bg-[#0b62d6] px-5 text-sm font-semibold text-white shadow-[0_16px_36px_rgba(11,98,214,0.28)] hover:bg-[#0a58c3]">
                                    {evidenceSaving ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Save className="mr-2 h-4 w-4" />}
                                    保存证据矩阵
                                </Button>
                            ) : null}

                            {activeTab === 'artifacts' ? (
                                <Button onClick={() => void handleSaveArtifact()} disabled={artifactSaving || !artifactDetail} className="h-11 rounded-full bg-[#0b62d6] px-5 text-sm font-semibold text-white shadow-[0_16px_36px_rgba(11,98,214,0.28)] hover:bg-[#0a58c3]">
                                    {artifactSaving ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Save className="mr-2 h-4 w-4" />}
                                    保存案件产物
                                </Button>
                            ) : null}
                        </div>
                    </div>
                </footer>
            ) : null}
        </section>
    )
}

function EmptyPlaceholder({ title, description }: { title: string; description: string }) {
    return (
        <div className="flex min-h-[220px] flex-col items-center justify-center gap-4 rounded-[24px] border border-dashed border-slate-200 bg-slate-50/60 px-8 text-center">
            <div className="flex h-14 w-14 items-center justify-center rounded-[20px] bg-white text-slate-300 shadow-sm">
                <BookOpen className="h-7 w-7" />
            </div>
            <div className="space-y-2">
                <h3 className="text-base font-semibold text-slate-900">{title}</h3>
                <p className="max-w-sm text-sm leading-7 text-slate-500">{description}</p>
            </div>
        </div>
    )
}
