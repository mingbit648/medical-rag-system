'use client'

import { useEffect, useMemo, useState } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import AuthGuard from '@/components/AuthGuard'
import CaseWorkbenchPanel from '@/components/cases/CaseWorkbenchPanel'
import type {
    ArtifactType,
    CaseArtifactDetail,
    CaseArtifactSection,
    CaseWorkbenchData,
    CaseProfile,
    ChatSessionSummary,
    EvidenceMatrixItem,
} from '@/lib/api/legalRag'
import {
    generateChatSessionArtifact,
    getChatSessionArtifact,
    getChatSessionDetail,
    patchChatSessionArtifact,
    patchChatSessionCaseWorkbench,
    putChatSessionEvidenceMatrix,
} from '@/lib/api/legalRag'

// shadcn components
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Skeleton } from '@/components/ui/skeleton'
import { SidebarMobileTrigger } from '@/components/SidebarMobileTrigger'
import { 
    ChevronLeft, 
    RefreshCcw, 
    AlertTriangle, 
    FileText, 
    LayoutDashboard,
    ArrowLeft
} from 'lucide-react'
import { motion } from 'framer-motion'
import { useToast } from '@/hooks/use-toast'

function ReadOnlyProfileCard({ caseProfile }: { caseProfile?: CaseProfile | null }) {
    const items = [
        { label: '发生地区', value: caseProfile?.incident_region || '待补充' },
        { label: '发生时间', value: caseProfile?.incident_time || '待补充' },
        { label: '核心诉求', value: caseProfile?.claim_goal || '待补充' },
        { label: '案例类型', value: caseProfile?.matter_type || '待补充' },
        { label: '劳动状态', value: caseProfile?.labor?.employment_status || '待补充' },
        { label: '工资状态', value: caseProfile?.labor?.salary_status || '待补充' },
        { label: '合同状态', value: caseProfile?.labor?.contract_status || '待补充' },
        { label: '维权阶段', value: caseProfile?.labor?.dispute_stage || '待补充' },
    ]

    return (
        <Card className="border-slate-100 shadow-sm bg-white/50 backdrop-blur-sm rounded-2xl">
            <CardHeader className="pb-3">
                <CardTitle className="text-sm font-bold text-slate-500 uppercase tracking-wider flex items-center gap-2">
                    <FileText size={14} /> 案情核心档案
                </CardTitle>
                <CardDescription className="text-xs">聊天页同步更新</CardDescription>
            </CardHeader>
            <CardContent className="grid grid-cols-1 sm:grid-cols-2 gap-x-4 gap-y-3">
                {items.map((item) => (
                    <div key={item.label} className="flex flex-col gap-0.5 border-l-2 border-slate-100 pl-3 py-0.5">
                        <span className="text-[10px] font-black text-slate-400 uppercase tracking-widest">{item.label}</span>
                        <span className="text-sm font-bold text-slate-800 line-clamp-1">{item.value}</span>
                    </div>
                ))}
                <p className="col-span-full pt-4 text-[11px] font-medium text-slate-400 italic">
                    * 完整案情摘要：{caseProfile?.facts_summary || '暂无详细描述'}
                </p>
            </CardContent>
        </Card>
    )
}

function CasesPageContent() {
    const router = useRouter()
    const { toast } = useToast()
    const searchParams = useSearchParams()
    const sessionId = searchParams.get('sessionId') || ''
    
    const [loading, setLoading] = useState(true)
    const [session, setSession] = useState<ChatSessionSummary | null>(null)
    const [caseProfile, setCaseProfile] = useState<CaseProfile | null>(null)
    const [workbench, setWorkbench] = useState<CaseWorkbenchData | null>(null)

    async function refreshDetail() {
        if (!sessionId) {
            setLoading(false)
            return
        }
        setLoading(true)
        try {
            const detail = await getChatSessionDetail(sessionId)
            setSession(detail.session)
            setCaseProfile(detail.case_profile || detail.session.case_profile || null)
            setWorkbench(detail.case_workbench || null)
        } catch (err: any) {
            toast({
                variant: "destructive",
                title: "加载失败",
                description: err?.message || '加载案件详情失败'
            })
        } finally {
            setLoading(false)
        }
    }

    useEffect(() => {
        void refreshDetail()
    }, [sessionId])

    const profileContent = useMemo(() => <ReadOnlyProfileCard caseProfile={caseProfile} />, [caseProfile])

    return (
        <div className="min-h-screen bg-[#fbfbfd]">
            {/* Apple style header background */}
            <header className="relative w-full overflow-hidden bg-slate-900 px-6 py-10 text-white">
                <div className="absolute inset-0 pointer-events-none overflow-hidden">
                    <div className="absolute -top-[20%] -left-[10%] w-[50%] h-[140%] rounded-full bg-blue-600/20 blur-[120px] animate-pulse" />
                    <div className="absolute top-[20%] -right-[5%] w-[40%] h-[120%] rounded-full bg-indigo-600/20 blur-[120px] animate-pulse [animation-delay:2s]" />
                </div>

                <div className="max-w-7xl mx-auto relative z-10 flex flex-col sm:flex-row sm:items-center justify-between gap-6">
                    <div className="space-y-2">
                        <div className="flex items-center gap-3">
                            <SidebarMobileTrigger className="bg-white/10 border-white/10 text-white hover:bg-white/15 hover:text-white" />
                            <div className="flex items-center gap-2 text-xs font-black text-blue-400 uppercase tracking-widest">
                                <LayoutDashboard size={14} /> 案例中心工作台
                            </div>
                        </div>
                        <h1 className="text-3xl font-bold tracking-tight">
                            {session?.title || '案件办理工作台'}
                        </h1>
                        <p className="text-slate-400 font-medium max-w-lg">
                            将零散的沟通结论沉淀为可编辑、标准化的办案材料包。
                        </p>
                    </div>

                    <div className="flex items-center gap-3">
                        <Button 
                            variant="ghost" 
                            onClick={() => router.push('/chat')}
                            className="bg-white/5 hover:bg-white/10 text-white border-white/10 rounded-xl px-6 h-12 font-bold transition-all"
                        >
                            <ArrowLeft size={18} className="mr-2" /> 返回聊天
                        </Button>
                        <Button 
                            onClick={() => void refreshDetail()} 
                            disabled={!sessionId}
                            className="bg-white text-slate-900 hover:bg-slate-100 rounded-xl px-6 h-12 font-bold shadow-xl shadow-white/5 transition-all active:scale-[0.98]"
                        >
                            <RefreshCcw size={18} className="mr-2" /> 刷新案件包
                        </Button>
                    </div>
                </div>
            </header>

            <main className="max-w-7xl mx-auto px-6 py-8 space-y-8">
                <Alert className="bg-amber-50 border-amber-100 text-amber-800 rounded-2xl shadow-sm">
                    <AlertTriangle className="h-4 w-4 text-amber-600" />
                    <AlertTitle className="font-bold">审核提示</AlertTitle>
                    <AlertDescription className="text-sm font-medium">
                        本页面内容由 AI 辅助生成。在导出或提交前，请务必人工核对事实描述、法律条款及赔偿金额。
                    </AlertDescription>
                </Alert>

                {!sessionId ? (
                    <Card className="border-slate-100 shadow-xl rounded-[28px] overflow-hidden p-12 text-center bg-white">
                        <div className="max-w-sm mx-auto space-y-4">
                            <div className="w-16 h-16 bg-slate-50 rounded-2xl flex items-center justify-center text-slate-300 mx-auto">
                                <FileText size={32} />
                            </div>
                            <h2 className="text-xl font-bold text-slate-800">缺失案件参数</h2>
                            <p className="text-slate-500 font-medium pb-4">
                                请先从聊天页打开具体咨询，以便载入其工作台数据。
                            </p>
                            <Button onClick={() => router.push('/chat')} className="w-full rounded-xl py-6 font-bold bg-slate-900">
                                前往聊天室
                            </Button>
                        </div>
                    </Card>
                ) : loading ? (
                    <div className="space-y-6">
                        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                            <Skeleton className="h-[200px] col-span-1 rounded-2xl" />
                            <Skeleton className="h-[200px] col-span-2 rounded-2xl" />
                        </div>
                        <Skeleton className="h-[500px] rounded-2xl" />
                    </div>
                ) : (
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                    >
                        <CaseWorkbenchPanel
                            sessionId={sessionId}
                            caseProfile={caseProfile}
                            workbench={workbench}
                            profileContent={profileContent}
                            loading={loading}
                            variant="page"
                            onOpenCaseProfile={() => router.push('/chat')}
                            onPatchWorkbench={async (payload) => {
                                const result = await patchChatSessionCaseWorkbench(sessionId, payload)
                                setWorkbench(result)
                                return result
                            }}
                            onSaveEvidenceMatrix={async (items: Array<Pick<EvidenceMatrixItem, 'evidence_item_id' | 'status' | 'note'>>) => {
                                const result = await putChatSessionEvidenceMatrix(sessionId, items)
                                setWorkbench(result)
                                return result
                            }}
                            onGenerateArtifact={async (artifactType: ArtifactType, regenerateFromVersion?: number) => {
                                const result = await generateChatSessionArtifact(sessionId, {
                                    artifact_type: artifactType,
                                    regenerate_from_version: regenerateFromVersion,
                                })
                                setWorkbench(result.workbench)
                                return result
                            }}
                            onGetArtifact={(artifactId: string): Promise<CaseArtifactDetail> => getChatSessionArtifact(sessionId, artifactId)}
                            onUpdateArtifact={async (artifactId: string, payload: { title?: string; sections?: CaseArtifactSection[] }) => {
                                const result = await patchChatSessionArtifact(sessionId, artifactId, payload)
                                await refreshDetail()
                                return result
                            }}
                            onRefresh={() => refreshDetail()}
                        />
                    </motion.div>
                )}
            </main>
        </div>
    )
}

export default function CasesPage() {
    return (
        <AuthGuard>
            <CasesPageContent />
        </AuthGuard>
    )
}
