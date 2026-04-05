'use client'

import { Menu } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { useSidebar } from '@/lib/context/sidebar-context'

interface SidebarMobileTriggerProps {
    className?: string
}

export function SidebarMobileTrigger({ className }: SidebarMobileTriggerProps) {
    const { openMobileSidebar } = useSidebar()

    return (
        <Button
            type="button"
            variant="ghost"
            size="icon"
            onClick={openMobileSidebar}
            className={cn(
                'md:hidden h-10 w-10 rounded-xl border-none bg-slate-100 text-slate-700 shadow-none transition-colors hover:bg-slate-200 hover:text-slate-900',
                className
            )}
            aria-label="打开侧边栏"
        >
            <Menu size={18} />
        </Button>
    )
}
