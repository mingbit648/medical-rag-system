import type { Metadata, Viewport } from 'next'
import './globals.css'
import RootProvider from '@/components/RootProvider'

export const metadata: Metadata = {
    title: '劳动争议法律辅助咨询 RAG 系统',
    description: '面向劳动争议场景的法律辅助咨询 RAG 系统，支持混合检索、引用回溯、案件工作台与咨询纪要导出。仅供学习与辅助检索，不构成正式法律意见。',
    keywords: ['劳动争议', '法律咨询', 'RAG', '混合检索', '法条检索', '引用溯源', '案件工作台', '劳动仲裁', 'BM25', '向量检索', '重排序'],
    metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL || 'http://localhost:3000'),
    icons: {
        icon: [
            { url: '/icon.svg', type: 'image/svg+xml' },
            { url: '/favicon.ico', sizes: 'any' },
        ],
        apple: '/apple-touch-icon.png',
    },
    openGraph: {
        title: '劳动争议法律辅助咨询 RAG 系统',
        description: '面向劳动争议场景的法律辅助咨询系统，提供可追溯引用的智能问答与案件工作台',
        type: 'website',
    },
}

export const viewport: Viewport = {
    width: 'device-width',
    initialScale: 1,
    maximumScale: 1,
    userScalable: false,
}

export default function RootLayout({
    children,
}: {
    children: React.ReactNode
}) {
    return (
        <html lang="zh-CN" suppressHydrationWarning>
            <body className="antialiased font-sans select-none overflow-x-hidden bg-background text-foreground" suppressHydrationWarning>
                <RootProvider>{children}</RootProvider>
            </body>
        </html>
    )
}
