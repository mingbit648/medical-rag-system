'use client'

import Link from 'next/link'
import AuthGuard from '@/components/AuthGuard'

export default function LegalShellPage() {
    return (
        <AuthGuard>
            <main className="min-h-screen bg-[#f5f5f7] px-6 py-12">
                <div className="mx-auto max-w-4xl rounded-[36px] border border-white/80 bg-[linear-gradient(180deg,rgba(255,255,255,0.9),rgba(248,250,252,0.84))] p-10 shadow-[0_32px_90px_rgba(15,23,42,0.08)] backdrop-blur-2xl">
                    <div className="inline-flex items-center rounded-full bg-amber-50 px-3 py-1 text-[10px] font-semibold uppercase tracking-[0.22em] text-amber-700">
                        Legacy Route
                    </div>
                    <h1 className="mt-5 text-[2.4rem] font-semibold tracking-[-0.05em] text-slate-950">
                        `/legal-shell` 已降级为兼容入口
                    </h1>
                    <div className="mt-6 space-y-4 text-sm leading-8 text-slate-600">
                        <p>
                            这个历史路由不再承担演示和正式使用职责，保留它只是为了兼容旧链接，避免答辩时出现入口混乱。
                        </p>
                        <p>
                            当前建议直接使用两个主入口：`/chat` 用于智能问答和案件工作台，`/knowledge` 用于知识库导入、分类和索引管理。
                        </p>
                    </div>
                    <div className="mt-8 flex flex-wrap gap-3">
                        <Link
                            href="/chat"
                            className="inline-flex h-11 items-center rounded-full bg-[#0b62d6] px-5 text-sm font-semibold text-white shadow-[0_16px_36px_rgba(11,98,214,0.28)] transition hover:bg-[#0a58c3]"
                        >
                            进入聊天工作台
                        </Link>
                        <Link
                            href="/knowledge"
                            className="inline-flex h-11 items-center rounded-full border border-slate-200 bg-white px-5 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
                        >
                            打开知识库管理
                        </Link>
                    </div>
                </div>
            </main>
        </AuthGuard>
    )
}
