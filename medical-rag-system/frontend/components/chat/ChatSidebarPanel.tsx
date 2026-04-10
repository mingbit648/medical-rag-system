'use client'

import { MessageSquarePlus, Plus, Trash2 } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { ScrollArea } from '@/components/ui/scroll-area'
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from '@/components/ui/select'
import { useSidebar } from '@/lib/context/sidebar-context'
import type { ChatSessionSummary, KnowledgeBaseSummary } from '@/lib/api/legalRag'
import { getCaseProfileCompletenessText } from '@/lib/chat/sessionState'

interface ChatSidebarPanelProps {
    activeSessionId: string | null
    currentKnowledgeBaseId: string | null
    knowledgeBases: KnowledgeBaseSummary[]
    sessions: ChatSessionSummary[]
    streaming: boolean
    userLabel: string
    onSwitchKnowledgeBase: (kbId: string) => void
    onNewChat: () => void
    onSelectSession: (sessionId: string) => Promise<void> | void
    onDeleteSession: (sessionId: string) => Promise<void> | void
}

function getCompletionWidth(completeness?: string | null) {
    if (completeness === 'ready') return '100%'
    if (completeness === 'partial') return '68%'
    return '22%'
}

export function ChatSidebarPanel({
    activeSessionId,
    currentKnowledgeBaseId,
    knowledgeBases,
    sessions,
    streaming,
    userLabel,
    onSwitchKnowledgeBase,
    onNewChat,
    onSelectSession,
    onDeleteSession,
}: ChatSidebarPanelProps) {
    const { closeMobileSidebar } = useSidebar()

    const handleNewChat = () => {
        onNewChat()
        closeMobileSidebar()
    }

    const handleSelectSession = async (sessionId: string) => {
        closeMobileSidebar()
        await onSelectSession(sessionId)
    }

    return (
        <div className="flex h-full min-h-0 flex-col bg-transparent">
            <div className="border-b border-slate-200/70 px-4 py-4">
                <div className="mb-4 flex items-start gap-3 rounded-[24px] border border-white/80 bg-white/70 p-4 shadow-[0_18px_40px_rgba(15,23,42,0.05)] backdrop-blur-2xl">
                    <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-[#0b62d6] text-white shadow-[0_10px_30px_rgba(11,98,214,0.26)]">
                        <MessageSquarePlus className="h-4.5 w-4.5" />
                    </div>
                    <div className="min-w-0 flex-1 space-y-1">
                        <p className="text-[10px] font-semibold uppercase tracking-[0.24em] text-slate-400">Chat Workspace</p>
                        <h2 className="truncate text-[17px] font-semibold tracking-[-0.03em] text-slate-950">聊天工作台</h2>
                        <p className="truncate text-xs text-slate-500">{userLabel}</p>
                    </div>
                </div>

                <div className="space-y-3">
                    <div>
                        <label className="mb-2 block text-[10px] font-semibold uppercase tracking-[0.24em] text-slate-400">
                            当前知识库
                        </label>
                        <Select
                            value={currentKnowledgeBaseId || undefined}
                            onValueChange={onSwitchKnowledgeBase}
                            disabled={streaming}
                        >
                            <SelectTrigger className="h-11 rounded-2xl border-slate-200 bg-white/85 px-4 text-sm font-medium shadow-none">
                                <SelectValue placeholder="选择知识库" />
                            </SelectTrigger>
                            <SelectContent className="rounded-2xl border-slate-200 shadow-xl">
                                {knowledgeBases.map((kb) => (
                                    <SelectItem key={kb.kb_id} value={kb.kb_id} className="rounded-xl text-sm font-medium">
                                        {kb.name}
                                        {kb.visibility === 'system' ? '（系统）' : ''}
                                    </SelectItem>
                                ))}
                            </SelectContent>
                        </Select>
                    </div>

                    <Button
                        type="button"
                        onClick={handleNewChat}
                        disabled={streaming}
                        className="h-11 w-full justify-center rounded-2xl bg-[#0b62d6] text-sm font-semibold text-white shadow-[0_16px_36px_rgba(11,98,214,0.28)] transition hover:bg-[#0a58c3]"
                    >
                        <Plus className="mr-2 h-4 w-4" />
                        新建咨询
                    </Button>
                </div>
            </div>

            <ScrollArea className="flex-1 px-3 py-4">
                <div className="space-y-5 pb-4">
                    <div className="px-2">
                        <p className="text-[10px] font-semibold uppercase tracking-[0.24em] text-slate-400">最近会话</p>
                    </div>

                    {sessions.length ? (
                        sessions.map((item) => (
                            <div
                                key={item.session_id}
                                onClick={() => void handleSelectSession(item.session_id)}
                                onKeyDown={(event) => {
                                    if (event.key === 'Enter' || event.key === ' ') {
                                        event.preventDefault()
                                        void handleSelectSession(item.session_id)
                                    }
                                }}
                                role="button"
                                tabIndex={0}
                                className={cn(
                                    'group w-full rounded-[22px] border p-4 text-left transition-all',
                                    item.session_id === activeSessionId
                                        ? 'border-blue-100 bg-white shadow-[0_18px_44px_rgba(15,23,42,0.08)]'
                                        : 'border-transparent bg-transparent hover:border-white/90 hover:bg-white/60'
                                )}
                            >
                                <div className="flex items-start justify-between gap-3">
                                    <div className="min-w-0 flex-1">
                                        <p className="truncate text-sm font-semibold tracking-[-0.02em] text-slate-950">
                                            {item.title}
                                        </p>
                                        <p className="mt-1 line-clamp-2 text-xs leading-5 text-slate-500">
                                            {item.preview || '开始新的咨询后，这里会自动沉淀会话摘要。'}
                                        </p>
                                    </div>

                                    <button
                                        type="button"
                                        onClick={(event) => {
                                            event.stopPropagation()
                                            void onDeleteSession(item.session_id)
                                        }}
                                        className={cn(
                                            'flex h-8 w-8 shrink-0 items-center justify-center rounded-xl text-slate-400 transition-opacity',
                                            item.session_id === activeSessionId
                                                ? 'hover:bg-slate-100 hover:text-slate-700'
                                                : 'opacity-0 hover:bg-slate-100 hover:text-slate-700 group-hover:opacity-100'
                                        )}
                                        aria-label="删除会话"
                                    >
                                        <Trash2 className="h-3.5 w-3.5" />
                                    </button>
                                </div>

                                <div className="mt-4 flex items-center gap-3">
                                    <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-slate-100">
                                        <div
                                            className={cn(
                                                'h-full rounded-full transition-all',
                                                item.case_profile_completeness === 'ready'
                                                    ? 'bg-[#0b62d6]'
                                                    : item.case_profile_completeness === 'partial'
                                                      ? 'bg-[#6f86ad]'
                                                      : 'bg-slate-300'
                                            )}
                                            style={{ width: getCompletionWidth(item.case_profile_completeness) }}
                                        />
                                    </div>
                                    <span className="text-[10px] font-semibold text-slate-400">
                                        {item.case_profile_completeness === 'ready'
                                            ? '100%'
                                            : item.case_profile_completeness === 'partial'
                                              ? '68%'
                                              : '22%'}
                                    </span>
                                </div>

                                <div className="mt-3 flex items-center justify-between gap-2">
                                    <span className="text-[11px] text-slate-400">
                                        {new Date(item.updated_at).toLocaleDateString('zh-CN')}
                                    </span>
                                    {item.case_profile_completeness ? (
                                        <Badge
                                            variant="outline"
                                            className={cn(
                                                'rounded-full border-0 px-2.5 py-0.5 text-[10px] font-semibold',
                                                item.case_profile_completeness === 'ready'
                                                    ? 'bg-emerald-100 text-emerald-700'
                                                    : item.case_profile_completeness === 'partial'
                                                      ? 'bg-amber-100 text-amber-700'
                                                      : 'bg-slate-100 text-slate-600'
                                            )}
                                        >
                                            {getCaseProfileCompletenessText(item.case_profile_completeness)}
                                        </Badge>
                                    ) : null}
                                </div>
                            </div>
                        ))
                    ) : (
                        <div className="rounded-[24px] border border-dashed border-slate-200 bg-white/60 px-5 py-8 text-center">
                            <p className="text-sm font-semibold text-slate-900">还没有会话记录</p>
                            <p className="mt-2 text-xs leading-6 text-slate-500">
                                新建一次咨询后，系统会按知识库维度保存历史会话，并在这里继续恢复上下文。
                            </p>
                        </div>
                    )}
                </div>
            </ScrollArea>
        </div>
    )
}
