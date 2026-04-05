'use client'

import React, { useEffect } from 'react'
import {
    Dialog,
    DialogContent,
    DialogDescription,
    DialogFooter,
    DialogHeader,
    DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { LABOR_DOCUMENT_CATEGORY_PRESETS } from '@/lib/knowledge/categories'
import { Badge } from '@/components/ui/badge'

interface KBFormDialogProps {
    open: boolean
    onOpenChange: (open: boolean) => void
    mode: 'create' | 'edit'
    values: { name: string; description: string }
    onValuesChange: (values: { name: string; description: string }) => void
    onSubmit: () => void
    loading?: boolean
}

export function KBFormDialog({
    open,
    onOpenChange,
    mode,
    values,
    onValuesChange,
    onSubmit,
    loading
}: KBFormDialogProps) {
    return (
        <Dialog open={open} onOpenChange={onOpenChange}>
            <DialogContent className="sm:max-w-md rounded-[28px] border-slate-100 shadow-2xl">
                <DialogHeader>
                    <DialogTitle className="text-xl font-bold tracking-tight">
                        {mode === 'create' ? '新建知识库' : '编辑知识库'}
                    </DialogTitle>
                    <DialogDescription className="text-sm font-medium text-slate-500">
                        定义您的知识库名称和描述，方便之后进行内容索引。
                    </DialogDescription>
                </DialogHeader>
                <div className="space-y-4 py-4">
                    <div className="space-y-2">
                        <Label htmlFor="name" className="text-sm font-bold ml-1">知识库名称</Label>
                        <Input 
                            id="name" 
                            placeholder="例如：劳动仲裁案例库" 
                            value={values.name}
                            onChange={(e) => onValuesChange({ ...values, name: e.target.value })}
                            className="h-11 rounded-xl bg-slate-50 border-none focus-visible:ring-primary/20 transition-all font-medium"
                        />
                    </div>
                    <div className="space-y-2">
                        <Label htmlFor="description" className="text-sm font-bold ml-1">详细描述</Label>
                        <Textarea 
                            id="description" 
                            placeholder="描述这个知识库的用途..." 
                            rows={4}
                            value={values.description}
                            onChange={(e) => onValuesChange({ ...values, description: e.target.value })}
                            className="rounded-xl bg-slate-50 border-none focus-visible:ring-primary/20 transition-all font-medium resize-none"
                        />
                    </div>
                </div>
                <DialogFooter className="sm:justify-end gap-2">
                    <Button variant="ghost" onClick={() => onOpenChange(false)} className="h-11 px-6 rounded-xl font-bold">取消</Button>
                    <Button 
                        disabled={loading || !values.name} 
                        onClick={onSubmit}
                        className="h-11 px-8 rounded-xl bg-primary text-white font-bold shadow-lg shadow-primary/20 active:scale-[0.98] transition-all"
                    >
                        {loading ? '正在保存...' : '确认保存'}
                    </Button>
                </DialogFooter>
            </DialogContent>
        </Dialog>
    )
}

interface CategoryDialogProps {
    open: boolean
    onOpenChange: (open: boolean) => void
    docTitle: string
    currentCategory?: string
    onSelect: (category: string) => void
    onSubmit: () => void
    loading?: boolean
}

export function CategoryDialog({
    open,
    onOpenChange,
    docTitle,
    currentCategory,
    onSelect,
    onSubmit,
    loading
}: CategoryDialogProps) {
    const [customCategory, setCustomCategory] = React.useState('')

    return (
        <Dialog open={open} onOpenChange={onOpenChange}>
            <DialogContent className="sm:max-w-md rounded-[28px] border-slate-100 shadow-2xl">
                <DialogHeader>
                    <DialogTitle className="text-xl font-bold tracking-tight">应用文档类别</DialogTitle>
                    <DialogDescription className="text-xs font-bold text-slate-400 uppercase tracking-widest mt-1">
                        正在为: {docTitle} 设置分类
                    </DialogDescription>
                </DialogHeader>
                <div className="space-y-6 py-4">
                    <div className="space-y-3">
                        <Label className="text-xs font-black text-slate-400 uppercase tracking-widest ml-1">推荐预设</Label>
                        <div className="flex flex-wrap gap-2">
                            {LABOR_DOCUMENT_CATEGORY_PRESETS.map((cat) => (
                                <Badge 
                                    key={cat} 
                                    className={`px-3 py-1.5 rounded-full cursor-pointer transition-all border-none ${
                                        currentCategory === cat 
                                            ? "bg-primary text-white shadow-md shadow-primary/20" 
                                            : "bg-slate-100 text-slate-500 hover:bg-slate-200"
                                    }`}
                                    onClick={() => onSelect(cat)}
                                >
                                    {cat}
                                </Badge>
                            ))}
                        </div>
                    </div>

                    <div className="space-y-2">
                        <Label htmlFor="custom" className="text-xs font-black text-slate-400 uppercase tracking-widest ml-1">自定义类别</Label>
                        <div className="flex gap-2">
                            <Input 
                                id="custom" 
                                placeholder="输入新的类别名称..." 
                                value={customCategory}
                                onChange={(e) => setCustomCategory(e.target.value)}
                                className="h-11 rounded-xl bg-slate-50 border-none focus-visible:ring-primary/20 transition-all font-medium"
                            />
                            <Button 
                                variant="outline" 
                                disabled={!customCategory}
                                onClick={() => {
                                    onSelect(customCategory)
                                    setCustomCategory('')
                                }}
                                className="h-11 rounded-xl font-bold border-slate-100 hover:bg-slate-50"
                            >
                                使用
                            </Button>
                        </div>
                    </div>
                </div>
                <DialogFooter className="sm:justify-end gap-2 border-t border-slate-50 pt-6">
                    <Button variant="ghost" onClick={() => onOpenChange(false)} className="h-11 px-6 rounded-xl font-bold">取消</Button>
                    <Button 
                        disabled={loading} 
                        onClick={onSubmit}
                        className="h-11 px-8 rounded-xl bg-primary text-white font-bold shadow-lg shadow-primary/20 active:scale-[0.98] transition-all"
                    >
                        {loading ? '保存中...' : '应用分类'}
                    </Button>
                </DialogFooter>
            </DialogContent>
        </Dialog>
    )
}
