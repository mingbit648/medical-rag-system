'use client'

import Link from 'next/link'
import { Suspense, useEffect, useState } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { login } from '@/lib/api/legalRag'
import { useAppSession } from '@/lib/session/AppSessionProvider'
import { motion, AnimatePresence } from 'framer-motion'
import { AlertCircle, Loader2, Mail, Lock, MessageSquare } from 'lucide-react'

// shadcn components
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@/components/ui/card'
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
        <main className="min-h-screen flex items-center justify-center p-6 bg-[#fbfbfd] relative overflow-hidden font-sans">
            {/* Apple style ambient background with animated blobs */}
            <div className="absolute inset-0 pointer-events-none overflow-hidden">
                <div className="absolute -top-[10%] -left-[10%] w-[40%] h-[40%] rounded-full bg-blue-500/5 blur-[120px] animate-pulse" />
                <div className="absolute top-[20%] -right-[5%] w-[35%] h-[35%] rounded-full bg-purple-500/5 blur-[120px] animate-pulse [animation-delay:2s]" />
                <div className="absolute -bottom-[10%] left-[20%] w-[30%] h-[30%] rounded-full bg-indigo-500/5 blur-[120px] animate-pulse [animation-delay:4s]" />
            </div>
            
            <motion.div
                initial={{ opacity: 0, scale: 0.95, y: 10 }}
                animate={{ opacity: 1, scale: 1, y: 0 }}
                transition={{ duration: 0.8, ease: [0.16, 1, 0.3, 1] }}
                className="w-full max-w-[420px] z-10"
            >
                <div className="text-center mb-10">
                    <motion.div
                        initial={{ opacity: 0, y: -20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.2 }}
                        className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-white shadow-xl shadow-black/5 mb-6 border border-white/50"
                    >
                        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-600 to-indigo-700 p-2 text-white flex items-center justify-center">
                            <MessageSquare className="w-6 h-6 shrink-0" />
                        </div>
                    </motion.div>
                    <motion.h1 
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: 0.3 }}
                        className="text-3xl font-bold tracking-tight text-slate-900 mb-2"
                    >
                        欢迎回来
                    </motion.h1>
                    <motion.p 
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: 0.4 }}
                        className="text-slate-500 font-medium"
                    >
                        登录以进入劳动争议法律咨询工作台
                    </motion.p>
                </div>

                <Card className="shadow-[0_20px_50px_rgba(0,0,0,0.05)] border-white/60 bg-white/70 backdrop-blur-2xl rounded-[28px] overflow-hidden">
                    <CardHeader className="space-y-1 pb-6 pt-8">
                        <CardTitle className="text-xl font-semibold">登录</CardTitle>
                        <CardDescription className="text-[15px]">使用您的电子邮箱和密码进入系统</CardDescription>
                    </CardHeader>
                    <CardContent className="px-8">
                        <form onSubmit={handleFinish} className="space-y-5">
                            <AnimatePresence mode="wait">
                                {error && (
                                    <motion.div 
                                        initial={{ opacity: 0, height: 0 }} 
                                        animate={{ opacity: 1, height: 'auto' }}
                                        exit={{ opacity: 0, height: 0 }}
                                    >
                                        <Alert variant="destructive" className="bg-red-50 border-red-100 text-red-600 rounded-xl">
                                            <AlertCircle className="h-4 w-4" />
                                            <AlertDescription className="text-xs font-medium">{error}</AlertDescription>
                                        </Alert>
                                    </motion.div>
                                )}
                            </AnimatePresence>
                            
                            <div className="space-y-4">
                                <div className="space-y-2">
                                    <Label htmlFor="email" className="text-sm font-semibold ml-1 text-slate-700">邮箱地址</Label>
                                    <div className="relative group">
                                        <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400 group-focus-within:text-blue-500 transition-colors" />
                                        <Input 
                                            id="email" 
                                            placeholder="name@example.com"
                                            type="email" 
                                            autoComplete="email" 
                                            value={email}
                                            onChange={(e) => setEmail(e.target.value)}
                                            className="h-12 pl-10 bg-slate-100/50 border-transparent focus:bg-white focus:border-blue-500/30 transition-all rounded-xl placeholder:text-slate-400 group-focus-within:shadow-[0_0_0_4px_rgba(59,130,246,0.1)]"
                                        />
                                    </div>
                                </div>
                                <div className="space-y-2">
                                    <div className="flex items-center justify-between ml-1">
                                        <Label htmlFor="password" title="密码" className="text-sm font-semibold text-slate-700">密码</Label>
                                        <button type="button" className="text-xs font-semibold text-blue-600 hover:text-blue-700 transition-colors">
                                            忘记密码？
                                        </button>
                                    </div>
                                    <div className="relative group">
                                        <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400 group-focus-within:text-blue-500 transition-colors" />
                                        <Input 
                                            id="password" 
                                            type="password" 
                                            placeholder="••••••••"
                                            autoComplete="current-password"
                                            value={password}
                                            onChange={(e) => setPassword(e.target.value)}
                                            className="h-12 pl-10 bg-slate-100/50 border-transparent focus:bg-white focus:border-blue-500/30 transition-all rounded-xl group-focus-within:shadow-[0_0_0_4px_rgba(59,130,246,0.1)]"
                                        />
                                    </div>
                                </div>
                            </div>

                            <Button 
                                type="submit" 
                                disabled={submitting} 
                                className="w-full h-12 text-[15px] font-bold rounded-xl bg-slate-900 hover:bg-slate-800 transition-all active:scale-[0.98] shadow-lg shadow-slate-900/10 mt-2"
                            >
                                {submitting ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : null}
                                {submitting ? '验证中...' : '登录'}
                            </Button>
                        </form>
                    </CardContent>
                    <CardFooter className="flex flex-col space-y-4 px-8 pb-8 pt-4">
                        <div className="relative w-full py-2">
                            <div className="absolute inset-0 flex items-center">
                                <span className="w-full border-t border-slate-100" />
                            </div>
                        </div>
                        <p className="text-center text-sm text-slate-500 font-medium">
                            还没有账号？{' '}
                            <Link href="/register" className="text-blue-600 hover:text-blue-700 font-bold decoration-2 underline-offset-4 hover:underline transition-all">
                                立即注册
                            </Link>
                        </p>
                    </CardFooter>
                </Card>
                
                <motion.p 
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ delay: 0.6 }}
                    className="text-center text-xs text-slate-400 mt-8 font-medium px-4 leading-relaxed"
                >
                    本系统仅提供法律信息辅助，不构成正式法律意见。
                    <br />继续使用即表示您同意我们的服务条款和隐私政策。
                </motion.p>
            </motion.div>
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
