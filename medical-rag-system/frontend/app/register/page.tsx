'use client'

import Link from 'next/link'
import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { register } from '@/lib/api/legalRag'
import { useAppSession } from '@/lib/session/AppSessionProvider'
import { motion, AnimatePresence } from 'framer-motion'
import { AlertCircle, Loader2, Mail, Lock, User, MessageSquare, CheckCircle2 } from 'lucide-react'

// shadcn components
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@/components/ui/card'
import { Alert, AlertDescription } from '@/components/ui/alert'

export default function RegisterPage() {
    const router = useRouter()
    const { loading, user, refreshSession } = useAppSession()
    const [submitting, setSubmitting] = useState(false)
    const [error, setError] = useState('')
    
    // Form state
    const [formData, setFormData] = useState({
        display_name: '',
        email: '',
        password: '',
        confirmPassword: ''
    })

    useEffect(() => {
        if (!loading && user) {
            router.replace('/chat')
        }
    }, [loading, router, user])

    const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        setFormData(prev => ({ ...prev, [e.target.id]: e.target.value }))
    }

    async function handleFinish(e: React.FormEvent) {
        e.preventDefault()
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
        <main className="min-h-screen flex items-center justify-center p-6 bg-[#fbfbfd] relative overflow-hidden font-sans">
            {/* Apple style ambient background with animated blobs */}
            <div className="absolute inset-0 pointer-events-none overflow-hidden">
                <div className="absolute top-[10%] left-[20%] w-[35%] h-[35%] rounded-full bg-blue-500/5 blur-[120px] animate-pulse" />
                <div className="absolute -bottom-[5%] -right-[5%] w-[45%] h-[45%] rounded-full bg-indigo-500/5 blur-[120px] animate-pulse [animation-delay:3s]" />
            </div>
            
            <motion.div
                initial={{ opacity: 0, scale: 0.95, y: 10 }}
                animate={{ opacity: 1, scale: 1, y: 0 }}
                transition={{ duration: 0.8, ease: [0.16, 1, 0.3, 1] }}
                className="w-full max-w-[440px] z-10 py-12"
            >
                <div className="text-center mb-10">
                    <motion.div
                        initial={{ opacity: 0, y: -20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.2 }}
                        className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-white shadow-xl shadow-black/5 mb-6 border border-white/50"
                    >
                        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-600 to-purple-700 p-2 text-white flex items-center justify-center">
                            <MessageSquare className="w-6 h-6 shrink-0" />
                        </div>
                    </motion.div>
                    <motion.h1 
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: 0.3 }}
                        className="text-3xl font-bold tracking-tight text-slate-900 mb-2"
                    >
                        开启劳动争议法律工作台
                    </motion.h1>
                    <motion.p 
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: 0.4 }}
                        className="text-slate-500 font-medium"
                    >
                        创建一个受保护的账号，开始使用可追溯的法律辅助咨询系统
                    </motion.p>
                </div>

                <Card className="shadow-[0_20px_50px_rgba(0,0,0,0.05)] border-white/60 bg-white/70 backdrop-blur-2xl rounded-[28px] overflow-hidden">
                    <CardHeader className="space-y-1 pb-6 pt-8">
                        <CardTitle className="text-xl font-semibold">注册账号</CardTitle>
                        <CardDescription className="text-[15px]">填写以下信息完成账号创建</CardDescription>
                    </CardHeader>
                    <CardContent className="px-8">
                        <form onSubmit={handleFinish} className="space-y-4">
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
                            
                            <div className="space-y-3">
                                <div className="space-y-1.5">
                                    <Label htmlFor="display_name" className="text-sm font-semibold ml-1 text-slate-700">昵称</Label>
                                    <div className="relative group">
                                        <User className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400 group-focus-within:text-indigo-500 transition-colors" />
                                        <Input 
                                            id="display_name" 
                                            placeholder="您在系统中的称呼"
                                            value={formData.display_name}
                                            onChange={handleChange}
                                            className="h-11 pl-10 bg-slate-100/50 border-transparent focus:bg-white focus:border-indigo-500/30 transition-all rounded-xl placeholder:text-slate-400 group-focus-within:shadow-[0_0_0_4px_rgba(79,70,229,0.1)]"
                                        />
                                    </div>
                                </div>
                                
                                <div className="space-y-1.5">
                                    <Label htmlFor="email" className="text-sm font-semibold ml-1 text-slate-700">邮箱地址</Label>
                                    <div className="relative group">
                                        <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400 group-focus-within:text-indigo-500 transition-colors" />
                                        <Input 
                                            id="email" 
                                            placeholder="name@example.com"
                                            type="email" 
                                            autoComplete="email" 
                                            value={formData.email}
                                            onChange={handleChange}
                                            className="h-11 pl-10 bg-slate-100/50 border-transparent focus:bg-white focus:border-indigo-500/30 transition-all rounded-xl placeholder:text-slate-400 group-focus-within:shadow-[0_0_0_4px_rgba(79,70,229,0.1)]"
                                        />
                                    </div>
                                </div>

                                <div className="space-y-1.5">
                                    <Label htmlFor="password" title="密码" className="text-sm font-semibold text-slate-700 ml-1">密码</Label>
                                    <div className="relative group">
                                        <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400 group-focus-within:text-indigo-500 transition-colors" />
                                        <Input 
                                            id="password" 
                                            type="password" 
                                            placeholder="至少 8 位字符"
                                            autoComplete="new-password"
                                            value={formData.password}
                                            onChange={handleChange}
                                            className="h-11 pl-10 bg-slate-100/50 border-transparent focus:bg-white focus:border-indigo-500/30 transition-all rounded-xl group-focus-within:shadow-[0_0_0_4px_rgba(79,70,229,0.1)]"
                                        />
                                    </div>
                                </div>

                                <div className="space-y-1.5">
                                    <Label htmlFor="confirmPassword" title="确认密码" className="text-sm font-semibold text-slate-700 ml-1">确认密码</Label>
                                    <div className="relative group">
                                        <CheckCircle2 className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400 group-focus-within:text-indigo-500 transition-colors" />
                                        <Input 
                                            id="confirmPassword" 
                                            type="password" 
                                            placeholder="再次输入密码"
                                            autoComplete="new-password"
                                            value={formData.confirmPassword}
                                            onChange={handleChange}
                                            className="h-11 pl-10 bg-slate-100/50 border-transparent focus:bg-white focus:border-indigo-500/30 transition-all rounded-xl group-focus-within:shadow-[0_0_0_4px_rgba(79,70,229,0.1)]"
                                        />
                                    </div>
                                </div>
                            </div>

                            <Button 
                                type="submit" 
                                disabled={submitting} 
                                className="w-full h-12 text-[15px] font-bold rounded-xl bg-slate-900 hover:bg-slate-800 transition-all active:scale-[0.98] shadow-lg shadow-slate-900/10 mt-6"
                            >
                                {submitting ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : null}
                                {submitting ? '注册并初始化...' : '注册并进入系统'}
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
                            已有账号？{' '}
                            <Link href="/login" className="text-blue-600 hover:text-blue-700 font-bold decoration-2 underline-offset-4 hover:underline transition-all">
                                立即登录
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
                    注册即表示您同意我们的服务条款。
                    我们将为您自动创建一个默认的私有知识库。
                </motion.p>
            </motion.div>
        </main>
    )
}
