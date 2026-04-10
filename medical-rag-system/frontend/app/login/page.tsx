'use client'

import Link from 'next/link'
import { Suspense, useEffect, useState } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { login } from '@/lib/api/legalRag'
import { useAppSession } from '@/lib/session/AppSessionProvider'
import { AlertCircle, ArrowRight, Loader2, Mail, Lock, ShieldCheck } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Alert, AlertDescription } from '@/components/ui/alert'

function LoginPageContent() {
    const router = useRouter()
    const searchParams = useSearchParams()
    const next = searchParams.get('next') || '/chat'
    const { loading, user, refreshSession } = useAppSession()

    const [email, setEmail] = useState('')
    const [password, setPassword] = useState('')
    const [submitting, setSubmitting] = useState(false)
    const [error, setError] = useState('')

    useEffect(() => {
        if (!loading && user) {
            router.replace(next)
        }
    }, [loading, next, router, user])

    async function handleFinish(e: React.FormEvent) {
        e.preventDefault()
        if (!email || !password) {
            setError('请输入邮箱和密码')
            return
        }

        setSubmitting(true)
        setError('')
        try {
            const result = await login({ email, password })
            await refreshSession(result.default_kb_id || result.user.default_kb_id || undefined)
            router.replace(next)
        } catch (err: any) {
            setError(err?.message || '登录失败')
        } finally {
            setSubmitting(false)
        }
    }

    return (
        <main className="min-h-screen bg-[#f8f9fa] text-slate-900">
            <header className="flex items-center justify-between px-8 py-7 lg:px-12">
                <div
                    className="text-[1.7rem] font-semibold tracking-[-0.05em] text-slate-900"
                    style={{ fontFamily: 'Georgia, "Songti SC", serif' }}
                >
                    The Juridical Editorial
                </div>
                <div className="hidden items-center gap-8 text-[11px] uppercase tracking-[0.2em] text-slate-500 md:flex">
                    <span>Archive</span>
                    <span>Practice Areas</span>
                    <span>Legal AI Lab</span>
                </div>
            </header>

            <section className="relative flex min-h-[calc(100vh-170px)] items-center justify-center overflow-hidden px-6 pb-12">
                <div className="pointer-events-none absolute inset-0">
                    <div className="absolute -left-[8%] top-[8%] h-[420px] w-[420px] rounded-full bg-slate-200/70 blur-[140px]" />
                    <div className="absolute bottom-[-10%] right-[-6%] h-[520px] w-[520px] rounded-full bg-blue-100/70 blur-[160px]" />
                </div>

                <div className="relative z-10 grid w-full max-w-[1120px] overflow-hidden rounded-[32px] border border-white/80 bg-white/85 shadow-[0_32px_80px_rgba(15,23,42,0.08)] backdrop-blur-2xl md:grid-cols-[1.02fr_0.98fr]">
                    <div className="hidden flex-col justify-between border-r border-slate-200/60 bg-slate-50/90 p-12 md:flex">
                        <div>
                            <div className="inline-flex items-center gap-2 rounded-full bg-slate-200/80 px-3 py-1 text-[10px] font-semibold uppercase tracking-[0.22em] text-slate-600">
                                <ShieldCheck className="h-3.5 w-3.5" />
                                Encrypted Workspace
                            </div>
                            <h1
                                className="mt-8 max-w-md text-[3.5rem] font-semibold leading-[1.02] tracking-[-0.08em] text-slate-950"
                                style={{ fontFamily: 'Georgia, "Songti SC", serif' }}
                            >
                                The Intelligence Behind the Inquiry.
                            </h1>
                            <p className="mt-6 max-w-md text-sm leading-8 text-slate-500">
                                Access your private repository of legal insights, case law synthesis, and automated editorial reviews.
                            </p>
                        </div>

                        <div className="space-y-6">
                            <div className="overflow-hidden rounded-[20px] border border-slate-300/60 bg-[linear-gradient(180deg,#2f3540,#111827)] p-8 shadow-[inset_0_1px_0_rgba(255,255,255,0.08)]">
                                <div className="flex aspect-[4/3] items-center justify-center rounded-[18px] border border-white/10 bg-[radial-gradient(circle_at_top,rgba(255,255,255,0.08),transparent_32%),linear-gradient(180deg,rgba(255,255,255,0.02),rgba(255,255,255,0.01))]">
                                    <div className="relative h-36 w-36">
                                        <div className="absolute left-1/2 top-0 h-28 w-[3px] -translate-x-1/2 rounded-full bg-white/80" />
                                        <div className="absolute left-1/2 top-7 h-[3px] w-28 -translate-x-1/2 rounded-full bg-white/80" />
                                        <div className="absolute left-4 top-8 h-12 w-12 rotate-45 rounded-b-[36px] border border-white/80 border-t-0 border-l-0" />
                                        <div className="absolute right-4 top-8 h-12 w-12 -rotate-45 rounded-b-[36px] border border-white/80 border-t-0 border-r-0" />
                                        <div className="absolute bottom-3 left-1/2 h-[3px] w-20 -translate-x-1/2 rounded-full bg-white/80" />
                                    </div>
                                </div>
                            </div>

                            <div className="flex items-center gap-4">
                                <div className="flex h-11 w-11 items-center justify-center rounded-full bg-white text-slate-700 shadow-sm">
                                    <ShieldCheck className="h-5 w-5" />
                                </div>
                                <div className="text-xs leading-6 text-slate-500">
                                    <p className="font-semibold text-slate-900">知识库与会话状态受保护</p>
                                    <p>登录后会自动恢复你的默认知识库与最近使用的工作上下文。</p>
                                </div>
                            </div>
                        </div>
                    </div>

                    <div className="flex flex-col justify-center px-8 py-10 md:px-14 md:py-16">
                        <div className="mb-10">
                            <h2
                                className="text-[2.2rem] font-semibold tracking-[-0.06em] text-slate-950"
                                style={{ fontFamily: 'Georgia, "Songti SC", serif' }}
                            >
                                Sign in to workspace
                            </h2>
                            <p className="mt-2 text-sm leading-7 text-slate-500">
                                使用你的账号进入劳动争议法律辅助咨询工作台。
                            </p>
                        </div>

                        <form onSubmit={handleFinish} className="space-y-7">
                            {error ? (
                                <Alert className="rounded-[20px] border-red-100 bg-red-50 text-red-700">
                                    <AlertCircle className="h-4 w-4" />
                                    <AlertDescription className="text-sm">{error}</AlertDescription>
                                </Alert>
                            ) : null}

                            <div className="space-y-6">
                                <div className="group">
                                    <Label htmlFor="email" className="mb-2 block text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500 group-focus-within:text-[#0b62d6]">
                                        邮箱地址
                                    </Label>
                                    <div className="flex items-center border-b border-slate-200 bg-transparent px-1 focus-within:border-[#0b62d6]">
                                        <Mail className="mr-3 h-4 w-4 text-slate-400" />
                                        <Input
                                            id="email"
                                            type="email"
                                            autoComplete="email"
                                            placeholder="name@example.com"
                                            value={email}
                                            onChange={(event) => setEmail(event.target.value)}
                                            className="h-12 border-0 bg-transparent px-0 shadow-none focus-visible:ring-0"
                                        />
                                    </div>
                                </div>

                                <div className="group">
                                    <div className="mb-2 flex items-center justify-between">
                                        <Label htmlFor="password" className="block text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500 group-focus-within:text-[#0b62d6]">
                                            密码
                                        </Label>
                                        <button type="button" className="text-[11px] font-semibold uppercase tracking-[0.18em] text-[#0b62d6]">
                                            Recovery
                                        </button>
                                    </div>
                                    <div className="flex items-center border-b border-slate-200 bg-transparent px-1 focus-within:border-[#0b62d6]">
                                        <Lock className="mr-3 h-4 w-4 text-slate-400" />
                                        <Input
                                            id="password"
                                            type="password"
                                            autoComplete="current-password"
                                            placeholder="••••••••"
                                            value={password}
                                            onChange={(event) => setPassword(event.target.value)}
                                            className="h-12 border-0 bg-transparent px-0 shadow-none focus-visible:ring-0"
                                        />
                                    </div>
                                </div>
                            </div>

                            <label className="flex items-center gap-3 text-xs text-slate-500">
                                <input type="checkbox" className="h-4 w-4 rounded border-slate-300 text-[#0b62d6] focus:ring-[#0b62d6]" />
                                在当前设备保持登录 12 小时
                            </label>

                            <Button
                                type="submit"
                                disabled={submitting}
                                className="h-12 w-full rounded-[18px] bg-[linear-gradient(135deg,#4f5d6e,#394555)] text-sm font-semibold text-white shadow-[0_18px_36px_rgba(79,93,110,0.22)] hover:opacity-95"
                            >
                                {submitting ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <ArrowRight className="mr-2 h-4 w-4" />}
                                {submitting ? '验证中...' : '登录'}
                            </Button>
                        </form>

                        <div className="mt-10">
                            <div className="relative mb-8">
                                <div className="absolute inset-0 flex items-center">
                                    <div className="w-full border-t border-slate-200" />
                                </div>
                                <div className="relative flex justify-center">
                                    <span className="bg-white px-4 text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-400">
                                        Partner Authentication
                                    </span>
                                </div>
                            </div>

                            <div className="grid gap-3 sm:grid-cols-2">
                                <button type="button" className="h-11 rounded-[18px] border border-slate-200 bg-white text-sm font-semibold text-slate-700 transition hover:bg-slate-50">
                                    Google
                                </button>
                                <button type="button" className="h-11 rounded-[18px] border border-slate-200 bg-white text-sm font-semibold text-slate-700 transition hover:bg-slate-50">
                                    Microsoft
                                </button>
                            </div>
                        </div>

                        <p className="mt-10 text-center text-sm text-slate-500 md:text-left">
                            还没有账号？
                            <Link href="/register" className="ml-2 font-semibold text-[#0b62d6] hover:underline">
                                立即注册
                            </Link>
                        </p>
                    </div>
                </div>
            </section>

            <footer className="flex flex-col items-center justify-between gap-4 px-8 pb-8 text-[11px] uppercase tracking-[0.16em] text-slate-500 md:flex-row md:px-12">
                <span>© 2026 The Juridical Editorial</span>
                <div className="flex flex-wrap items-center justify-center gap-5">
                    <span>Security Policy</span>
                    <span>Terms</span>
                    <span>Privacy</span>
                    <span>Contact</span>
                </div>
            </footer>
        </main>
    )
}

export default function LoginPage() {
    return (
        <Suspense fallback={null}>
            <LoginPageContent />
        </Suspense>
    )
}
