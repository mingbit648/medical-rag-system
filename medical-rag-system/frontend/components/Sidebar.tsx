'use client'

import Link from 'next/link'
import { usePathname, useRouter } from 'next/navigation'
import {
    BookOpen,
    Briefcase,
    Database,
    HelpCircle,
    LogOut,
    MessageSquare,
    PanelLeftClose,
    PanelLeftOpen,
    Scale,
    Settings,
    User,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip'
import { useAppSession } from '@/lib/session/AppSessionProvider'
import {
    SIDEBAR_COLLAPSED_WIDTH,
    SIDEBAR_EXPANDED_WIDTH,
    useSidebar,
} from '@/lib/context/sidebar-context'
import { motion } from 'framer-motion'

const navItems = [
    { name: '智能问答', href: '/chat', icon: MessageSquare },
    { name: '知识库管理', href: '/knowledge', icon: Database },
    { name: '案件中心', href: '/cases', icon: Briefcase },
]

interface SidebarProps {
    mode?: 'desktop' | 'mobile'
}

function getRouteCopy(pathname: string) {
    if (pathname.startsWith('/knowledge')) {
        return {
            kicker: 'Knowledge Base',
            title: '知识库管理',
            description: '上传、分类、索引与查看文档详情，系统库与私有库使用同一套管理界面。',
            icon: Database,
        }
    }

    if (pathname.startsWith('/cases')) {
        return {
            kicker: 'Case Center',
            title: '案件中心',
            description: '查看当前知识库下的咨询案件，并进入完整工作台继续补充主张、证据与产物。',
            icon: Briefcase,
        }
    }

    return {
        kicker: 'Legal Chat',
        title: '聊天工作台',
        description: '切换知识库、继续历史会话，并在回答与案件工作台之间保持同一上下文。',
        icon: MessageSquare,
    }
}

function SidebarFallback({ pathname }: { pathname: string }) {
    const copy = getRouteCopy(pathname)
    const Icon = copy.icon

    return (
        <div className="flex h-full flex-col justify-between gap-8 px-5 py-6">
            <div className="space-y-5">
                <div className="inline-flex items-center gap-2 rounded-full bg-blue-50 px-3 py-1 text-[10px] font-bold uppercase tracking-[0.24em] text-blue-700">
                    <Icon className="h-3.5 w-3.5" />
                    {copy.kicker}
                </div>

                <div className="space-y-3">
                    <h2 className="text-[1.7rem] font-semibold tracking-[-0.04em] text-slate-950">
                        {copy.title}
                    </h2>
                    <p className="text-sm leading-7 text-slate-500">{copy.description}</p>
                </div>

                <div className="rounded-[28px] border border-white/80 bg-white/70 p-5 shadow-[0_20px_60px_rgba(15,23,42,0.06)] backdrop-blur-2xl">
                    <div className="flex items-center gap-3">
                        <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-slate-100 text-slate-700">
                            <BookOpen className="h-5 w-5" />
                        </div>
                        <div className="space-y-1">
                            <p className="text-sm font-semibold text-slate-900">统一工作区</p>
                            <p className="text-xs leading-5 text-slate-500">
                                左侧保持稳定导航，右侧根据当前路由承接具体业务内容。
                            </p>
                        </div>
                    </div>
                </div>
            </div>

            <div className="rounded-[28px] border border-slate-200/70 bg-slate-50/90 p-5">
                <p className="text-[11px] font-semibold uppercase tracking-[0.24em] text-slate-400">Workspace Note</p>
                <p className="mt-3 text-sm leading-7 text-slate-500">
                    `/legal-shell` 已降级为历史兼容页，不再作为主导航入口。
                </p>
            </div>
        </div>
    )
}

export default function Sidebar({ mode = 'desktop' }: SidebarProps) {
    const pathname = usePathname() || ''
    const router = useRouter()
    const { user, logout } = useAppSession()
    const {
        extraContent,
        desktopCollapsed,
        toggleDesktopCollapsed,
        closeMobileSidebar,
    } = useSidebar()

    if (!user) return null

    const isDesktop = mode === 'desktop'
    const expanded = !isDesktop || !desktopCollapsed
    const sidebarWidth = expanded ? SIDEBAR_EXPANDED_WIDTH : SIDEBAR_COLLAPSED_WIDTH

    const handleNavigate = () => {
        if (!isDesktop) {
            closeMobileSidebar()
        }
    }

    const handleLogout = async () => {
        closeMobileSidebar()
        await logout()
        router.replace('/login')
    }

    return (
        <TooltipProvider delayDuration={180}>
            <aside
                style={isDesktop ? { width: sidebarWidth, transitionTimingFunction: 'cubic-bezier(0.2,0.8,0.2,1)' } : undefined}
                className={cn(
                    'flex h-screen overflow-hidden border-r border-slate-200/70 bg-[#f5f5f7] transition-[width] duration-500',
                    isDesktop ? 'shadow-[0_0_0_1px_rgba(255,255,255,0.5)]' : 'w-full'
                )}
            >
                <div className="flex h-full w-[72px] shrink-0 flex-col items-center justify-between border-r border-white/70 bg-[#f3f4f6] py-5">
                    <div className="flex w-full flex-col items-center gap-7">
                        <Link href="/chat" className="transition-transform active:scale-95">
                            <div className="relative flex h-11 w-11 items-center justify-center overflow-hidden rounded-2xl bg-[#0b62d6] text-white shadow-[0_10px_30px_rgba(11,98,214,0.28)]">
                                <div className="absolute inset-0 bg-gradient-to-br from-white/20 to-transparent" />
                                <Scale className="relative h-5 w-5" />
                            </div>
                        </Link>

                        <nav className="flex w-full flex-col items-center gap-4">
                            {navItems.map((item) => {
                                const isActive = pathname === item.href || pathname.startsWith(`${item.href}/`)

                                return (
                                    <Tooltip key={item.href}>
                                        <TooltipTrigger asChild>
                                            <Link
                                                href={item.href}
                                                onClick={handleNavigate}
                                                className={cn(
                                                    'relative flex h-11 w-11 items-center justify-center rounded-2xl text-slate-500 transition-all duration-300 active:scale-95',
                                                    isActive
                                                        ? 'bg-white text-[#0b62d6] shadow-[0_12px_28px_rgba(15,23,42,0.08)]'
                                                        : 'hover:bg-white/70 hover:text-slate-900'
                                                )}
                                            >
                                                <item.icon className="h-5 w-5" />
                                                {isActive ? (
                                                    <motion.div
                                                        layoutId="sidebar-active"
                                                        className="absolute -left-px h-6 w-1 rounded-r-full bg-[#0b62d6]"
                                                        transition={{ type: 'spring', stiffness: 300, damping: 30 }}
                                                    />
                                                ) : null}
                                            </Link>
                                        </TooltipTrigger>
                                        <TooltipContent
                                            side="right"
                                            sideOffset={12}
                                            className="rounded-xl border-none bg-slate-950 px-3 py-1.5 text-[11px] font-semibold text-white shadow-xl"
                                        >
                                            {item.name}
                                        </TooltipContent>
                                    </Tooltip>
                                )
                            })}
                        </nav>
                    </div>

                    <div className="flex w-full flex-col items-center gap-4">
                        {isDesktop ? (
                            <Tooltip>
                                <TooltipTrigger asChild>
                                    <Button
                                        type="button"
                                        variant="ghost"
                                        size="icon"
                                        onClick={toggleDesktopCollapsed}
                                        className="h-10 w-10 rounded-2xl text-slate-400 hover:bg-white/80 hover:text-slate-900"
                                    >
                                        {expanded ? <PanelLeftClose className="h-4.5 w-4.5" /> : <PanelLeftOpen className="h-4.5 w-4.5" />}
                                    </Button>
                                </TooltipTrigger>
                                <TooltipContent
                                    side="right"
                                    sideOffset={12}
                                    className="rounded-xl border-none bg-slate-950 px-3 py-1.5 text-[11px] font-semibold text-white shadow-xl"
                                >
                                    {expanded ? '收起面板' : '展开面板'}
                                </TooltipContent>
                            </Tooltip>
                        ) : null}

                        <div className="h-px w-8 bg-slate-200" />

                        <Tooltip>
                            <TooltipTrigger asChild>
                                <div className="flex h-10 w-10 items-center justify-center overflow-hidden rounded-2xl bg-white text-slate-700 shadow-sm ring-1 ring-slate-200/70">
                                    <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-blue-50 to-slate-50">
                                        <User className="h-4.5 w-4.5 text-[#0b62d6]" />
                                    </div>
                                </div>
                            </TooltipTrigger>
                            <TooltipContent
                                side="right"
                                sideOffset={12}
                                className="rounded-xl border-none bg-slate-950 px-3 py-1.5 text-[11px] font-semibold text-white shadow-xl"
                            >
                                {user.display_name || user.email}
                            </TooltipContent>
                        </Tooltip>

                        <Tooltip>
                            <TooltipTrigger asChild>
                                <Button
                                    type="button"
                                    variant="ghost"
                                    size="icon"
                                    className="h-10 w-10 rounded-2xl text-slate-400 hover:bg-white/80 hover:text-slate-900"
                                >
                                    <Settings className="h-4.5 w-4.5" />
                                </Button>
                            </TooltipTrigger>
                            <TooltipContent
                                side="right"
                                sideOffset={12}
                                className="rounded-xl border-none bg-slate-950 px-3 py-1.5 text-[11px] font-semibold text-white shadow-xl"
                            >
                                设置
                            </TooltipContent>
                        </Tooltip>

                        <Tooltip>
                            <TooltipTrigger asChild>
                                <Button
                                    type="button"
                                    variant="ghost"
                                    size="icon"
                                    className="h-10 w-10 rounded-2xl text-slate-400 hover:bg-white/80 hover:text-slate-900"
                                >
                                    <HelpCircle className="h-4.5 w-4.5" />
                                </Button>
                            </TooltipTrigger>
                            <TooltipContent
                                side="right"
                                sideOffset={12}
                                className="rounded-xl border-none bg-slate-950 px-3 py-1.5 text-[11px] font-semibold text-white shadow-xl"
                            >
                                帮助
                            </TooltipContent>
                        </Tooltip>

                        <Tooltip>
                            <TooltipTrigger asChild>
                                <Button
                                    type="button"
                                    variant="ghost"
                                    size="icon"
                                    onClick={handleLogout}
                                    className="h-10 w-10 rounded-2xl text-slate-400 hover:bg-red-50 hover:text-red-600"
                                >
                                    <LogOut className="h-4.5 w-4.5" />
                                </Button>
                            </TooltipTrigger>
                            <TooltipContent
                                side="right"
                                sideOffset={12}
                                className="rounded-xl border-none bg-red-600 px-3 py-1.5 text-[11px] font-semibold text-white shadow-xl"
                            >
                                退出登录
                            </TooltipContent>
                        </Tooltip>
                    </div>
                </div>

                {expanded ? (
                    <div className="flex min-w-[248px] flex-1 flex-col overflow-hidden bg-[linear-gradient(180deg,rgba(255,255,255,0.84),rgba(248,250,252,0.72))] backdrop-blur-2xl">
                        <div className="flex h-[76px] items-center justify-between border-b border-slate-200/70 px-5">
                            <div className="space-y-1">
                                <p className="text-[10px] font-semibold uppercase tracking-[0.24em] text-slate-400">
                                    Labor Dispute RAG
                                </p>
                                <p className="text-sm font-semibold text-slate-950">
                                    {pathname.startsWith('/cases')
                                        ? '案件中心'
                                        : pathname.startsWith('/knowledge')
                                          ? '知识库工作区'
                                          : '聊天工作台'}
                                </p>
                            </div>
                            <div className="rounded-full bg-blue-50 px-2.5 py-1 text-[10px] font-semibold uppercase tracking-[0.18em] text-blue-700">
                                Active
                            </div>
                        </div>

                        <div className="flex-1 overflow-y-auto">
                            {extraContent ?? <SidebarFallback pathname={pathname} />}
                        </div>
                    </div>
                ) : null}
            </aside>
        </TooltipProvider>
    )
}
