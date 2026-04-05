'use client'

import Link from 'next/link'
import AuthGuard from '@/components/AuthGuard'

export default function LegalShellPage() {
    return (
        <AuthGuard>
            <main className="min-h-screen bg-stone-100 px-6 py-16">
                <div className="mx-auto max-w-3xl rounded-3xl border border-stone-200 bg-white p-10 shadow-sm">
                    <p className="text-sm font-semibold uppercase tracking-[0.2em] text-amber-700">Legacy Route</p>
                    <h1 className="mt-4 text-3xl font-semibold text-stone-900">`/legal-shell` 已降级为兼容入口</h1>
                    <div className="mt-6 space-y-4 text-sm leading-7 text-stone-700">
                        <p>
                            这个历史联调页不再承担演示和日常使用职责，避免答辩时同时出现旧入口和主入口，造成页面定位混乱。
                        </p>
                        <p>
                            当前正式入口只有两个：
                            <br />
                            1. `/login`：登录入口
                            <br />
                            2. `/chat`：聊天工作台、workflow 面板、案情档案和引用查看
                        </p>
                        <p>
                            如果你需要知识库导入、分类和索引管理，请直接进入 `/knowledge`。
                        </p>
                    </div>
                    <div className="mt-8 flex flex-wrap gap-3">
                        <Link
                            href="/chat"
                            className="rounded-full bg-stone-900 px-5 py-3 text-sm font-medium text-white transition hover:bg-stone-700"
                        >
                            进入聊天工作台
                        </Link>
                        <Link
                            href="/knowledge"
                            className="rounded-full border border-stone-300 px-5 py-3 text-sm font-medium text-stone-700 transition hover:border-stone-500 hover:text-stone-900"
                        >
                            打开知识库管理
                        </Link>
                    </div>
                </div>
            </main>
        </AuthGuard>
    )
}
