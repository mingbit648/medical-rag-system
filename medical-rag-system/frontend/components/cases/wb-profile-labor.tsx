'use client'

import React from 'react'
import { CardContent } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from '@/components/ui/select'
import type { CaseProfile } from '@/lib/api/legalRag'

interface WBProfileLaborProps {
    data: Partial<CaseProfile>
    onChange: (data: Partial<CaseProfile>) => void
}

export default function WBProfileLabor({ data, onChange }: WBProfileLaborProps) {
    const labor = data.labor || {}

    const updateLabor = (field: string, value: string) => {
        onChange({
            ...data,
            labor: { ...labor, [field]: value }
        })
    }

    return (
        <CardContent className="p-0 space-y-4 animate-in fade-in slide-in-from-bottom-2 duration-300">
            <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1.5">
                    <Label className="text-[10px] font-bold text-muted-foreground/60 uppercase tracking-wider ml-1">劳动状态</Label>
                    <Select
                        value={labor.employment_status || ''}
                        onValueChange={(val) => updateLabor('employment_status', val)}
                    >
                        <SelectTrigger className="h-9 rounded-xl bg-black/5 dark:bg-white/5 border-transparent text-sm font-medium">
                            <SelectValue placeholder="选择状态" />
                        </SelectTrigger>
                        <SelectContent className="rounded-xl border-none shadow-2xl">
                            <SelectItem value="employed" className="text-sm font-medium">在职</SelectItem>
                            <SelectItem value="terminated" className="text-sm font-medium">离职/解除</SelectItem>
                        </SelectContent>
                    </Select>
                </div>
                <div className="space-y-1.5">
                    <Label className="text-[10px] font-bold text-muted-foreground/60 uppercase tracking-wider ml-1">工资状态</Label>
                    <Select
                        value={labor.salary_status || ''}
                        onValueChange={(val) => updateLabor('salary_status', val)}
                    >
                        <SelectTrigger className="h-9 rounded-xl bg-black/5 dark:bg-white/5 border-transparent text-sm font-medium">
                            <SelectValue placeholder="请选择" />
                        </SelectTrigger>
                        <SelectContent className="rounded-xl border-none shadow-2xl">
                            <SelectItem value="fully_paid" className="text-sm font-medium">足额支付</SelectItem>
                            <SelectItem value="underpaid" className="text-sm font-medium">拖欠/欠付</SelectItem>
                        </SelectContent>
                    </Select>
                </div>
            </div>

            <div className="space-y-1.5">
                <Label className="text-[10px] font-bold text-muted-foreground/60 uppercase tracking-wider ml-1">维权阶段</Label>
                <Select
                    value={labor.dispute_stage || ''}
                    onValueChange={(val) => updateLabor('dispute_stage', val)}
                >
                    <SelectTrigger className="h-9 rounded-xl bg-black/5 dark:bg-white/5 border-transparent text-sm font-medium">
                        <SelectValue placeholder="选择当前阶段" />
                    </SelectTrigger>
                    <SelectContent className="rounded-xl border-none shadow-2xl">
                        <SelectItem value="consulting" className="text-sm font-medium">初期咨询</SelectItem>
                        <SelectItem value="mediation" className="text-sm font-medium">劳动调解</SelectItem>
                        <SelectItem value="arbitration" className="text-sm font-medium">劳动仲裁</SelectItem>
                        <SelectItem value="litigation" className="text-sm font-medium">法院起诉</SelectItem>
                    </SelectContent>
                </Select>
            </div>

            <div className="space-y-1.5">
                <Label className="text-[10px] font-bold text-muted-foreground/60 uppercase tracking-wider ml-1">合同签署</Label>
                <Select
                    value={labor.contract_status || ''}
                    onValueChange={(val) => updateLabor('contract_status', val)}
                >
                    <SelectTrigger className="h-9 rounded-xl bg-black/5 dark:bg-white/5 border-transparent text-sm font-medium">
                        <SelectValue placeholder="合同状态" />
                    </SelectTrigger>
                    <SelectContent className="rounded-xl border-none shadow-2xl">
                        <SelectItem value="signed" className="text-sm font-medium">已签署书面合同</SelectItem>
                        <SelectItem value="not_signed" className="text-sm font-medium">未签署书面合同</SelectItem>
                        <SelectItem value="expired" className="text-sm font-medium">合同已过期</SelectItem>
                    </SelectContent>
                </Select>
            </div>
        </CardContent>
    )
}
