'use client'

import React, {
    createContext,
    useCallback,
    useContext,
    useEffect,
    useMemo,
    useState,
    type ReactNode,
} from 'react'

export const SIDEBAR_COLLAPSED_WIDTH = 68
export const SIDEBAR_EXPANDED_WIDTH = 320
export const SIDEBAR_MOBILE_WIDTH = 320

const DESKTOP_SIDEBAR_STORAGE_KEY = 'legal-rag.sidebar.collapsed'

interface SidebarContextType {
    extraContent: ReactNode | null
    setExtraContent: (content: ReactNode | null) => void
    desktopCollapsed: boolean
    setDesktopCollapsed: (collapsed: boolean) => void
    toggleDesktopCollapsed: () => void
    mobileOpen: boolean
    setMobileOpen: (open: boolean) => void
    openMobileSidebar: () => void
    closeMobileSidebar: () => void
}

const SidebarContext = createContext<SidebarContextType | undefined>(undefined)

export function SidebarProvider({ children }: { children: ReactNode }) {
    const [extraContent, setExtraContent] = useState<ReactNode | null>(null)
    const [desktopCollapsed, setDesktopCollapsed] = useState(false)
    const [mobileOpen, setMobileOpen] = useState(false)
    const [preferenceLoaded, setPreferenceLoaded] = useState(false)

    useEffect(() => {
        if (typeof window === 'undefined') return

        const storedValue = window.localStorage.getItem(DESKTOP_SIDEBAR_STORAGE_KEY)
        if (storedValue !== null) {
            setDesktopCollapsed(storedValue === 'true')
        }
        setPreferenceLoaded(true)
    }, [])

    useEffect(() => {
        if (!preferenceLoaded || typeof window === 'undefined') return
        window.localStorage.setItem(DESKTOP_SIDEBAR_STORAGE_KEY, String(desktopCollapsed))
    }, [desktopCollapsed, preferenceLoaded])

    const handleSetExtraContent = useCallback((content: ReactNode | null) => {
        setExtraContent(content)
    }, [])

    const handleSetDesktopCollapsed = useCallback((collapsed: boolean) => {
        setDesktopCollapsed(collapsed)
    }, [])

    const toggleDesktopCollapsed = useCallback(() => {
        setDesktopCollapsed((current) => !current)
    }, [])

    const handleSetMobileOpen = useCallback((open: boolean) => {
        setMobileOpen(open)
    }, [])

    const openMobileSidebar = useCallback(() => {
        setMobileOpen(true)
    }, [])

    const closeMobileSidebar = useCallback(() => {
        setMobileOpen(false)
    }, [])

    const value = useMemo(
        () => ({
            extraContent,
            setExtraContent: handleSetExtraContent,
            desktopCollapsed,
            setDesktopCollapsed: handleSetDesktopCollapsed,
            toggleDesktopCollapsed,
            mobileOpen,
            setMobileOpen: handleSetMobileOpen,
            openMobileSidebar,
            closeMobileSidebar,
        }),
        [
            closeMobileSidebar,
            desktopCollapsed,
            extraContent,
            handleSetDesktopCollapsed,
            handleSetExtraContent,
            handleSetMobileOpen,
            mobileOpen,
            openMobileSidebar,
            toggleDesktopCollapsed,
        ]
    )

    return <SidebarContext.Provider value={value}>{children}</SidebarContext.Provider>
}

export function useSidebar() {
    const context = useContext(SidebarContext)
    if (context === undefined) {
        throw new Error('useSidebar must be used within a SidebarProvider')
    }
    return context
}
