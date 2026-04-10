'use client'

import { useEffect, useRef, useState, type MutableRefObject } from 'react'
import Link from 'next/link'
import { ArrowLeft, Download, FileQuestion, FileText, Loader2 } from 'lucide-react'
import { useToast } from '@/hooks/use-toast'
import { resolveApiUrl } from '@/lib/api/client'
import { getDocumentViewerContent, type DocumentViewerContent } from '@/lib/api/legalRag'
import { Button } from '@/components/ui/button'

interface ViewerParams {
    docId: string
    citationId: string
}

function readViewerParams(): ViewerParams | null {
    if (typeof window === 'undefined') return null
    const searchParams = new URLSearchParams(window.location.search)
    const docId = searchParams.get('doc_id') || ''
    const citationId = searchParams.get('citation_id') || ''
    if (!docId || !citationId) return null
    return { docId, citationId }
}

function renderViewerText(
    content: DocumentViewerContent,
    highlightRef: MutableRefObject<HTMLElement | null>
) {
    const text = content.text || ''
    const start = Math.max(0, Math.min(content.highlight.start, text.length))
    const end = Math.max(start, Math.min(content.highlight.end, text.length))

    if (start >= end) {
        return <div className="whitespace-pre-wrap text-[15px] leading-8 text-slate-700">{text}</div>
    }

    return (
        <div className="whitespace-pre-wrap text-[15px] leading-8 text-slate-700">
            {text.slice(0, start)}
            <mark
                ref={highlightRef}
                className="rounded-lg bg-yellow-200 px-1.5 py-0.5 text-slate-900 shadow-[0_0_0_6px_rgba(253,224,71,0.18)]"
            >
                {text.slice(start, end)}
            </mark>
            {text.slice(end)}
        </div>
    )
}

export default function DocumentViewerPage() {
    const [params, setParams] = useState<ViewerParams | null>(null)
    const [content, setContent] = useState<DocumentViewerContent | null>(null)
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState('')
    const highlightRef = useRef<HTMLElement>(null)
    const { toast } = useToast()

    useEffect(() => {
        const nextParams = readViewerParams()
        setParams(nextParams)
        if (!nextParams) {
            setError('缺少文档定位参数')
            setLoading(false)
        }
    }, [])

    useEffect(() => {
        if (!params) return
        const currentParams = params
        let cancelled = false

        async function load() {
            setLoading(true)
            setError('')
            try {
                const nextContent = await getDocumentViewerContent(currentParams.docId, currentParams.citationId)
                if (!cancelled) setContent(nextContent)
            } catch (err: any) {
                if (cancelled) return
                const nextError = err?.message || '原文加载失败'
                setError(nextError)
                toast({ title: '错误', description: nextError, variant: 'destructive' })
            } finally {
                if (!cancelled) setLoading(false)
            }
        }

        void load()
        return () => {
            cancelled = true
        }
    }, [params, toast])

    useEffect(() => {
        if (!content || !highlightRef.current) return
        const timer = window.setTimeout(() => {
            highlightRef.current?.scrollIntoView({ behavior: 'auto', block: 'center' })
        }, 0)
        return () => window.clearTimeout(timer)
    }, [content])

    const segmentLabel = content
        ? [content.citation_meta.section, content.citation_meta.article_no].filter(Boolean).join(' · ')
        : ''

    return (
        <main className="min-h-screen bg-[#f5f5f7] px-4 py-4 md:px-6 md:py-6">
            <div className="mx-auto flex min-h-[calc(100vh-2rem)] max-w-[1480px] flex-col overflow-hidden rounded-[36px] border border-white/80 bg-[linear-gradient(180deg,rgba(255,255,255,0.9),rgba(248,250,252,0.84))] shadow-[0_32px_90px_rgba(15,23,42,0.08)] backdrop-blur-2xl">
                <header className="flex flex-wrap items-center justify-between gap-6 border-b border-slate-200/70 px-6 py-6 md:px-8">
                    <div className="space-y-2">
                        <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-slate-400">Document View</p>
                        <div>
                            <h1 className="text-[2rem] font-semibold tracking-[-0.04em] text-slate-950">
                                {content?.title || '原文查看'}
                            </h1>
                            <p className="mt-1 text-sm leading-7 text-slate-500">
                                连续正文阅读模式，系统会自动定位当前引用命中的内容，不再按分块展示。
                            </p>
                        </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-3">
                        {content?.download_url ? (
                            <a href={resolveApiUrl(content.download_url)} target="_blank" rel="noreferrer">
                                <Button className="h-11 rounded-full bg-[#0b62d6] px-5 text-sm font-semibold text-white shadow-[0_16px_36px_rgba(11,98,214,0.28)] hover:bg-[#0a58c3]">
                                    <Download className="mr-2 h-4 w-4" />
                                    下载原件
                                </Button>
                            </a>
                        ) : null}
                        <Link href="/chat">
                            <Button variant="ghost" className="h-11 rounded-full border border-slate-200 bg-white px-5 text-sm font-semibold text-slate-700 hover:bg-slate-50">
                                <ArrowLeft className="mr-2 h-4 w-4" />
                                返回聊天页
                            </Button>
                        </Link>
                    </div>
                </header>

                <section className="grid gap-4 border-b border-slate-200/70 px-6 py-5 md:grid-cols-[200px_220px_minmax(0,1fr)] md:px-8">
                    <div className="rounded-[24px] border border-slate-100 bg-white/80 px-4 py-4 shadow-sm">
                        <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-400">文档类型</p>
                        <p className="mt-2 text-sm font-semibold text-slate-950">{content?.doc_type?.toUpperCase() || '-'}</p>
                    </div>
                    <div className="rounded-[24px] border border-slate-100 bg-white/80 px-4 py-4 shadow-sm">
                        <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-400">定位标签</p>
                        <p className="mt-2 text-sm font-semibold text-slate-950">{segmentLabel || '命中片段'}</p>
                    </div>
                    <div className="rounded-[24px] border border-slate-100 bg-white/80 px-4 py-4 shadow-sm">
                        <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-400">引用摘要</p>
                        <p className="mt-2 text-sm leading-7 text-slate-600">{content?.citation_meta.snippet || '等待加载引用摘要'}</p>
                    </div>
                </section>

                <div className="flex-1 overflow-y-auto px-6 py-6 md:px-8">
                    {loading ? (
                        <div className="flex min-h-[420px] flex-col items-center justify-center gap-4 rounded-[30px] border border-dashed border-slate-200 bg-white/70">
                            <Loader2 className="h-8 w-8 animate-spin text-[#0b62d6]" />
                            <p className="text-sm font-medium text-slate-500">正在准备原文视图...</p>
                        </div>
                    ) : error ? (
                        <div className="flex min-h-[420px] flex-col items-center justify-center gap-4 rounded-[30px] border border-dashed border-slate-200 bg-white/70 px-8 text-center">
                            <FileQuestion className="h-12 w-12 text-slate-300" />
                            <div className="space-y-2">
                                <h2 className="text-lg font-semibold text-slate-950">原文暂不可用</h2>
                                <p className="text-sm leading-7 text-slate-500">{error}</p>
                            </div>
                        </div>
                    ) : content ? (
                        <section className="rounded-[32px] border border-white/80 bg-white/86 p-6 shadow-[0_24px_72px_rgba(15,23,42,0.06)] md:p-8">
                            <div className="mb-6 flex flex-wrap items-center justify-between gap-4 border-b border-slate-100 pb-5">
                                <div className="flex items-center gap-3">
                                    <div className="flex h-11 w-11 items-center justify-center rounded-[18px] bg-blue-50 text-[#0b62d6]">
                                        <FileText className="h-5 w-5" />
                                    </div>
                                    <div>
                                        <p className="text-sm font-semibold text-slate-950">原文视图</p>
                                        <p className="text-xs uppercase tracking-[0.16em] text-slate-400">连续正文 + 命中高亮</p>
                                    </div>
                                </div>
                                <p className="text-xs text-slate-400">页面会自动滚动到当前引用命中的位置。</p>
                            </div>

                            {renderViewerText(content, highlightRef)}
                        </section>
                    ) : (
                        <div className="flex min-h-[420px] flex-col items-center justify-center gap-4 rounded-[30px] border border-dashed border-slate-200 bg-white/70 px-8 text-center">
                            <FileQuestion className="h-12 w-12 text-slate-300" />
                            <div className="space-y-2">
                                <h2 className="text-lg font-semibold text-slate-950">暂无可展示的文档内容</h2>
                                <p className="text-sm leading-7 text-slate-500">该引用尚未生成可供查看的原文内容。</p>
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </main>
    )
}
