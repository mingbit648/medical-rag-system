'use client'

import { Loader2, Sparkles } from 'lucide-react'
import { useRouter } from 'next/navigation'
import { useEffect } from 'react'
import { useAppSession } from '@/lib/session/AppSessionProvider'

export default function HomePage() {
    const router = useRouter()
    const { loading, user } = useAppSession()

    useEffect(() => {
        if (loading) return
        router.replace(user ? '/chat' : '/login')
    }, [loading, router, user])

    return (
        <main className="flex min-h-screen items-center justify-center overflow-hidden bg-[#f5f5f7] px-6">
            <div className="pointer-events-none absolute inset-0">
                <div className="absolute left-[8%] top-[10%] h-[320px] w-[320px] rounded-full bg-white blur-[120px]" />
                <div className="absolute bottom-[8%] right-[10%] h-[420px] w-[420px] rounded-full bg-blue-100/80 blur-[160px]" />
            </div>

            <div className="relative z-10 w-full max-w-[560px] rounded-[36px] border border-white/80 bg-white/82 p-10 text-center shadow-[0_30px_90px_rgba(15,23,42,0.08)] backdrop-blur-2xl">
                <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-[22px] bg-[#0b62d6] text-white shadow-[0_20px_40px_rgba(11,98,214,0.28)]">
                    <Sparkles className="h-7 w-7" />
                </div>
                <h1 className="mt-6 text-[2rem] font-semibold tracking-[-0.05em] text-slate-950">
                    劳动争议法律辅助咨询系统
                </h1>
                <p className="mt-3 text-sm leading-7 text-slate-500">
                    正在恢复你的工作空间、默认知识库和最近一次会话上下文。
                </p>
                <div className="mt-8 flex items-center justify-center gap-3 text-sm font-medium text-slate-500">
                    <Loader2 className="h-5 w-5 animate-spin text-[#0b62d6]" />
                    跳转中...
                </div>
            </div>
        </main>
    )
}
