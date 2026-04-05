import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { FileText, CheckCircle2, Tags, Ban } from 'lucide-react'
import { motion } from 'framer-motion'

interface KBStatsProps {
    docCount: number
    indexedCount: number
    customCategoryCount: number
    uncategorizedCount: number
}

export function KBStats({ 
    docCount, 
    indexedCount, 
    customCategoryCount, 
    uncategorizedCount 
}: KBStatsProps) {
    const stats = [
        { label: '文档总数', value: docCount, icon: FileText, color: 'text-blue-500', bg: 'bg-blue-50' },
        { label: '已完成索引', value: indexedCount, icon: CheckCircle2, color: 'text-emerald-500', bg: 'bg-emerald-50' },
        { label: '自定义类别', value: customCategoryCount, icon: Tags, color: 'text-indigo-500', bg: 'bg-indigo-50' },
        { label: '未分类文档', value: uncategorizedCount, icon: Ban, color: 'text-amber-500', bg: 'bg-amber-50' },
    ]

    return (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {stats.map((stat, idx) => (
                <motion.div
                    key={stat.label}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: idx * 0.1 }}
                >
                    <Card className="border-none shadow-[0_8px_30px_rgb(0,0,0,0.04)] bg-white/50 backdrop-blur-md hover:bg-white transition-colors duration-300">
                        <CardContent className="p-6 flex items-center justify-between">
                            <div className="space-y-1">
                                <p className="text-xs font-semibold text-slate-400 tracking-wider">
                                    {stat.label.toUpperCase()}
                                </p>
                                <h3 className="text-2xl font-bold tracking-tight">{stat.value}</h3>
                            </div>
                            <div className={`p-3 rounded-2xl ${stat.bg} ${stat.color}`}>
                                <stat.icon size={22} strokeWidth={2.5} />
                            </div>
                        </CardContent>
                    </Card>
                </motion.div>
            ))}
        </div>
    )
}
