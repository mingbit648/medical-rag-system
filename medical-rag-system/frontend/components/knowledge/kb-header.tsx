'use client'

import React from 'react'
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from '@/components/ui/select'
import { Button } from '@/components/ui/button'
import { SidebarMobileTrigger } from '@/components/SidebarMobileTrigger'
import { 
    Plus, 
    Settings2, 
    Trash2, 
    ChevronRight,
    Search,
    BookOpen,
    ShieldCheck,
    Globe
} from 'lucide-react'
import { KnowledgeBaseSummary } from '@/lib/api/legalRag'
import { motion } from 'framer-motion'
import { Badge } from '@/components/ui/badge'

interface KBHeaderProps {
    knowledgeBases: KnowledgeBaseSummary[]
    currentId: string | null
    onSelect: (id: string) => void
    onCreate: () => void
    onEdit: () => void
    onDelete: () => void
    currentKB: KnowledgeBaseSummary | null
    canWrite: boolean
}

export function KBHeader({
    knowledgeBases,
    currentId,
    onSelect,
    onCreate,
    onEdit,
    onDelete,
    currentKB,
    canWrite
}: KBHeaderProps) {
    return (
        <div className="flex flex-col space-y-6 pb-6 border-b border-slate-100">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-6">
                <div className="space-y-3">
                    <div className="flex items-center gap-3">
                        <SidebarMobileTrigger />
                        <div className="flex items-center gap-2 text-xs font-black text-slate-400 uppercase tracking-widest">
                            <BookOpen size={14} className="text-slate-300" /> 知识库管理
                        </div>
                    </div>
                    <h2 className="text-3xl font-bold tracking-tight text-slate-900">
                        {currentKB?.name || '选择知识库'}
                    </h2>
                </div>

                <div className="flex flex-wrap items-center gap-3">
                    <Select value={currentId || ''} onValueChange={onSelect}>
                        <SelectTrigger className="w-full sm:w-[240px] h-12 rounded-xl bg-white/50 border-slate-100 shadow-sm focus:ring-primary/20 backdrop-blur-sm font-semibold transition-all">
                            <SelectValue placeholder="切换知识库..." />
                        </SelectTrigger>
                        <SelectContent className="rounded-xl border-slate-100 shadow-xl overflow-hidden">
                            {knowledgeBases.map((kb) => (
                                <SelectItem key={kb.kb_id} value={kb.kb_id} className="h-10 px-3 font-medium focus:bg-primary/5 focus:text-primary">
                                    {kb.name}
                                </SelectItem>
                            ))}
                        </SelectContent>
                    </Select>

                    <Button 
                        onClick={onCreate} 
                        className="h-12 px-6 rounded-xl bg-primary text-white font-bold shadow-lg shadow-primary/20 hover:shadow-primary/30 active:scale-[0.98] transition-all"
                    >
                        <Plus size={18} className="mr-2" /> 新建
                    </Button>
                </div>
            </div>

            {currentKB && (
                <motion.div 
                    initial={{ opacity: 0, y: 5 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="flex flex-col sm:flex-row sm:items-center justify-between p-4 px-5 bg-white/40 border border-white/60 rounded-2xl shadow-sm gap-4"
                >
                    <div className="space-y-1">
                        <div className="flex items-center gap-2">
                             <Badge variant="outline" className="bg-emerald-50 text-emerald-600 border-none font-bold text-[10px] uppercase tracking-widest px-2 py-0.5">
                                {currentKB.visibility === 'system' ? <ShieldCheck size={12} className="inline mr-1" /> : <Globe size={12} className="inline mr-1" />}
                                {currentKB.visibility === 'system' ? '系统预置' : '私人收藏'}
                            </Badge>
                            <Badge variant="outline" className="bg-slate-50 text-slate-500 border-none font-bold text-[10px] uppercase tracking-widest px-2 py-0.5">
                                {currentKB.access_level === 'write' ? '可读写' : '只读'}
                            </Badge>
                        </div>
                        <p className="text-sm font-medium text-slate-500 line-clamp-1">
                            {currentKB.description || '这个知识库暂时还没有描述信息。'}
                        </p>
                    </div>

                    {canWrite && (
                        <div className="flex items-center gap-2">
                            <Button 
                                variant="ghost" 
                                size="sm" 
                                onClick={onEdit}
                                className="h-9 px-4 rounded-lg bg-slate-50 hover:bg-slate-100 text-slate-600 font-bold text-xs"
                            >
                                <Settings2 size={14} className="mr-2" /> 配置信息
                            </Button>
                            <Button 
                                variant="ghost" 
                                size="sm" 
                                onClick={onDelete}
                                className="h-9 px-4 rounded-lg bg-red-50 hover:bg-red-100 text-red-500 font-bold text-xs"
                            >
                                <Trash2 size={14} className="mr-2" /> 移除仓库
                            </Button>
                        </div>
                    )}
                </motion.div>
            )}
        </div>
    )
}
