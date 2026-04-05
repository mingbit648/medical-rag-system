'use client'

import { useEffect, useMemo, useState, type ReactNode } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { 
    AlertCircle, 
    Check, 
    ChevronRight, 
    Clock, 
    FileText, 
    History, 
    Info, 
    Layers, 
    Loader2, 
    MoreHorizontal, 
    Plus, 
    RefreshCcw, 
    Save, 
    Scale, 
    Zap,
    Download,
    FileEdit,
    BookOpen,
    LayoutDashboard,
    ChevronDown
} from 'lucide-react'
import { cn } from '@/lib/utils'

// shadcn components
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle, CardDescription, CardFooter } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Tooltip, TooltipProvider, TooltipTrigger, TooltipContent } from '@/components/ui/tooltip'
import { ScrollArea } from '@/components/ui/scroll-area'
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from '@/components/ui/select'
import { Separator } from '@/components/ui/separator'
import { Label } from '@/components/ui/label'

import type {
    ArtifactType,
    CaseArtifactDetail,
    CaseArtifactSection,
    CaseWorkbenchData,
    CaseWorkbenchSummary,
    CaseProfile,
    CaseProfileFieldKey,
    ClaimItem,
    EvidenceMatrixItem,
} from '@/lib/api/legalRag'
import { exportCaseArtifact, type ArtifactExportFormat } from '@/lib/chat/caseArtifactExport'
import { formatMissingCaseFields, getCaseProfileCompletenessText, getWorkflowStageLabel, WORKFLOW_STAGE_ORDER } from '@/lib/chat/sessionState'
import { useToast } from '@/hooks/use-toast'
import WBProfileBasic from './wb-profile-basic'
import WBProfileLabor from './wb-profile-labor'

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
    const [profileSubTab, setProfileSubTab] = useState<'basic' | 'labor' | 'background'>('basic')
    const [profileData, setProfileData] = useState<Partial<CaseProfile>>({})
    const [isSaving, setIsSaving] = useState(false)
    const [summaryDraft, setSummaryDraft] = useState<CaseWorkbenchSummary>(normalizeSummary(caseRecord?.summary))
    const [claimDrafts, setClaimDrafts] = useState<Record<string, string>>(buildClaimDraftMap(claimItems))
    const [evidenceDrafts, setEvidenceDrafts] = useState<EvidenceMatrixItem[]>(buildEvidenceDraft(evidenceItems))
    const [selectedArtifactId, setSelectedArtifactId] = useState<string | null>(artifactSummaries[0]?.artifact_id || null)
    const [artifactCache, setArtifactCache] = useState<Record<string, CaseArtifactDetail>>({})
    const [artifactDetail, setArtifactDetail] = useState<CaseArtifactDetail | null>(null)
    const [artifactLoading, setArtifactLoading] = useState(false)
    const [summarySaving, setSummarySaving] = useState(false)
    const [claimsSaving, setClaimsSaving] = useState(false)
    const [evidenceSaving, setEvidenceSaving] = useState(false)
    const [artifactSaving, setArtifactSaving] = useState(false)
    const [generatingType, setGeneratingType] = useState<ArtifactType | null>(null)
    
    const workflow = caseRecord?.workflow
    const workflowStage = workflow?.workflow_stage || 'intake'
    const followUpFields = workflow?.follow_up_fields || workflow?.missing_case_fields || caseProfile?.missing_fields || []
    const evidenceCounts = useMemo(() => getEvidenceCounts(evidenceDrafts), [evidenceDrafts])
    const artifactSections = artifactDetail?.content?.sections || []

    useEffect(() => {
        if (!workbench) {
            setSummaryDraft(normalizeSummary())
            setClaimDrafts({})
            setEvidenceDrafts([])
            setSelectedArtifactId(null)
            setArtifactDetail(null)
            return
        }

        setSummaryDraft(normalizeSummary(caseRecord?.summary))
        setClaimDrafts(buildClaimDraftMap(claimItems))
        setEvidenceDrafts(buildEvidenceDraft(evidenceItems))
        setSelectedArtifactId((current) => {
            if (current && artifactSummaries.some((item) => item.artifact_id === current)) {
                return current
            }
            return artifactSummaries[0]?.artifact_id || null
        })
    }, [workbench])

    useEffect(() => {
        if (caseProfile) {
            setProfileData(caseProfile)
        }
    }, [caseProfile])

    const handleProfileChange = (newData: Partial<CaseProfile>) => {
        setProfileData(newData)
    }

    const handleGlobalSave = async () => {
        if (!onPatchWorkbench) return
        setIsSaving(true)
        try {
            await onPatchWorkbench({ case_profile: profileData })
            toast({ description: '案件档案已成功保存' })
        } catch (err: any) {
            toast({ variant: 'destructive', description: err?.message || '保存失败' })
        } finally {
            setIsSaving(false)
        }
    }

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
    }, [artifactCache, onGetArtifact, selectedArtifactId])

    async function handleSaveSummary() {
        if (!onPatchWorkbench) return
        setSummarySaving(true)
        try {
            await onPatchWorkbench({ summary: summaryDraft })
            toast({ description: '案件摘要已保存' })
        } catch (err: any) {
            toast({ variant: 'destructive', description: err?.message || '保存案件摘要失败' })
        } finally {
            setSummarySaving(false)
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
            toast({ description: '产物编辑内容已保存' })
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

    // Helper: Step Item Component (Compact MacOS Style)
    const StepIndicator = () => (
        <div className="flex items-center gap-1.5 w-full overflow-x-auto pb-4 scrollbar-hide py-1">
            {WORKFLOW_STAGE_ORDER.map((item, index) => {
                const isCurrent = workflowStage === item
                const isCompleted = WORKFLOW_STAGE_ORDER.indexOf(workflowStage as any) > index
                return (
                    <div key={item} className="flex items-center gap-1.5 shrink-0">
                        <div className={cn(
                            "w-5 h-5 rounded-full flex items-center justify-center text-[10px] font-bold transition-all duration-300",
                            isCurrent ? "bg-primary text-white shadow-sm" : 
                            isCompleted ? "bg-primary/20 text-primary" : "bg-black/5 dark:bg-white/5 text-muted-foreground/40"
                        )}>
                            {isCompleted ? <Check size={10} /> : index + 1}
                        </div>
                        <span className={cn(
                            "text-[10px] font-bold whitespace-nowrap",
                            isCurrent ? "text-foreground" : "text-muted-foreground/50"
                        )}>
                            {getWorkflowStageLabel(item)}
                        </span>
                        {index < WORKFLOW_STAGE_ORDER.length - 1 && (
                            <div className="w-2 h-[1px] bg-black/5 dark:bg-white/5 mx-0.5 shrink-0" />
                        )}
                    </div>
                )
            })}
        </div>
    )

    return (
        <Card className={cn(
            "border-none bg-transparent rounded-none overflow-hidden transition-all duration-500",
            variant === 'sidebar' ? "h-screen flex flex-col" : "w-full"
        )}>
            <CardHeader className="bg-transparent border-b border-black/[0.03] dark:border-white/[0.03] pb-6 px-6">
                <div className="flex items-center justify-between gap-4">
                    <div className="space-y-1">
                        <div className="flex items-center gap-1.5 text-[10px] font-black text-primary uppercase tracking-[0.1em]">
                            <Zap size={12} fill="currentColor" className="opacity-80" /> Case Workbench v3
                        </div>
                        <CardTitle className="text-lg font-bold tracking-tight text-foreground">
                            业务协作台
                        </CardTitle>
                    </div>
                    <div className="flex items-center gap-2">
                        {onRefresh && (
                            <Button variant="ghost" size="icon" onClick={() => void onRefresh()} className="h-8 w-8 rounded-lg hover:bg-black/5 dark:hover:bg-white/5 transition-all text-muted-foreground/40 hover:text-foreground">
                                <RefreshCcw size={14} />
                            </Button>
                        )}
                        {onOpenCasePage && variant === 'sidebar' && (
                            <Button variant="ghost" size="icon" onClick={onOpenCasePage} className="h-8 w-8 rounded-lg hover:bg-black/5 dark:hover:bg-white/5 transition-all text-muted-foreground/40 hover:text-foreground">
                                <LayoutDashboard size={14} />
                            </Button>
                        )}
                    </div>
                </div>
            </CardHeader>

            <div className="flex-1 overflow-hidden flex flex-col px-6">
                <main className="flex-1 overflow-y-auto no-scrollbar pb-6">
                    <div className="py-4">
                        {loading ? (
                            <div className="flex flex-col items-center justify-center py-20 gap-4">
                                <Loader2 size={32} className="animate-spin text-primary opacity-60" />
                                <p className="text-xs font-bold text-muted-foreground tracking-widest uppercase text-center">Initializing Workbench...</p>
                            </div>
                        ) : !workbench ? (
                            <div className="flex flex-col items-center justify-center py-20 gap-4 text-center">
                                <div className="w-16 h-16 bg-black/5 rounded-3xl flex items-center justify-center text-muted-foreground/30">
                                    <Scale size={40} strokeWidth={1} />
                                </div>
                                <div className="space-y-1 max-w-[240px]">
                                    <h3 className="text-sm font-bold text-foreground">暂无案件数据</h3>
                                    <p className="text-[11px] text-muted-foreground font-medium leading-relaxed">
                                        请先在聊天室发起劳动争议咨询，系统将为您自动构建办案材料库。
                                    </p>
                                </div>
                            </div>
                        ) : (
                            <Tabs value={activeTab} onValueChange={(v) => setActiveTab(v as WorkbenchTabKey)} className="w-full flex flex-col h-full bg-transparent">
                                <TabsList className="w-full bg-black/5 dark:bg-white/5 p-1 rounded-xl h-10 mb-6 shrink-0">
                                    <TabsTrigger value="profile" className="flex-1 rounded-lg font-bold text-[11px] data-[state=active]:bg-white dark:data-[state=active]:bg-white/10 data-[state=active]:shadow-sm transition-all text-muted-foreground">案情</TabsTrigger>
                                    <TabsTrigger value="claims" className="flex-1 rounded-lg font-bold text-[11px] data-[state=active]:bg-white dark:data-[state=active]:bg-white/10 data-[state=active]:shadow-sm transition-all text-muted-foreground">主张</TabsTrigger>
                                    <TabsTrigger value="evidence" className="flex-1 rounded-lg font-bold text-[11px] data-[state=active]:bg-white dark:data-[state=active]:bg-white/10 data-[state=active]:shadow-sm transition-all text-muted-foreground">证据</TabsTrigger>
                                    <TabsTrigger value="artifacts" className="flex-1 rounded-lg font-bold text-[11px] data-[state=active]:bg-white dark:data-[state=active]:bg-white/10 data-[state=active]:shadow-sm transition-all text-muted-foreground">产物</TabsTrigger>
                                </TabsList>

                                <div className="flex-1 overflow-hidden min-h-[420px]">
                                    {/* Tabs Content */}
                                    <TabsContent value="profile" className="m-0 h-full flex flex-col space-y-6 animate-in fade-in duration-500">
                                        {/* Workflow & Progress */}
                                        <div className="space-y-4 shrink-0">
                                            <Alert className="bg-primary/5 border-transparent text-primary rounded-xl">
                                                <Info className="h-4 w-4 text-primary" />
                                                <AlertDescription className="text-[10px] font-bold leading-relaxed">
                                                    {workflow?.identified_issues?.length ? 
                                                        `核心争议点：${workflow.identified_issues.join('、')}` : 
                                                        '系统建议：继续补充必要的事实档案，以自动生成证据矩阵。'}
                                                </AlertDescription>
                                            </Alert>

                                            <div className="flex flex-col gap-3">
                                                <div className="flex items-center justify-between">
                                                    <div className="flex items-center gap-1.5">
                                                        <Badge className="bg-primary hover:bg-primary text-white font-bold px-2 py-0.5 rounded-lg text-[9px] uppercase tracking-tighter">{getWorkflowStageLabel(workflowStage) || '案情接收'}</Badge>
                                                        <span className="text-[10px] font-bold text-muted-foreground/60 uppercase">档案评分</span>
                                                    </div>
                                                    <span className="text-[10px] font-black text-primary">65%</span>
                                                </div>
                                                <div className="h-1.5 w-full bg-black/5 dark:bg-white/5 rounded-full overflow-hidden">
                                                    <div className="h-full bg-primary transition-all duration-1000" style={{ width: '65%' }} />
                                                </div>
                                            </div>

                                            <StepIndicator />
                                        </div>

                                        <div className="flex-1 flex flex-col overflow-hidden pt-2">
                                            <Tabs value={profileSubTab} onValueChange={(v) => setProfileSubTab(v as any)} className="w-full flex flex-col h-full">
                                                <TabsList className="bg-transparent border-b border-black/[0.03] w-full justify-start rounded-none h-9 p-0 gap-6 shrink-0">
                                                    <TabsTrigger value="basic" className="bg-transparent border-b-2 border-transparent data-[state=active]:border-primary data-[state=active]:text-foreground rounded-none px-0 text-[11px] font-bold h-full transition-none">基础事实</TabsTrigger>
                                                    <TabsTrigger value="labor" className="bg-transparent border-b-2 border-transparent data-[state=active]:border-primary data-[state=active]:text-foreground rounded-none px-0 text-[11px] font-bold h-full transition-none">用工详情</TabsTrigger>
                                                    <TabsTrigger value="background" className="bg-transparent border-b-2 border-transparent data-[state=active]:border-primary data-[state=active]:text-foreground rounded-none px-0 text-[11px] font-bold h-full transition-none">争议背景</TabsTrigger>
                                                </TabsList>
                                                
                                                <div className="flex-1 overflow-y-auto no-scrollbar py-6">
                                                    <TabsContent value="basic" className="m-0 focus-visible:ring-0">
                                                        <WBProfileBasic data={profileData} onChange={handleProfileChange} />
                                                    </TabsContent>
                                                    <TabsContent value="labor" className="m-0 focus-visible:ring-0">
                                                        <WBProfileLabor data={profileData} onChange={handleProfileChange} />
                                                    </TabsContent>
                                                    <TabsContent value="background" className="m-0 focus-visible:ring-0 space-y-4">
                                                        <div className="space-y-1.5">
                                                            <Label className="text-[10px] font-bold text-muted-foreground/60 uppercase tracking-wider ml-1">案情简述</Label>
                                                            <Textarea
                                                                value={profileData.facts_summary || ''}
                                                                placeholder="请补充核心争议或经过..."
                                                                onChange={(e) => handleProfileChange({ ...profileData, facts_summary: e.target.value })}
                                                                className="min-h-[160px] rounded-xl bg-black/5 dark:bg-white/5 border-transparent focus:bg-white dark:focus:bg-white/10 shadow-none transition-all text-sm font-medium leading-relaxed resize-none"
                                                            />
                                                        </div>
                                                    </TabsContent>
                                                </div>
                                            </Tabs>
                                        </div>
                                    </TabsContent>

                                    <TabsContent value="claims" className="m-0 h-full flex flex-col animate-in fade-in duration-500">
                                        <div className="overflow-y-auto no-scrollbar flex-1 py-4 space-y-4">
                                            {claimItems.map((item) => (
                                                <div key={item.claim_type} className="group p-4 rounded-xl bg-black/5 dark:bg-white/5 border border-transparent hover:border-black/5 transition-all space-y-3">
                                                    <div className="flex items-start justify-between">
                                                        <div className="space-y-1">
                                                            <div className="text-[10px] font-black text-primary/60 uppercase tracking-tighter">Item Detail</div>
                                                            <h4 className="text-sm font-bold text-foreground">{item.title}</h4>
                                                        </div>
                                                        <Badge variant="secondary" className="text-[9px] font-bold bg-white dark:bg-white/10 shadow-sm border-none">预计 {item.estimated_amount || 0} 元</Badge>
                                                    </div>
                                                    <p className="text-[11px] text-muted-foreground leading-relaxed">
                                                        {item.reasoning || item.note || '暂无详细法律推导分析。'}
                                                    </p>
                                                    <div className="flex flex-wrap items-center gap-1.5 pt-1">
                                                        {item.blocking_fields?.map(f => (
                                                            <Badge key={f} variant="outline" className="text-[9px] border-red-500/20 text-red-500 bg-red-500/5 px-2 py-0">缺失: {f}</Badge>
                                                        ))}
                                                    </div>
                                                </div>
                                            ))}
                                            <Button variant="ghost" className="w-full border-dashed border-2 border-black/5 rounded-xl h-11 text-[11px] font-bold text-muted-foreground hover:bg-black/5">
                                                <Plus size={14} className="mr-2" /> 录入手动主张
                                            </Button>
                                        </div>
                                    </TabsContent>

                                    <TabsContent value="evidence" className="m-0 h-full flex flex-col animate-in fade-in duration-500">
                                        <div className="overflow-y-auto no-scrollbar flex-1 py-4 space-y-4">
                                            {evidenceDrafts.map((item, idx) => (
                                                <div key={item.evidence_item_id} className="p-4 rounded-xl bg-black/5 dark:bg-white/5 space-y-3">
                                                    <div className="flex items-center gap-3">
                                                        <span className="text-[10px] font-black text-muted-foreground/30">{String(idx + 1).padStart(2, '0')}</span>
                                                        <h4 className="text-xs font-bold flex-1">{item.title}</h4>
                                                        <div className={cn("w-2 h-2 rounded-full shadow-sm", item.status === 'ready' ? "bg-emerald-500" : "bg-amber-500")} />
                                                    </div>
                                                    <div className="space-y-1">
                                                        <div className="text-[10px] font-bold text-muted-foreground/50 uppercase tracking-tighter">证明目的</div>
                                                        <p className="text-[11px] italic text-muted-foreground">{item.purpose || '待完善目的描述'}</p>
                                                    </div>
                                                </div>
                                            ))}
                                        </div>
                                    </TabsContent>
                                    
                                    <TabsContent value="artifacts" className="m-0 h-full flex flex-col animate-in fade-in duration-500">
                                        <div className="overflow-y-auto no-scrollbar flex-1 py-4 space-y-4">
                                            {artifactSummaries.map((item) => (
                                                <div 
                                                    key={item.artifact_id}
                                                    onClick={() => setSelectedArtifactId(item.artifact_id)}
                                                    className={cn(
                                                        "p-4 rounded-2xl border-2 transition-all cursor-pointer flex items-center justify-between gap-4",
                                                        selectedArtifactId === item.artifact_id ? "bg-primary/5 border-primary" : "bg-white dark:bg-white/5 border-transparent"
                                                    )}
                                                >
                                                    <div className="flex items-center gap-3">
                                                        <div className="h-10 w-10 rounded-xl bg-primary/10 text-primary flex items-center justify-center">
                                                            <FileText size={18} />
                                                        </div>
                                                        <div>
                                                            <h5 className="text-xs font-bold">{item.title}</h5>
                                                            <span className="text-[10px] text-muted-foreground">Version {item.version}</span>
                                                        </div>
                                                    </div>
                                                    <ChevronRight size={14} className="text-muted-foreground/40" />
                                                </div>
                                            ))}
                                        </div>
                                    </TabsContent>
                                </div>
                            </Tabs>
                        )}
                    </div>
                </main>
            </div>

            <CardFooter className="shrink-0 bg-white/80 dark:bg-black/40 backdrop-blur-md border-t border-black/[0.03] dark:border-white/[0.03] p-4 flex items-center gap-3">
                <Button 
                    onClick={handleGlobalSave} 
                    disabled={isSaving}
                    className="flex-1 bg-primary text-white rounded-xl h-11 font-bold shadow-lg shadow-primary/20 active:scale-95 transition-all"
                >
                    {isSaving ? (
                        <RefreshCcw className="mr-2 h-4 w-4 animate-spin" />
                    ) : (
                        <Save className="mr-2 h-4 w-4" />
                    )}
                    确认并保存
                </Button>
                <div className="h-11 w-11 rounded-xl bg-black/5 dark:bg-white/5 flex items-center justify-center cursor-pointer hover:bg-black/10 transition-all">
                    <Zap size={18} className="text-muted-foreground/40" />
                </div>
            </CardFooter>
        </Card>
    )
}

function MetaBox({ icon: Icon, label, value }: { icon: any, label: string, value: string }) {
    return (
        <div className="bg-slate-50 border border-slate-100 rounded-2xl p-4 flex items-center gap-4 group hover:bg-white hover:border-blue-100 transition-all duration-300">
            <div className="w-10 h-10 rounded-xl bg-white shadow-sm flex items-center justify-center text-slate-400 group-hover:text-blue-500 transition-colors">
                <Icon size={18} />
            </div>
            <div className="flex flex-col">
                <span className="text-[10px] font-black text-slate-400 uppercase tracking-widest leading-none mb-1">{label}</span>
                <span className="text-sm font-bold text-slate-900 tracking-tight">{value}</span>
            </div>
        </div>
    )
}

function EmptyPlaceholder({ title, description }: { title: string, description: string }) {
    return (
        <div className="flex flex-col items-center justify-center py-20 gap-4 text-center bg-slate-50/50 rounded-3xl border-2 border-dashed border-slate-100">
            <div className="w-16 h-16 bg-white rounded-3xl shadow-sm flex items-center justify-center text-slate-200">
                <BookOpen size={40} strokeWidth={1} />
            </div>
            <div className="space-y-1 max-w-[280px]">
                <h3 className="text-sm font-bold text-slate-800 tracking-tight">{title}</h3>
                <p className="text-[11px] text-slate-400 font-medium leading-relaxed">
                    {description}
                </p>
            </div>
        </div>
    )
}
