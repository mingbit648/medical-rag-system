'use client'

import React from 'react'
import {
    Sheet,
    SheetContent,
    SheetDescription,
    SheetHeader,
    SheetTitle,
} from '@/components/ui/sheet'
import { Badge } from '@/components/ui/badge'
import { ScrollArea } from '@/components/ui/scroll-area'
import { 
    Calendar, 
    FileText, 
    Layers, 
    Database, 
    ExternalLink, 
    Clock,
    Hash
} from 'lucide-react'
import { DocumentDetail, DocumentDetailChunk } from '@/lib/api/legalRag'
import { getDocumentCategoryLabel } from '@/lib/knowledge/categories'
import { resolveApiUrl } from '@/lib/api/client'
import dayjs from 'dayjs'
import { Separator } from '@/components/ui/separator'
import { Button } from '@/components/ui/button'

interface DocumentDetailSheetProps {
    open: boolean
    onOpenChange: (open: boolean) => void
    detail: DocumentDetail | null
    loading?: boolean
}

export function DocumentDetailSheet({
    open,
    onOpenChange,
    detail,
    loading
}: DocumentDetailSheetProps) {
    if (!detail && !loading) return null

    return (
        <Sheet open={open} onOpenChange={onOpenChange}>
            <SheetContent className="w-full sm:max-w-2xl p-0 border-l border-slate-100 flex flex-col gap-0 overflow-hidden">
                <SheetHeader className="p-6 pb-4 space-y-4 bg-slate-50/50 backdrop-blur-sm border-b border-slate-100">
                    <div className="flex items-center justify-between">
                        <Badge className="bg-primary/10 text-primary border-none shadow-none uppercase font-bold tracking-widest text-[10px]">
                            {detail?.doc_type || 'DOCUMENT'}
                        </Badge>
                        {detail?.download_url && (
                             <Button 
                                variant="ghost" 
                                size="sm" 
                                className="h-8 rounded-lg text-slate-500 font-bold hover:text-primary transition-colors"
                                onClick={() => window.open(resolveApiUrl(detail.download_url!), '_blank')}
                             >
                                <ExternalLink size={14} className="mr-2" /> 原始文件
                             </Button>
                        )}
                    </div>
                    <SheetTitle className="text-2xl font-bold tracking-tight line-clamp-2">
                        {loading ? '正在加载详情...' : detail?.title}
                    </SheetTitle>
                </SheetHeader>

                <ScrollArea className="flex-1">
                    <div className="p-6 space-y-8">
                        {/* Meta Grid */}
                        <div className="grid grid-cols-2 gap-6">
                            <MetaItem 
                                icon={Database} 
                                label="文档类别" 
                                value={detail?.category ? getDocumentCategoryLabel(detail.category) : '未分类'} 
                            />
                            <MetaItem 
                                icon={Layers} 
                                label="知识分块" 
                                value={`${detail?.chunks || 0} 个切片`} 
                            />
                            <MetaItem 
                                icon={Calendar} 
                                label="导入日期" 
                                value={detail ? dayjs(detail.created_at).format('YYYY-MM-DD') : '-'} 
                            />
                            <MetaItem 
                                icon={Clock} 
                                label="详细时间" 
                                value={detail ? dayjs(detail.created_at).format('HH:mm:ss') : '-'} 
                            />
                        </div>

                        <Separator className="bg-slate-100" />

                        {/* Text Preview */}
                        <section className="space-y-3">
                            <h4 className="text-xs font-black text-slate-400 uppercase tracking-widest flex items-center gap-2">
                                <FileText size={14} className="text-slate-300" /> 文本内容提取 (预览)
                            </h4>
                            <div className="bg-slate-50/50 rounded-2xl p-4 border border-slate-100">
                                <p className="text-sm leading-relaxed text-slate-600 whitespace-pre-wrap max-h-48 overflow-y-auto pr-2 scrollbar-thin">
                                    {detail?.text || '暂无内容提取'}
                                </p>
                            </div>
                        </section>

                        <Separator className="bg-slate-100" />

                        {/* Chunks List */}
                        <section className="space-y-4">
                            <h4 className="text-xs font-black text-slate-400 uppercase tracking-widest flex items-center gap-2">
                                <Hash size={14} className="text-slate-300" /> 分块明细 ({detail?.chunk_items.length || 0})
                            </h4>
                            <div className="space-y-3 pb-8">
                                {detail?.chunk_items.map((chunk, idx) => (
                                    <div key={chunk.chunk_id || idx} className="group p-4 bg-white border border-slate-100 rounded-2xl shadow-[0_4px_20px_rgb(0,0,0,0.02)] hover:border-primary/20 transition-all">
                                        <div className="flex items-center gap-2 mb-2">
                                            <Badge variant="secondary" className="bg-slate-100 text-slate-500 border-none font-bold text-[10px] px-2 py-0">
                                                #{chunk.chunk_index}
                                            </Badge>
                                            {chunk.section && (
                                                <Badge variant="outline" className="border-blue-100 text-blue-500 font-bold text-[10px] px-2 py-0">
                                                    章节: {chunk.section}
                                                </Badge>
                                            )}
                                        </div>
                                        <p className="text-sm text-slate-600 leading-relaxed group-hover:text-slate-900 transition-colors">
                                            {chunk.chunk_text}
                                        </p>
                                    </div>
                                ))}
                                {detail?.chunk_items.length === 0 && (
                                    <div className="py-12 flex flex-col items-center justify-center text-slate-300 space-y-2">
                                        <Hash size={40} strokeWidth={1} />
                                        <p className="text-xs font-bold text-slate-400 tracking-wider">暂无切片数据</p>
                                    </div>
                                )}
                            </div>
                        </section>
                    </div>
                </ScrollArea>
            </SheetContent>
        </Sheet>
    )
}

function MetaItem({ icon: Icon, label, value }: { icon: any, label: string, value: string }) {
    return (
        <div className="space-y-1.5 px-1">
            <div className="flex items-center gap-2 text-slate-400">
                <Icon size={14} className="stroke-[2.5]" />
                <span className="text-[10px] font-black uppercase tracking-widest leading-none">{label}</span>
            </div>
            <p className="text-sm font-bold text-slate-900 truncate tracking-tight">{value}</p>
        </div>
    )
}
