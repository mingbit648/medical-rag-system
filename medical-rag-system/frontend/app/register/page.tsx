'use client'

import Link from 'next/link'
import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { register } from '@/lib/api/legalRag'
import { useAppSession } from '@/lib/session/AppSessionProvider'
import { AlertCircle, ArrowRight, CheckCircle2, Loader2, Lock, Mail, User } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Alert, AlertDescription } from '@/components/ui/alert'

export default function RegisterPage() {
    const router = useRouter()
    const { loading, user, refreshSession } = useAppSession()

    const [submitting, setSubmitting] = useState(false)
    const [error, setError] = useState('')
    const [formData, setFormData] = useState({
        display_name: '',
        email: '',
        password: '',
        confirmPassword: '',
    })

    useEffect(() => {
        if (!loading && user) {
            router.replace('/chat')
        }
    }, [loading, router, user])

    const handleChange = (event: React.ChangeEvent<HTMLInputElement>) => {
        setFormData((prev) => ({ ...prev, [event.target.id]: event.target.value }))
    }

    async function handleFinish(event: React.FormEvent) {
        event.preventDefault()
        const { display_name, email, password, confirmPassword } = formData

        if (!email || !password) {
            setError('请输入邮箱和密码')
            return
        }

        if (password.length < 8) {
            setError('密码至少需要 8 位字符')
            return
        }

        if (password !== confirmPassword) {
            setError('两次输入的密码不一致')
            return
        }

        setSubmitting(true)
        setError('')
        try {
            const result = await register({ email, password, display_name })
            await refreshSession(result.default_kb_id || result.user.default_kb_id || undefined)
            router.replace('/chat')
        } catch (err: any) {
            setError(err?.message || '注册失败')
        } finally {
            setSubmitting(false)
        }
    }

    return (
        <main className="min-h-screen bg-[#f5f6f8] text-slate-900">
            <header className="flex items-center justify-between px-7 py-7 lg:px-10">
                <div className="text-[1.1rem] font-semibold tracking-[-0.04em] text-slate-950">
                    劳动争议法律辅助咨询 RAG 系统
                </div>
                <div className="hidden items-center gap-8 text-[11px] uppercase tracking-[0.18em] text-slate-500 md:flex">
                    <span>工作台</span>
                    <span>案件库</span>
                    <span>法规索引</span>
                </div>
                <Button
                    type="button"
                    variant="ghost"
                    onClick={() => router.push('/login')}
                    className="h-10 rounded-full bg-white px-4 text-xs font-semibold text-slate-700 shadow-sm hover:bg-slate-50"
                >
                    前往登录
                </Button>
            </header>

            <section className="relative flex min-h-[calc(100vh-170px)] items-center justify-center overflow-hidden px-6 pb-10">
                <div className="pointer-events-none absolute inset-0">
                    <div className="absolute left-[12%] top-[8%] h-[360px] w-[360px] rounded-full bg-white blur-[130px]" />
                    <div className="absolute bottom-[-8%] right-[8%] h-[420px] w-[420px] rounded-full bg-blue-100/80 blur-[150px]" />
                </div>

                <div className="relative z-10 w-full max-w-[1180px] rounded-[38px] border border-white/80 bg-[linear-gradient(180deg,rgba(255,255,255,0.88),rgba(248,250,252,0.82))] px-6 py-8 shadow-[0_30px_90px_rgba(15,23,42,0.08)] backdrop-blur-2xl md:px-10 md:py-10">
                    <div className="grid gap-10 lg:grid-cols-[1fr_430px] lg:items-center">
                        <div className="space-y-8 px-2">
                            <div className="space-y-4">
                                <div className="inline-flex items-center gap-2 rounded-full bg-blue-50 px-3 py-1 text-[10px] font-semibold uppercase tracking-[0.22em] text-blue-700">
                                    Apple Style Redesign
                                </div>
                                <div className="space-y-3">
                                    <h1 className="max-w-3xl text-[2.8rem] font-semibold leading-[1.05] tracking-[-0.08em] text-slate-950 md:text-[3.4rem]">
                                        开启劳动争议法律工作台
                                    </h1>
                                    <p className="max-w-2xl text-sm leading-8 text-slate-500">
                                        注册后系统会自动创建默认私有知识库，并把聊天问答、引用回溯、案件工作台和案件产物纳入同一条工作流。
                                    </p>
                                </div>
                            </div>

                            <div className="grid gap-4 md:grid-cols-3">
                                {[
                                    ['可追溯问答', '聊天回答保留引用摘录与打开原文入口。'],
                                    ['案件工作台', '案情、主张、证据、产物共享同一业务模型。'],
                                    ['私有知识库', '注册即获得默认私有库，可继续导入 PDF、DOCX、TXT、HTML 和 Markdown。'],
                                ].map(([title, copy]) => (
                                    <div key={title} className="rounded-[26px] border border-white/80 bg-white/70 p-5 shadow-[0_18px_44px_rgba(15,23,42,0.05)]">
                                        <p className="text-sm font-semibold text-slate-950">{title}</p>
                                        <p className="mt-2 text-xs leading-6 text-slate-500">{copy}</p>
                                    </div>
                                ))}
                            </div>
                        </div>

                        <div className="rounded-[30px] border border-white/80 bg-white/88 p-7 shadow-[0_20px_60px_rgba(15,23,42,0.08)]">
                            <div className="mb-8">
                                <h2 className="text-[1.9rem] font-semibold tracking-[-0.05em] text-slate-950">注册账号</h2>
                                <p className="mt-2 text-sm leading-7 text-slate-500">
                                    创建一个用于劳动争议法律辅助咨询的受保护工作空间。
                                </p>
                            </div>

                            <form onSubmit={handleFinish} className="space-y-5">
                                {error ? (
                                    <Alert className="rounded-[20px] border-red-100 bg-red-50 text-red-700">
                                        <AlertCircle className="h-4 w-4" />
                                        <AlertDescription className="text-sm">{error}</AlertDescription>
                                    </Alert>
                                ) : null}

                                <div className="space-y-2">
                                    <Label htmlFor="display_name" className="text-sm font-semibold text-slate-700">
                                        昵称
                                    </Label>
                                    <div className="relative">
                                        <User className="pointer-events-none absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                                        <Input
                                            id="display_name"
                                            placeholder="您的姓名或称呼"
                                            value={formData.display_name}
                                            onChange={handleChange}
                                            className="h-12 rounded-[18px] border-slate-200 bg-slate-50 pl-11 text-sm font-medium"
                                        />
                                    </div>
                                </div>

                                <div className="space-y-2">
                                    <Label htmlFor="email" className="text-sm font-semibold text-slate-700">
                                        邮箱地址
                                    </Label>
                                    <div className="relative">
                                        <Mail className="pointer-events-none absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                                        <Input
                                            id="email"
                                            type="email"
                                            autoComplete="email"
                                            placeholder="name@example.com"
                                            value={formData.email}
                                            onChange={handleChange}
                                            className="h-12 rounded-[18px] border-slate-200 bg-slate-50 pl-11 text-sm font-medium"
                                        />
                                    </div>
                                </div>

                                <div className="space-y-2">
                                    <Label htmlFor="password" className="text-sm font-semibold text-slate-700">
                                        密码
                                    </Label>
                                    <div className="relative">
                                        <Lock className="pointer-events-none absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                                        <Input
                                            id="password"
                                            type="password"
                                            autoComplete="new-password"
                                            placeholder="至少 8 位字符"
                                            value={formData.password}
                                            onChange={handleChange}
                                            className="h-12 rounded-[18px] border-slate-200 bg-slate-50 pl-11 text-sm font-medium"
                                        />
                                    </div>
                                </div>

                                <div className="space-y-2">
                                    <Label htmlFor="confirmPassword" className="text-sm font-semibold text-slate-700">
                                        确认密码
                                    </Label>
                                    <div className="relative">
                                        <CheckCircle2 className="pointer-events-none absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                                        <Input
                                            id="confirmPassword"
                                            type="password"
                                            autoComplete="new-password"
                                            placeholder="再次输入密码"
                                            value={formData.confirmPassword}
                                            onChange={handleChange}
                                            className="h-12 rounded-[18px] border-slate-200 bg-slate-50 pl-11 text-sm font-medium"
                                        />
                                    </div>
                                </div>

                                <label className="flex items-start gap-3 text-xs leading-6 text-slate-500">
                                    <input type="checkbox" className="mt-1 h-4 w-4 rounded border-slate-300 text-[#0b62d6] focus:ring-[#0b62d6]" />
                                    注册后系统将为你自动创建默认私有知识库，并用于隔离会话上下文与文档管理权限。
                                </label>

                                <Button
                                    type="submit"
                                    disabled={submitting}
                                    className="h-12 w-full rounded-[18px] bg-[#0b62d6] text-sm font-semibold text-white shadow-[0_18px_36px_rgba(11,98,214,0.28)] hover:bg-[#0a58c3]"
                                >
                                    {submitting ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <ArrowRight className="mr-2 h-4 w-4" />}
                                    {submitting ? '注册并初始化...' : '注册并进入系统'}
                                </Button>
                            </form>

                            <p className="mt-8 text-center text-sm text-slate-500">
                                已有账号？
                                <Link href="/login" className="ml-2 font-semibold text-[#0b62d6] hover:underline">
                                    立即登录
                                </Link>
                            </p>
                        </div>
                    </div>
                </div>
            </section>

            <footer className="flex flex-col items-center justify-between gap-4 px-7 pb-7 text-[11px] uppercase tracking-[0.14em] text-slate-500 md:flex-row md:px-10">
                <span>© 2026 劳动争议法律辅助咨询 RAG 系统</span>
                <div className="flex flex-wrap items-center justify-center gap-5">
                    <span>隐私政策</span>
                    <span>服务条款</span>
                    <span>联系我们</span>
                </div>
            </footer>
        </main>
    )
}
