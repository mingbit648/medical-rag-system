'use client'

import React from 'react'
import { CardContent } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from '@/components/ui/select'
import type { CaseProfile } from '@/lib/api/legalRag'

type MatterType = NonNullable<CaseProfile['matter_type']>

interface WBProfileBasicProps {
    data: Partial<CaseProfile>
    onChange: (data: Partial<CaseProfile>) => void
}

export default function WBProfileBasic({ data, onChange }: WBProfileBasicProps) {
    return (
        <CardContent className="p-0 space-y-4 animate-in fade-in slide-in-from-bottom-2 duration-300">
            <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1.5">
                    <Label className="text-[10px] font-bold text-muted-foreground/60 uppercase tracking-wider ml-1">发生地区</Label>
                    <Input
                        value={data.incident_region || ''}
                        placeholder="如：北京市朝阳区"
                        onChange={(e) => onChange({ ...data, incident_region: e.target.value })}
                        className="h-9 rounded-xl bg-black/5 dark:bg-white/5 border-transparent focus:bg-white dark:focus:bg-white/10 transition-all text-sm font-medium"
                    />
                </div>
                <div className="space-y-1.5">
                    <Label className="text-[10px] font-bold text-muted-foreground/60 uppercase tracking-wider ml-1">发生时间</Label>
                    <Input
                        value={data.incident_time || ''}
                        placeholder="如：2023年10月"
                        onChange={(e) => onChange({ ...data, incident_time: e.target.value })}
                        className="h-9 rounded-xl bg-black/5 dark:bg-white/5 border-transparent focus:bg-white dark:focus:bg-white/10 transition-all text-sm font-medium"
                    />
                </div>
            </div>

            <div className="space-y-1.5">
                <Label className="text-[10px] font-bold text-muted-foreground/60 uppercase tracking-wider ml-1">案例类型</Label>
                <Select
                    value={data.matter_type || ''}
                    onValueChange={(val: MatterType) => onChange({ ...data, matter_type: val })}
                >
                    <SelectTrigger className="h-9 rounded-xl bg-black/5 dark:bg-white/5 border-transparent text-sm font-medium">
                        <SelectValue placeholder="选择纠纷类型" />
                    </SelectTrigger>
                    <SelectContent className="rounded-xl border-none shadow-2xl">
                        <SelectItem value="labor" className="text-sm font-medium">劳动人事争议</SelectItem>
                        <SelectItem value="contract" className="text-sm font-medium">合同纠纷</SelectItem>
                        <SelectItem value="tort" className="text-sm font-medium">侵权纠纷</SelectItem>
                        <SelectItem value="other" className="text-sm font-medium">其他纠纷</SelectItem>
                    </SelectContent>
                </Select>
            </div>

            <div className="space-y-1.5">
                <Label className="text-[10px] font-bold text-muted-foreground/60 uppercase tracking-wider ml-1">核心诉求</Label>
                <Input
                    value={data.claim_goal || ''}
                    placeholder="如：主张未收到的加班费"
                    onChange={(e) => onChange({ ...data, claim_goal: e.target.value })}
                    className="h-9 rounded-xl bg-black/5 dark:bg-white/5 border-transparent focus:bg-white dark:focus:bg-white/10 transition-all text-sm font-medium"
                />
            </div>
        </CardContent>
    )
}
