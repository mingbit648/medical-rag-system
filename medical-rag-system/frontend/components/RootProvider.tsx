'use client'

import React, { useEffect } from 'react'
import { AppSessionProvider, useAppSession } from '@/lib/session/AppSessionProvider'
import { Toaster } from '@/components/ui/toaster'
import Sidebar from '@/components/Sidebar'
import { usePathname } from 'next/navigation'
import { Sheet, SheetContent } from '@/components/ui/sheet'
import {
    SidebarProvider,
    SIDEBAR_COLLAPSED_WIDTH,
    SIDEBAR_EXPANDED_WIDTH,
    SIDEBAR_MOBILE_WIDTH,
    useSidebar,
} from '@/lib/context/sidebar-context'
import { useIsMobile } from '@/lib/hooks/useMediaQuery'

function RootLayoutContent({ children }: { children: React.ReactNode }) {
    const pathname = usePathname()
    const { user } = useAppSession()
    const { desktopCollapsed, mobileOpen, setMobileOpen, closeMobileSidebar } = useSidebar()
    const isMobile = useIsMobile()
    const isAuthPage = pathname === '/login' || pathname === '/register'
    
    // 只有在非登录注册页且用户已登录时才显示侧边栏
    const showSidebar = !isAuthPage && !!user
    const sidebarWidth = desktopCollapsed ? SIDEBAR_COLLAPSED_WIDTH : SIDEBAR_EXPANDED_WIDTH

    useEffect(() => {
        closeMobileSidebar()
    }, [closeMobileSidebar, pathname])

    useEffect(() => {
        if (!isMobile) {
            closeMobileSidebar()
        }
    }, [closeMobileSidebar, isMobile])

    return (
        <div className="bg-[#F5F5F7] dark:bg-[#121212] min-h-screen flex overflow-x-hidden selection:bg-primary/20">
            {showSidebar && (
                <div
                    className="hidden md:flex shrink-0 transition-[width] duration-500"
                    style={{
                        width: sidebarWidth,
                        transitionTimingFunction: 'cubic-bezier(0.2,0.8,0.2,1)',
                    }}
                />
            )}
            {showSidebar && (
                <div className="hidden md:block fixed left-0 top-0 h-screen z-40">
                    <Sidebar mode="desktop" />
                </div>
            )}
            {showSidebar && (
                <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
                    <SheetContent
                        side="left"
                        className="w-[min(86vw,360px)] max-w-none border-r border-[#E5E5E5] bg-[#F5F5F7] p-0 shadow-2xl"
                        style={{ width: `min(86vw, ${SIDEBAR_MOBILE_WIDTH}px)` }}
                    >
                        <Sidebar mode="mobile" />
                    </SheetContent>
                </Sheet>
            )}
            <main className={`flex-1 min-h-screen min-w-0 relative${!showSidebar ? ' w-full' : ''}`}>
                {children}
            </main>
        </div>
    )
}

export default function RootProvider({
    children,
}: {
    children: React.ReactNode
}) {
    return (
        <AppSessionProvider>
            <SidebarProvider>
                <RootLayoutContent>{children}</RootLayoutContent>
            </SidebarProvider>
            <Toaster />
        </AppSessionProvider>
    )
}
