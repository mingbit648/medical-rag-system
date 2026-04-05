'use client'

import { Loader2 } from 'lucide-react'
import { useRouter } from 'next/navigation'
import { useEffect } from 'react'
import { useAppSession } from '@/lib/session/AppSessionProvider'

export default function HomePage() {
    const router = useRouter()
    const { loading, user } = useAppSession()

    useEffect(() => {
        if (loading) return
        router.replace(user ? '/chat' : '/login')
    }, [loading, router, user])

    return (
        <main style={{ minHeight: '100vh', display: 'grid', placeItems: 'center' }}>
            <Loader2 className="w-10 h-10 animate-spin text-primary" />
        </main>
    )
}
