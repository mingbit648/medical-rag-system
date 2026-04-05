'use client'

import React, { useState, useMemo } from 'react'
import {
    Table,
    TableBody,
    TableCell,
    TableHead,
    TableHeader,
    TableRow,
} from '@/components/ui/table'
import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuItem,
    DropdownMenuLabel,
    DropdownMenuSeparator,
    DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { 
    MoreHorizontal, 
    Eye, 
    Tag, 
    RefreshCcw, 
    Trash2, 
    ChevronLeft, 
    ChevronRight,
    Search,
    FileText
} from 'lucide-react'
import { DocStatusResult } from '@/lib/api/legalRag'
import { getDocumentCategoryLabel } from '@/lib/knowledge/categories'
import dayjs from 'dayjs'
import { motion, AnimatePresence } from 'framer-motion'
import { Input } from '@/components/ui/input'
import { cn } from '@/lib/utils'

interface DocumentTableProps {
    documents: DocStatusResult[]
    loading?: boolean
    onViewDetail: (doc: DocStatusResult) => void
    onEditCategory: (doc: DocStatusResult) => void
    onReindex: (doc: DocStatusResult) => void
    onDelete: (doc: DocStatusResult) => void
    canWrite: boolean
}

export function DocumentTable({
    documents,
    loading,
    onViewDetail,
    onEditCategory,
    onReindex,
    onDelete,
    canWrite
}: DocumentTableProps) {
    const [currentPage, setCurrentPage] = useState(1)
    const [searchQuery, setSearchQuery] = useState('')
    const pageSize = 8

    const filteredDocs = useMemo(() => {
        if (!searchQuery) return documents
        const q = searchQuery.toLowerCase()
        return documents.filter(doc => 
            doc.title.toLowerCase().includes(q) || 
            doc.doc_type.toLowerCase().includes(q)
        )
    }, [documents, searchQuery])

    const totalPages = Math.ceil(filteredDocs.length / pageSize)
    const currentDocs = useMemo(() => {
        const start = (currentPage - 1) * pageSize
        return filteredDocs.slice(start, start + pageSize)
    }, [filteredDocs, currentPage])

    const getStatusBadge = (status: string) => {
        switch (status) {
            case 'indexed':
                return <Badge className="bg-emerald-100 text-emerald-700 hover:bg-emerald-100 border-none shadow-none font-bold">已索引</Badge>
            case 'indexing':
                return <Badge className="bg-blue-100 text-blue-700 hover:bg-blue-100 border-none shadow-none font-bold animate-pulse">索引中</Badge>
            case 'failed':
                return <Badge variant="destructive" className="font-bold">失败</Badge>
            default:
                return <Badge variant="secondary" className="font-bold text-slate-500">{status}</Badge>
        }
    }

    return (
        <div className="space-y-4">
            <div className="flex flex-col sm:flex-row items-center justify-between gap-4">
                <div className="relative w-full max-w-xs">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
                    <Input 
                        placeholder="搜索文档名称..." 
                        value={searchQuery}
                        onChange={(e) => {
                            setSearchQuery(e.target.value)
                            setCurrentPage(1)
                        }}
                        className="pl-9 h-10 rounded-xl bg-slate-50 border-none focus-visible:ring-offset-0 focus-visible:ring-primary/20 transition-all font-medium"
                    />
                </div>
                <div className="flex items-center gap-2 text-sm font-medium text-slate-500">
                    共 {filteredDocs.length} 个文档
                </div>
            </div>

            <div className="rounded-2xl border border-slate-100 bg-white/50 backdrop-blur-md overflow-hidden shadow-[0_8px_30px_rgb(0,0,0,0.02)]">
                <Table>
                    <TableHeader className="bg-slate-50/50">
                        <TableRow className="hover:bg-transparent border-slate-100">
                            <TableHead className="font-bold text-slate-900 h-12">文档信息</TableHead>
                            <TableHead className="font-bold text-slate-900 h-12">所属类别</TableHead>
                            <TableHead className="font-bold text-slate-900 h-12">基础状态</TableHead>
                            <TableHead className="font-bold text-slate-900 h-12">块数</TableHead>
                            <TableHead className="font-bold text-slate-900 h-12">导入日期</TableHead>
                            <TableHead className="w-20 text-right h-12"></TableHead>
                        </TableRow>
                    </TableHeader>
                    <TableBody>
                        <AnimatePresence mode="popLayout">
                            {loading ? (
                                <TableRow>
                                    <TableCell colSpan={6} className="h-64 text-center">
                                        <div className="flex flex-col items-center justify-center space-y-3">
                                            <div className="w-8 h-8 border-4 border-primary border-t-transparent rounded-full animate-spin" />
                                            <p className="text-sm font-bold text-slate-400">加载文档列表中...</p>
                                        </div>
                                    </TableCell>
                                </TableRow>
                            ) : currentDocs.length === 0 ? (
                                <TableRow>
                                    <TableCell colSpan={6} className="h-64 text-center">
                                        <div className="flex flex-col items-center justify-center space-y-3">
                                            <div className="w-12 h-12 bg-slate-50 rounded-full flex items-center justify-center text-slate-300">
                                                <FileText size={24} />
                                            </div>
                                            <p className="text-sm font-bold text-slate-400">暂无文档记录</p>
                                        </div>
                                    </TableCell>
                                </TableRow>
                            ) : (
                                currentDocs.map((doc, idx) => (
                                    <motion.tr 
                                        key={doc.doc_id}
                                        layout
                                        initial={{ opacity: 0 }}
                                        animate={{ opacity: 1 }}
                                        exit={{ opacity: 0 }}
                                        transition={{ duration: 0.2 }}
                                        className="hover:bg-slate-50/50 transition-colors border-slate-100 group"
                                    >
                                        <TableCell className="py-4">
                                            <div className="flex flex-col">
                                                <span className="font-bold text-slate-900 text-sm tracking-tight line-clamp-1 group-hover:text-primary transition-colors">
                                                    {doc.title}
                                                </span>
                                                <span className="text-[10px] uppercase font-black text-slate-400 mt-0.5 tracking-widest">
                                                    {doc.doc_type}
                                                </span>
                                            </div>
                                        </TableCell>
                                        <TableCell className="py-4">
                                            {doc.category ? (
                                                <Badge variant="outline" className="bg-indigo-50/30 text-indigo-600 border-indigo-100/50 font-bold px-2 py-0.5 whitespace-nowrap">
                                                    {getDocumentCategoryLabel(doc.category)}
                                                </Badge>
                                            ) : (
                                                <span className="text-slate-400 font-medium text-xs">未分类</span>
                                            )}
                                        </TableCell>
                                        <TableCell className="py-4">
                                            {getStatusBadge(doc.parse_status)}
                                        </TableCell>
                                        <TableCell className="py-4 font-bold text-slate-600 text-sm">
                                            {doc.chunks}
                                        </TableCell>
                                        <TableCell className="py-4 text-slate-500 font-medium text-xs">
                                            {dayjs(doc.created_at).format('YYYY-MM-DD')}
                                        </TableCell>
                                        <TableCell className="py-4 text-right">
                                            <DropdownMenu>
                                                <DropdownMenuTrigger asChild>
                                                    <Button variant="ghost" className="h-8 w-8 p-0 rounded-lg hover:bg-slate-100">
                                                        <MoreHorizontal className="h-4 w-4" />
                                                    </Button>
                                                </DropdownMenuTrigger>
                                                <DropdownMenuContent align="end" className="w-[160px] rounded-xl border-slate-100 shadow-xl overflow-hidden">
                                                    <DropdownMenuLabel className="text-xs font-bold text-slate-400 px-3 py-2">文档操作</DropdownMenuLabel>
                                                    <DropdownMenuItem onClick={() => onViewDetail(doc)} className="h-10 px-3 font-medium cursor-pointer focus:bg-primary/5 focus:text-primary">
                                                        <Eye size={14} className="mr-2" /> 查看详情
                                                    </DropdownMenuItem>
                                                    {canWrite && (
                                                        <>
                                                            <DropdownMenuItem onClick={() => onEditCategory(doc)} className="h-10 px-3 font-medium cursor-pointer focus:bg-primary/5 focus:text-primary">
                                                                <Tag size={14} className="mr-2" /> 分配类别
                                                            </DropdownMenuItem>
                                                            <DropdownMenuSeparator className="bg-slate-100" />
                                                            <DropdownMenuItem onClick={() => onReindex(doc)} className="h-10 px-3 font-medium cursor-pointer focus:bg-primary/5 focus:text-primary">
                                                                <RefreshCcw size={14} className="mr-2" /> 重建索引
                                                            </DropdownMenuItem>
                                                            <DropdownMenuItem onClick={() => onDelete(doc)} className="h-10 px-3 font-medium cursor-pointer focus:bg-red-50 focus:text-red-600 text-red-500">
                                                                <Trash2 size={14} className="mr-2" /> 彻底删除
                                                            </DropdownMenuItem>
                                                        </>
                                                    )}
                                                </DropdownMenuContent>
                                            </DropdownMenu>
                                        </TableCell>
                                    </motion.tr>
                                ))
                            )}
                        </AnimatePresence>
                    </TableBody>
                </Table>
            </div>

            {/* Pagination */}
            {totalPages > 1 && (
                <div className="flex items-center justify-between py-2 px-1">
                    <p className="text-xs font-bold text-slate-400 bg-slate-100 px-3 py-1.5 rounded-full">
                        第 {currentPage} 页，共 {totalPages} 页
                    </p>
                    <div className="flex items-center gap-2">
                        <Button
                            variant="ghost"
                            size="icon"
                            disabled={currentPage === 1}
                            onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                            className="h-9 w-9 rounded-xl border border-slate-100 disabled:opacity-30 hover:bg-white transition-all shadow-sm"
                        >
                            <ChevronLeft size={16} />
                        </Button>
                        <Button
                            variant="ghost"
                            size="icon"
                            disabled={currentPage === totalPages}
                            onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
                            className="h-9 w-9 rounded-xl border border-slate-100 disabled:opacity-30 hover:bg-white transition-all shadow-sm"
                        >
                            <ChevronRight size={16} />
                        </Button>
                    </div>
                </div>
            )}
        </div>
    )
}
