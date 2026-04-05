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
            <div className="space-y-4 border-b border-slate-200 px-3 py-3">
                <div className="flex items-start gap-3 px-1">
                    <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-slate-900 text-white">
                        <MessageSquarePlus className="h-4 w-4" />
                    </div>
                    <div className="min-w-0 space-y-1">
                        <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-slate-400">Chat history</p>
                        <h2 className="truncate text-[15px] font-semibold tracking-tight text-slate-900">聊天工作台</h2>
                        <p className="truncate text-xs text-slate-500">{userLabel}</p>
                    </div>
                </div>

                <div className="space-y-3">
                    <Select value={currentKnowledgeBaseId || undefined} onValueChange={onSwitchKnowledgeBase} disabled={streaming}>
                        <SelectTrigger className="h-10 rounded-xl border-slate-200 bg-white text-sm font-medium shadow-none transition-colors hover:border-slate-300 focus:ring-primary/20">
                            <SelectValue placeholder="选择知识库" />
                        </SelectTrigger>
                        <SelectContent className="rounded-xl border-slate-200 shadow-lg">
                            {knowledgeBases.map((kb) => (
                                <SelectItem key={kb.kb_id} value={kb.kb_id} className="rounded-lg text-sm font-medium">
                                    {kb.name}
                                    {kb.visibility === 'system' ? '（系统）' : ''}
                                </SelectItem>
                            ))}
                        </SelectContent>
                    </Select>

                    <Button
                        type="button"
                        onClick={handleNewChat}
                        disabled={streaming}
                        className="h-10 w-full justify-start rounded-xl border border-slate-200 bg-white px-4 text-sm font-medium text-slate-900 shadow-none transition-colors hover:bg-slate-50"
                    >
                        <Plus className="mr-2 h-4 w-4" />
                        新建对话
                    </Button>
                </div>
            </div>

            <ScrollArea className="flex-1 px-2 py-2">
                <div className="space-y-1 pb-3">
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
                                    'group w-full rounded-xl px-3 py-2.5 text-left transition-colors',
                                    item.session_id === activeSessionId
                                        ? 'bg-white text-slate-900 ring-1 ring-slate-200'
                                        : 'bg-transparent text-slate-700 hover:bg-slate-200/70'
                                )}
                            >
                                <div className="flex items-start justify-between gap-3">
                                    <div className="min-w-0 flex-1">
                                        <p className="truncate text-sm font-medium text-slate-900">
                                            {item.title}
                                        </p>
                                        <p
                                            className={cn(
                                                'mt-1 line-clamp-1 text-xs leading-5 text-slate-500',
                                                item.session_id === activeSessionId ? 'text-slate-500' : ''
                                            )}
                                        >
                                            {item.preview || '开始新的咨询...'}
                                        </p>
                                    </div>

                                    <button
                                        type="button"
                                        onClick={(event) => {
                                            event.stopPropagation()
                                            void onDeleteSession(item.session_id)
                                        }}
                                        className={cn(
                                            'flex h-7 w-7 shrink-0 items-center justify-center rounded-lg transition-opacity',
                                            item.session_id === activeSessionId
                                                ? 'text-slate-400 hover:bg-slate-100 hover:text-slate-700'
                                                : 'text-slate-400 opacity-0 hover:bg-slate-100 hover:text-slate-700 group-hover:opacity-100'
                                        )}
                                        aria-label="删除会话"
                                    >
                                        <Trash2 className="h-3.5 w-3.5" />
                                    </button>
                                </div>

                                <div className="mt-3 flex items-center justify-between gap-2">
                                    <span
                                        className={cn(
                                            'text-[11px] text-slate-400',
                                            item.session_id === activeSessionId ? 'text-slate-400' : ''
                                        )}
                                    >
                                        {new Date(item.updated_at).toLocaleDateString('zh-CN')}
                                    </span>
                                    {item.case_profile_completeness && (
                                        <Badge
                                            variant="outline"
                                            className={cn(
                                                'rounded-full border-0 px-2 py-0.5 text-[10px] font-medium',
                                                item.case_profile_completeness === 'ready'
                                                    ? 'bg-emerald-100/80 text-emerald-700'
                                                    : 'bg-amber-100/80 text-amber-700'
                                            )}
                                        >
                                            {getCaseProfileCompletenessText(item.case_profile_completeness)}
                                        </Badge>
                                    )}
                                </div>
                            </div>
                        ))
                    ) : (
                        <div className="px-4 py-8 text-center">
                            <p className="text-sm font-medium text-slate-900">还没有会话记录</p>
                            <p className="mt-2 text-xs leading-5 text-slate-500">新建一次对话后，这里会按最近活跃时间展示聊天记录。</p>
                        </div>
                    )}
                </div>
            </ScrollArea>
        </div>
    )
}
