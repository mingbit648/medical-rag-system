'use client'

import React, { useEffect, useMemo, useState } from 'react'
import { useRouter } from 'next/navigation'
import { motion, AnimatePresence } from 'framer-motion'
import AuthGuard from '@/components/AuthGuard'
import {
    createKnowledgeBase,
    deleteDocument,
    deleteKnowledgeBase,
    getDocumentDetail,
    importDocuments,
    indexDocument,
    listDocuments,
    updateDocumentCategory,
    updateKnowledgeBase,
    type DocStatusResult,
    type DocumentDetail,
} from '@/lib/api/legalRag'
import { useAppSession } from '@/lib/session/AppSessionProvider'
import { 
    ALL_DOCUMENT_CATEGORY, 
    normalizeDocumentCategory,
    buildDocumentCategoryOptions 
} from '@/lib/knowledge/categories'
import { useToast } from '@/hooks/use-toast'

// Components
import { KBHeader } from '@/components/knowledge/kb-header'
import { KBStats } from '@/components/knowledge/kb-stats'
import { DocumentTable } from '@/components/knowledge/document-table'
import { UploadZone } from '@/components/knowledge/upload-zone'
import { DocumentDetailSheet } from '@/components/knowledge/document-detail'
import { KBFormDialog, CategoryDialog } from '@/components/knowledge/kb-actions'
import { Skeleton } from '@/components/ui/skeleton'

export default function KnowledgeManagementPage() {
    const router = useRouter()
    const { toast } = useToast()
    const {
        loading: sessionLoading,
        knowledgeBases,
        currentKnowledgeBase,
        currentKnowledgeBaseId,
        refreshKnowledgeBases,
        selectKnowledgeBase,
    } = useAppSession()

    // Documents State
    const [docs, setDocs] = useState<DocStatusResult[]>([])
    const [docsLoading, setDocsLoading] = useState(false)
    const [categoryFilter, setCategoryFilter] = useState<string>(ALL_DOCUMENT_CATEGORY)

    // UI States
    const [uploading, setUploading] = useState(false)
    const [kbModalOpen, setKbModalOpen] = useState(false)
    const [kbModalMode, setKbModalMode] = useState<'create' | 'edit'>('create')
    const [kbFormValues, setKbFormValues] = useState({ name: '', description: '' })
    const [kbSubmitting, setKbSubmitting] = useState(false)

    const [detailOpen, setDetailOpen] = useState(false)
    const [detailLoading, setDetailLoading] = useState(false)
    const [detailData, setDetailData] = useState<DocumentDetail | null>(null)

    const [categoryModalOpen, setCategoryModalOpen] = useState(false)
    const [editingDoc, setEditingDoc] = useState<DocStatusResult | null>(null)
    const [selectedCategory, setSelectedCategory] = useState<string | undefined>(undefined)
    const [categorySubmitting, setCategorySubmitting] = useState(false)

    const canWrite = currentKnowledgeBase?.access_level === 'write'

    // Load Documents
    const loadDocuments = async (kbId: string) => {
        setDocsLoading(true)
        try {
            const result = await listDocuments(kbId)
            setDocs(result.items || [])
        } catch (error: any) {
            setDocs([])
            toast({
                variant: "destructive",
                title: "加载失败",
                description: error?.message || '加载文档列表失败'
            })
        } finally {
            setDocsLoading(false)
        }
    }

    useEffect(() => {
        if (!currentKnowledgeBaseId) {
            setDocs([])
            return
        }
        void loadDocuments(currentKnowledgeBaseId)
    }, [currentKnowledgeBaseId])

    // Memoized Stats
    const stats = useMemo(() => {
        const indexedCount = docs.filter((item) => item.parse_status === 'indexed').length
        const uncategorizedCount = docs.filter((item) => !normalizeDocumentCategory(item.category)).length
        const categoryOptions = buildDocumentCategoryOptions(docs)
        const customCategoryCount = Math.max(0, categoryOptions.length - 2)
        return {
            docCount: docs.length,
            indexedCount,
            uncategorizedCount,
            customCategoryCount
        }
    }, [docs])

    // Handlers: KB Management
    const handleOpenKBModal = (mode: 'create' | 'edit') => {
        setKbModalMode(mode)
        if (mode === 'edit' && currentKnowledgeBase) {
            setKbFormValues({
                name: currentKnowledgeBase.name,
                description: currentKnowledgeBase.description || '',
            })
        } else {
            setKbFormValues({ name: '', description: '' })
        }
        setKbModalOpen(true)
    }

    const handleSubmitKB = async () => {
        setKbSubmitting(true)
        try {
            if (kbModalMode === 'create') {
                const created = await createKnowledgeBase(kbFormValues)
                await refreshKnowledgeBases(created.kb_id)
                toast({ title: "成功", description: "知识库已成功创建" })
            } else if (currentKnowledgeBaseId) {
                await updateKnowledgeBase(currentKnowledgeBaseId, kbFormValues)
                await refreshKnowledgeBases(currentKnowledgeBaseId)
                toast({ title: "成功", description: "知识库信息已更新" })
            }
            setKbModalOpen(false)
        } catch (error: any) {
            toast({
                variant: "destructive",
                title: "操作失败",
                description: error?.message || '保存知识库失败'
            })
        } finally {
            setKbSubmitting(false)
        }
    }

    const handleDeleteKB = async () => {
        if (!currentKnowledgeBaseId || !currentKnowledgeBase) return
        if (!confirm(`确定要删除知识库“${currentKnowledgeBase.name}”吗？这将无法撤销。`)) return
        
        try {
            await deleteKnowledgeBase(currentKnowledgeBaseId)
            await refreshKnowledgeBases()
            toast({ title: "已删除", description: "知识库已从系统中移除" })
        } catch (error: any) {
            toast({
                variant: "destructive",
                title: "删除失败",
                description: error?.message || '删除知识库失败'
            })
        }
    }

    // Handlers: Document Management
    const handleImportDocs = async (files: File[]) => {
        if (!currentKnowledgeBaseId) return
        setUploading(true)
        try {
            await importDocuments(files, {
                kbId: currentKnowledgeBaseId,
                onDuplicate: async ({ file }) => {
                    return confirm(`文档“${file.name}”已存在，是否覆盖？`) ? 'overwrite' : 'skip'
                },
            })
            await loadDocuments(currentKnowledgeBaseId)
            toast({ title: "导入完成", description: `成功导入 ${files.length} 个文档` })
        } catch (error: any) {
            toast({
                variant: "destructive",
                title: "导入失败",
                description: error?.message || '文件导入过程中发生错误'
            })
        } finally {
            setUploading(false)
        }
    }

    const handleViewDetail = async (record: DocStatusResult) => {
        setDetailOpen(true)
        setDetailLoading(true)
        try {
            const detail = await getDocumentDetail(record.doc_id)
            setDetailData(detail)
        } catch (error: any) {
            toast({
                variant: "destructive",
                title: "加载详情失败",
                description: error?.message || '无法获取该文档的详细信息'
            })
        } finally {
            setDetailLoading(false)
        }
    }

    const handleReindex = async (record: DocStatusResult) => {
        try {
            await indexDocument(record.doc_id)
            toast({ title: "已提交", description: `已开始对“${record.title}”进行重新索引` })
            if (currentKnowledgeBaseId) await loadDocuments(currentKnowledgeBaseId)
        } catch (error: any) {
            toast({
                variant: "destructive",
                title: "操作失败",
                description: error?.message || '重建索引任务提交失败'
            })
        }
    }

    const handleDeleteDoc = async (record: DocStatusResult) => {
        if (!confirm(`确定要删除文档“${record.title}”吗？`)) return
        try {
            await deleteDocument(record.doc_id)
            if (currentKnowledgeBaseId) await loadDocuments(currentKnowledgeBaseId)
            toast({ title: "已删除", description: "文档及其索引已移除" })
        } catch (error: any) {
            toast({
                variant: "destructive",
                title: "删除失败",
                description: error?.message || '删除文档失败'
            })
        }
    }

    const handleEditCategory = (record: DocStatusResult) => {
        setEditingDoc(record)
        setSelectedCategory(normalizeDocumentCategory(record.category) || undefined)
        setCategoryModalOpen(true)
    }

    const handleSubmitCategory = async () => {
        if (!editingDoc) return
        setCategorySubmitting(true)
        try {
            await updateDocumentCategory(editingDoc.doc_id, {
                category: selectedCategory || null,
            })
            if (currentKnowledgeBaseId) await loadDocuments(currentKnowledgeBaseId)
            setCategoryModalOpen(false)
            toast({ title: "成功", description: "文档类别已更新" })
        } catch (error: any) {
            toast({
                variant: "destructive",
                title: "更新失败",
                description: error?.message || '无法保存分类设置'
            })
        } finally {
            setCategorySubmitting(false)
        }
    }

    return (
        <AuthGuard>
            <div className="flex-1 w-full min-h-screen bg-[#f5f5f7] px-4 py-4 md:px-6 md:py-6">
                <main className="mx-auto max-w-[1540px] rounded-[36px] border border-white/80 bg-[linear-gradient(180deg,rgba(255,255,255,0.9),rgba(248,250,252,0.84))] px-6 py-8 shadow-[0_32px_90px_rgba(15,23,42,0.08)] backdrop-blur-2xl md:px-8 md:py-8 space-y-10">
                    {/* Header Section */}
                    {sessionLoading ? (
                        <div className="space-y-4">
                            <Skeleton className="h-12 w-1/3 rounded-xl" />
                            <Skeleton className="h-12 w-full rounded-2xl" />
                        </div>
                    ) : (
                        <KBHeader 
                            knowledgeBases={knowledgeBases}
                            currentId={currentKnowledgeBaseId}
                            onSelect={selectKnowledgeBase}
                            onCreate={() => handleOpenKBModal('create')}
                            onEdit={() => handleOpenKBModal('edit')}
                            onDelete={handleDeleteKB}
                            currentKB={currentKnowledgeBase}
                            canWrite={canWrite}
                        />
                    )}

                    {/* Stats Grid */}
                    <KBStats {...stats} />

                    {/* Upload and Table Section */}
                    <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                        {/* Right / Bottom: Document List */}
                        <div className="lg:col-span-2 space-y-4">
                            <div className="flex items-center justify-between px-1">
                                <h3 className="text-sm font-black text-slate-400 uppercase tracking-widest">
                                    文档列表清单
                                </h3>
                            </div>
                            <DocumentTable 
                                documents={docs}
                                loading={docsLoading}
                                onViewDetail={handleViewDetail}
                                onEditCategory={handleEditCategory}
                                onReindex={handleReindex}
                                onDelete={handleDeleteDoc}
                                canWrite={canWrite}
                            />
                        </div>

                        {/* Left / Top: Import Zone */}
                        <div className="space-y-4 order-first lg:order-last">
                            <h3 className="text-sm font-black text-slate-400 uppercase tracking-widest px-1">
                                导入新资料
                            </h3>
                            <UploadZone 
                                onUpload={handleImportDocs}
                                disabled={!canWrite || !currentKnowledgeBaseId}
                                uploading={uploading}
                            />
                        </div>
                    </div>
                </main>

                {/* Modals & Sheets */}
                <DocumentDetailSheet 
                    open={detailOpen}
                    onOpenChange={setDetailOpen}
                    detail={detailData}
                    loading={detailLoading}
                />

                <KBFormDialog 
                    open={kbModalOpen}
                    onOpenChange={setKbModalOpen}
                    mode={kbModalMode}
                    values={kbFormValues}
                    onValuesChange={setKbFormValues}
                    onSubmit={handleSubmitKB}
                    loading={kbSubmitting}
                />

                <CategoryDialog 
                    open={categoryModalOpen}
                    onOpenChange={setCategoryModalOpen}
                    docTitle={editingDoc?.title || ''}
                    currentCategory={selectedCategory}
                    onSelect={setSelectedCategory}
                    onSubmit={handleSubmitCategory}
                    loading={categorySubmitting}
                />
            </div>
        </AuthGuard>
    )
}
