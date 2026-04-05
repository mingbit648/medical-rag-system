'use client'

import Link from 'next/link'
import { usePathname, useRouter } from 'next/navigation'
import {
    Database,
    LayoutDashboard,
    LogOut,
    MessageSquare,
    PanelLeftClose,
    PanelLeftOpen,
    ShieldCheck,
    User,
    Briefcase,
    Search,
    ChevronDown,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip'
import { useAppSession } from '@/lib/session/AppSessionProvider'
import { SIDEBAR_COLLAPSED_WIDTH, SIDEBAR_EXPANDED_WIDTH, useSidebar } from '@/lib/context/sidebar-context'

import { motion } from 'framer-motion'

const navItems = [
    { name: '智能问答', href: '/chat', icon: MessageSquare },
    { name: '知识库管理', href: '/knowledge', icon: Database },
    { name: '案例中心', href: '/cases', icon: LayoutDashboard },
]

interface SidebarProps {
    mode?: 'desktop' | 'mobile'
}

function getRouteCopy(pathname: string) {
    if (pathname.startsWith('/knowledge')) {
        return {
            kicker: 'Knowledge',
            title: '知识库管理',
            description: '维护知识库、导入文档并完成索引。侧栏保持稳定，不再额外叠出第二层面板。',
        }
    }

    if (pathname.startsWith('/cases')) {
        return {
            kicker: 'Cases',
            title: '案例中心',
            description: '集中查看案件工作台和材料产出。当前版本不在此处新增数据侧栏。',
        }
    }

    return {
        kicker: 'Workspace',
        title: '聊天工作台',
        description: '会话列表和知识库选择器会在这里出现；折叠后只保留导航图标栏。',
    }
}

function SidebarFallback({ pathname }: { pathname: string }) {
    const copy = getRouteCopy(pathname)

    return (
        <div className="flex h-full flex-col gap-8 px-5 py-6">
            <div className="space-y-4">
                <div className="flex items-center gap-2 px-1">
                    <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/10 text-primary">
                        <Briefcase size={18} />
                    </div>
                    <span className="text-[11px] font-black uppercase tracking-[0.2em] text-primary/70">
                        {copy.kicker}
                    </span>
                </div>
                
                <div className="space-y-2 px-1">
                    <h2 className="text-xl font-bold tracking-tight text-foreground">{copy.title}</h2>
                    <p className="text-sm leading-relaxed text-muted-foreground/80 font-medium">
                        {copy.description}
                    </p>
                </div>

                <div className="pt-4">
                    <div className="relative">
                        <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground/50" size={14} />
                        <div className="h-9 w-full rounded-xl bg-black/5 dark:bg-white/5 border border-transparent px-9 flex items-center text-xs text-muted-foreground/60 font-medium">
                            Search {copy.title.toLowerCase()}...
                        </div>
                    </div>
                </div>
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
    const shouldShowTooltip = isDesktop && !expanded
    const desktopStyle = isDesktop
        ? {
              width: sidebarWidth,
              transitionTimingFunction: 'cubic-bezier(0.16, 1, 0.3, 1)',
          }
        : undefined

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
        <TooltipProvider delayDuration={200}>
            <aside
                style={desktopStyle}
                className={cn(
                    'flex h-screen overflow-hidden transition-[width] duration-500 ease-[cubic-bezier(0.2,0.8,0.2,1)]',
                    isDesktop ? 'bg-[#F5F5F7] dark:bg-[#121212] border-r border-[#E5E5E5] dark:border-[#1F1F1F]' : 'w-full'
                )}
            >
                {/* Column 1: Activity Bar (Unified with background) */}
                <div className="flex h-full w-[68px] shrink-0 flex-col items-center justify-between py-5 pb-8 relative z-10 transition-colors">
                    {/* Top: Logo & Nav */}
                    <div className="flex w-full flex-col items-center space-y-8">
                        <Link href="/" className="group transition-transform active:scale-90">
                            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-foreground text-background shadow-lg shadow-black/10 ring-1 ring-white/10 overflow-hidden relative">
                                <div className="absolute inset-0 bg-gradient-to-tr from-white/10 to-transparent opacity-50" />
                                <ShieldCheck size={24} className="relative z-10" />
                            </div>
                        </Link>
                        
                        <nav className="flex w-full flex-col items-center space-y-4">
                            {navItems.map((item) => {
                                const isActive = pathname === item.href || pathname.startsWith(`${item.href}/`)
                                return (
                                    <Tooltip key={item.href}>
                                        <TooltipTrigger asChild>
                                            <Link
                                                href={item.href}
                                                onClick={handleNavigate}
                                                className={cn(
                                                    'group relative flex h-10 w-10 items-center justify-center rounded-[14px] transition-all duration-300 active:scale-90',
                                                    isActive
                                                        ? 'bg-white dark:bg-white/10 text-foreground shadow-md shadow-black/5 ring-1 ring-black/5'
                                                        : 'text-muted-foreground/60 hover:text-foreground hover:bg-white/50 dark:hover:bg-white/5'
                                                )}
                                            >
                                                <item.icon size={20} className={cn("transition-transform group-hover:scale-110", isActive && "scale-110")} />
                                                {isActive && (
                                                    <motion.div 
                                                        layoutId="sidebar-active-indicator"
                                                        className="absolute -left-0 w-1 h-5 bg-primary rounded-r-full"
                                                        transition={{ type: "spring", stiffness: 300, damping: 30 }}
                                                    />
                                                )}
                                            </Link>
                                        </TooltipTrigger>
                                        <TooltipContent side="right" sideOffset={12} className="rounded-xl border-none bg-foreground text-background px-3 py-1.5 text-[11px] font-bold shadow-xl">
                                            {item.name}
                                        </TooltipContent>
                                    </Tooltip>
                                )
                            })}
                        </nav>
                    </div>

                    {/* Bottom: User & Controls */}
                    <div className="flex w-full flex-col items-center space-y-5">
                        {isDesktop && (
                            <Tooltip>
                                <TooltipTrigger asChild>
                                    <Button
                                        type="button"
                                        variant="ghost"
                                        size="icon"
                                        onClick={toggleDesktopCollapsed}
                                        className="h-10 w-10 rounded-xl text-muted-foreground/40 hover:text-foreground transition-all hover:bg-white dark:hover:bg-white/5 active:scale-95"
                                    >
                                        {expanded ? <PanelLeftClose size={18} /> : <PanelLeftOpen size={18} />}
                                    </Button>
                                </TooltipTrigger>
                                <TooltipContent side="right" sideOffset={12} className="rounded-xl border-none bg-foreground text-background px-3 py-1.5 text-[11px] font-bold">
                                    {expanded ? '收起面板' : '展开面板'}
                                </TooltipContent>
                            </Tooltip>
                        )}
                        
                        <div className="h-[1px] w-6 bg-border/40" />

                        <div className="flex flex-col items-center space-y-4">
                            <Tooltip>
                                <TooltipTrigger asChild>
                                    <div className="flex h-10 w-10 items-center justify-center rounded-[14px] bg-white dark:bg-white/5 border border-black/5 shadow-sm text-foreground transition-all hover:shadow-md cursor-pointer active:scale-95 overflow-hidden">
                                        <div className="w-full h-full flex items-center justify-center bg-gradient-to-br from-primary/10 to-primary/5">
                                            <User size={18} className="text-primary" />
                                        </div>
                                    </div>
                                </TooltipTrigger>
                                <TooltipContent side="right" sideOffset={12} className="rounded-xl border-none bg-foreground text-background px-3 py-1.5 text-[11px] font-bold">
                                    {user.display_name || user.email}
                                </TooltipContent>
                            </Tooltip>

                            <Tooltip>
                                <TooltipTrigger asChild>
                                    <Button
                                        type="button"
                                        variant="ghost"
                                        size="icon"
                                        onClick={handleLogout}
                                        className="h-10 w-10 rounded-xl text-muted-foreground/40 hover:text-destructive hover:bg-destructive/5 transition-all active:scale-95"
                                    >
                                        <LogOut size={18} />
                                    </Button>
                                </TooltipTrigger>
                                <TooltipContent side="right" sideOffset={12} className="rounded-xl border-none bg-destructive text-white px-3 py-1.5 text-[11px] font-bold shadow-lg shadow-destructive/20">
                                    退出登录
                                </TooltipContent>
                            </Tooltip>
                        </div>
                    </div>
                </div>

                {/* Column 2: Context Panel (Refined with Header) */}
                {expanded && (
                    <div className="flex flex-1 min-w-[252px] max-w-[252px] flex-col bg-white/40 dark:bg-black/20 backdrop-blur-3xl overflow-hidden border-l border-black/[0.03] dark:border-white/[0.03]">
                        {/* Panel Header */}
                        <div className="h-[72px] shrink-0 flex items-center justify-between px-5 border-b border-black/[0.03] dark:border-white/[0.03]">
                            <div className="flex items-center gap-2.5">
                                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-white shadow-sm">
                                    {pathname.startsWith('/cases') ? <Briefcase size={16} /> : 
                                     pathname.startsWith('/knowledge') ? <Database size={16} /> : 
                                     <MessageSquare size={16} />}
                                </div>
                                <div className="flex flex-col -space-y-0.5">
                                    <span className="text-[10px] font-black uppercase tracking-widest text-muted-foreground/50">Workbench</span>
                                    <span className="text-sm font-bold text-foreground">
                                        {pathname.startsWith('/cases') ? '案件中心' : 
                                         pathname.startsWith('/knowledge') ? '知识分科' : 
                                         '会话列表'}
                                    </span>
                                </div>
                            </div>
                            <ChevronDown size={14} className="text-muted-foreground/40" />
                        </div>

                        <div className="flex-1 overflow-y-auto no-scrollbar">
                            {extraContent ?? <SidebarFallback pathname={pathname} />}
                        </div>
                    </div>
                )}
            </aside>
        </TooltipProvider>
    )
}
