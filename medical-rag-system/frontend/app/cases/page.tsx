'use client'

import { useEffect, useMemo, useState } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import AuthGuard from '@/components/AuthGuard'
import CaseWorkbenchPanel from '@/components/cases/CaseWorkbenchPanel'
import { SidebarMobileTrigger } from '@/components/SidebarMobileTrigger'
import { useToast } from '@/hooks/use-toast'
import { useAppSession } from '@/lib/session/AppSessionProvider'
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
    listChatSessions,
    patchChatSessionArtifact,
    patchChatSessionCaseWorkbench,
    putChatSessionEvidenceMatrix,
} from '@/lib/api/legalRag'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { Briefcase, ChevronRight, FileText, Inbox, RefreshCcw } from 'lucide-react'
import { cn } from '@/lib/utils'

function EmptyCasesState({ onGoChat }: { onGoChat: () => void }) {
    return (
        <div className="flex h-full flex-col items-center justify-center rounded-[36px] border border-dashed border-slate-200 bg-white/70 px-8 text-center shadow-[0_24px_72px_rgba(15,23,42,0.05)]">
            <div className="flex h-20 w-20 items-center justify-center rounded-[28px] bg-slate-100 text-slate-300">
                <Inbox className="h-9 w-9" />
            </div>
            <h2 className="mt-6 text-[2rem] font-semibold tracking-[-0.04em] text-slate-950">No Active Cases Yet</h2>
            <p className="mt-3 max-w-lg text-sm leading-7 text-slate-500">
                当前知识库下还没有沉淀出案件工作台。先在聊天页发起一次咨询，系统会按会话自动生成案情档案与后续材料。
            </p>
            <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
                <Button
                    onClick={onGoChat}
                    className="h-11 rounded-full bg-[#0b62d6] px-5 text-sm font-semibold text-white shadow-[0_16px_36px_rgba(11,98,214,0.28)] hover:bg-[#0a58c3]"
                >
                    前往聊天工作台
                </Button>
            </div>
        </div>
    )
}

function CasesPageContent() {
    const router = useRouter()
    const searchParams = useSearchParams()
    const { toast } = useToast()
    const { currentKnowledgeBase, currentKnowledgeBaseId } = useAppSession()

    const [sessions, setSessions] = useState<ChatSessionSummary[]>([])
    const [sessionsLoading, setSessionsLoading] = useState(true)
    const [selectedSessionId, setSelectedSessionId] = useState<string | null>(null)
    const [detailLoading, setDetailLoading] = useState(false)
    const [session, setSession] = useState<ChatSessionSummary | null>(null)
    const [caseProfile, setCaseProfile] = useState<CaseProfile | null>(null)
    const [workbench, setWorkbench] = useState<CaseWorkbenchData | null>(null)

    const querySessionId = searchParams.get('sessionId')

    async function refreshSessions(preferredSessionId?: string | null) {
        if (!currentKnowledgeBaseId) {
            setSessions([])
            setSelectedSessionId(null)
            setSessionsLoading(false)
            return
        }

        setSessionsLoading(true)
        try {
            const result = await listChatSessions(currentKnowledgeBaseId)
            const items = result.items || []
            setSessions(items)

            const nextSessionId =
                items.find((item) => item.session_id === preferredSessionId)?.session_id ||
                items.find((item) => item.session_id === querySessionId)?.session_id ||
                items[0]?.session_id ||
                null

            setSelectedSessionId(nextSessionId)
        } catch (err: any) {
            toast({
                variant: 'destructive',
                title: '加载失败',
                description: err?.message || '加载案件列表失败',
            })
        } finally {
            setSessionsLoading(false)
        }
    }

    async function refreshDetail(sessionId: string) {
        setDetailLoading(true)
        try {
            const detail = await getChatSessionDetail(sessionId)
            setSession(detail.session)
            setCaseProfile(detail.case_profile || detail.session.case_profile || null)
            setWorkbench(detail.case_workbench || null)
        } catch (err: any) {
            toast({
                variant: 'destructive',
                title: '加载失败',
                description: err?.message || '加载案件详情失败',
            })
        } finally {
            setDetailLoading(false)
        }
    }

    useEffect(() => {
        void refreshSessions(querySessionId)
    }, [currentKnowledgeBaseId, querySessionId])

    useEffect(() => {
        if (!selectedSessionId) {
            setSession(null)
            setCaseProfile(null)
            setWorkbench(null)
            return
        }

        const nextUrl = `/cases?sessionId=${encodeURIComponent(selectedSessionId)}`
        if (typeof window !== 'undefined' && window.location.pathname + window.location.search !== nextUrl) {
            router.replace(nextUrl, { scroll: false })
        }

        void refreshDetail(selectedSessionId)
    }, [router, selectedSessionId])

    const selectedSession = useMemo(
        () => sessions.find((item) => item.session_id === selectedSessionId) || null,
        [selectedSessionId, sessions]
    )

    return (
        <div className="min-h-screen bg-[#f5f5f7] px-4 py-4 md:px-6 md:py-6">
            <div className="mx-auto flex min-h-[calc(100vh-2rem)] max-w-[1600px] flex-col overflow-hidden rounded-[36px] border border-white/80 bg-[linear-gradient(180deg,rgba(255,255,255,0.88),rgba(248,250,252,0.82))] shadow-[0_32px_90px_rgba(15,23,42,0.08)] backdrop-blur-2xl">
                <header className="flex flex-wrap items-center justify-between gap-6 border-b border-slate-200/70 px-6 py-6 md:px-8">
                    <div className="space-y-2">
                        <div className="flex items-center gap-3">
                            <SidebarMobileTrigger className="bg-white md:hidden" />
                            <div className="inline-flex items-center gap-2 rounded-full bg-blue-50 px-3 py-1 text-[10px] font-semibold uppercase tracking-[0.22em] text-blue-700">
                                <Briefcase className="h-3.5 w-3.5" />
                                Case Center
                            </div>
                        </div>
                        <div>
                            <h1 className="text-[2rem] font-semibold tracking-[-0.04em] text-slate-950">案件中心</h1>
                            <p className="mt-1 text-sm leading-7 text-slate-500">
                                基于当前知识库的聊天会话，集中查看案件工作台、证据矩阵与案件产物。
                            </p>
                        </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-3">
                        <div className="rounded-full border border-slate-200 bg-white/80 px-4 py-2 text-xs font-medium text-slate-500">
                            当前知识库：<span className="font-semibold text-slate-900">{currentKnowledgeBase?.name || '未选择'}</span>
                        </div>
                        <Button
                            variant="ghost"
                            onClick={() => void refreshSessions(selectedSessionId)}
                            className="h-11 rounded-full border border-slate-200 bg-white px-4 text-sm font-semibold text-slate-700 hover:bg-slate-50"
                        >
                            <RefreshCcw className="mr-2 h-4 w-4" />
                            刷新案件列表
                        </Button>
                    </div>
                </header>

                <div className="grid min-h-0 flex-1 gap-0 lg:grid-cols-[340px_minmax(0,1fr)]">
                    <aside className="border-b border-slate-200/70 bg-white/55 px-5 py-5 lg:border-b-0 lg:border-r">
                        <div className="mb-4 flex items-center justify-between">
                            <div>
                                <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-400">Active Sessions</p>
                                <p className="mt-1 text-sm font-semibold text-slate-950">案件列表</p>
                            </div>
                            <Badge className="rounded-full border-0 bg-slate-100 px-2.5 py-1 text-[10px] font-semibold text-slate-600">
                                {sessions.length} 条
                            </Badge>
                        </div>

                        <div className="space-y-3">
                            {sessionsLoading ? (
                                <>
                                    <Skeleton className="h-28 rounded-[24px]" />
                                    <Skeleton className="h-28 rounded-[24px]" />
                                    <Skeleton className="h-28 rounded-[24px]" />
                                </>
                            ) : sessions.length ? (
                                sessions.map((item) => (
                                    <button
                                        type="button"
                                        key={item.session_id}
                                        onClick={() => setSelectedSessionId(item.session_id)}
                                        className={cn(
                                            'w-full rounded-[24px] border px-4 py-4 text-left transition-all',
                                            item.session_id === selectedSessionId
                                                ? 'border-blue-100 bg-white shadow-[0_18px_44px_rgba(15,23,42,0.08)]'
                                                : 'border-transparent bg-transparent hover:border-white/90 hover:bg-white/70'
                                        )}
                                    >
                                        <div className="flex items-start justify-between gap-3">
                                            <div className="min-w-0">
                                                <p className="truncate text-sm font-semibold text-slate-950">{item.title}</p>
                                                <p className="mt-1 line-clamp-2 text-xs leading-6 text-slate-500">
                                                    {item.preview || '等待本次咨询沉淀案件摘要。'}
                                                </p>
                                            </div>
                                            <ChevronRight className="h-4 w-4 shrink-0 text-slate-400" />
                                        </div>

                                        <div className="mt-4 flex items-center justify-between gap-3">
                                            <div className="flex items-center gap-2">
                                                <FileText className="h-3.5 w-3.5 text-slate-300" />
                                                <span className="text-[11px] text-slate-400">
                                                    {new Date(item.updated_at).toLocaleDateString('zh-CN')}
                                                </span>
                                            </div>
                                            {item.case_profile_completeness ? (
                                                <Badge
                                                    className={cn(
                                                        'rounded-full border-0 px-2.5 py-1 text-[10px] font-semibold',
                                                        item.case_profile_completeness === 'ready'
                                                            ? 'bg-emerald-100 text-emerald-700'
                                                            : item.case_profile_completeness === 'partial'
                                                              ? 'bg-amber-100 text-amber-700'
                                                              : 'bg-slate-100 text-slate-600'
                                                    )}
                                                >
                                                    {item.case_profile_completeness === 'ready'
                                                        ? '已完善'
                                                        : item.case_profile_completeness === 'partial'
                                                          ? '补充中'
                                                          : '待补充'}
                                                </Badge>
                                            ) : null}
                                        </div>
                                    </button>
                                ))
                            ) : (
                                <EmptyCasesState onGoChat={() => router.push('/chat')} />
                            )}
                        </div>
                    </aside>

                    <main className="min-h-0 bg-[radial-gradient(circle_at_top,rgba(11,98,214,0.08),transparent_34%),linear-gradient(180deg,rgba(255,255,255,0.72),rgba(248,250,252,0.88))] p-4 md:p-5">
                        {!sessionsLoading && !sessions.length ? null : selectedSessionId ? (
                            <CaseWorkbenchPanel
                                sessionId={selectedSessionId}
                                caseProfile={caseProfile}
                                workbench={workbench}
                                loading={detailLoading}
                                variant="page"
                                onPatchWorkbench={async (payload) => {
                                    const result = await patchChatSessionCaseWorkbench(selectedSessionId, payload)
                                    setWorkbench(result)
                                    return result
                                }}
                                onSaveEvidenceMatrix={async (items: Array<Pick<EvidenceMatrixItem, 'evidence_item_id' | 'status' | 'note'>>) => {
                                    const result = await putChatSessionEvidenceMatrix(selectedSessionId, items)
                                    setWorkbench(result)
                                    return result
                                }}
                                onGenerateArtifact={async (artifactType: ArtifactType, regenerateFromVersion?: number) => {
                                    const result = await generateChatSessionArtifact(selectedSessionId, {
                                        artifact_type: artifactType,
                                        regenerate_from_version: regenerateFromVersion,
                                    })
                                    setWorkbench(result.workbench)
                                    return result
                                }}
                                onGetArtifact={(artifactId: string): Promise<CaseArtifactDetail> => getChatSessionArtifact(selectedSessionId, artifactId)}
                                onUpdateArtifact={async (artifactId: string, payload: { title?: string; sections?: CaseArtifactSection[] }) => {
                                    const result = await patchChatSessionArtifact(selectedSessionId, artifactId, payload)
                                    await refreshDetail(selectedSessionId)
                                    return result
                                }}
                                onRefresh={() => refreshDetail(selectedSessionId)}
                            />
                        ) : (
                            <div className="flex h-full items-center justify-center rounded-[36px] border border-dashed border-slate-200 bg-white/70 px-8 text-center">
                                <div className="space-y-3">
                                    <h2 className="text-xl font-semibold text-slate-950">请选择一个案件</h2>
                                    <p className="text-sm leading-7 text-slate-500">
                                        左侧列表会展示当前知识库下的咨询会话。选择后即可进入完整案件工作台。
                                    </p>
                                </div>
                            </div>
                        )}
                    </main>
                </div>
            </div>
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
