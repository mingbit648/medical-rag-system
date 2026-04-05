'use client'

import React, { useCallback, useState } from 'react'
import { Card, CardContent } from '@/components/ui/card'
import { Inbox, FileText, X, AlertCircle } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { motion, AnimatePresence } from 'framer-motion'
import { cn } from '@/lib/utils'

interface UploadZoneProps {
    onUpload: (files: File[]) => void
    disabled?: boolean
    uploading?: boolean
}

export function UploadZone({ onUpload, disabled, uploading }: UploadZoneProps) {
    const [dragActive, setDragActive] = useState(false)
    const [files, setFiles] = useState<File[]>([])

    const handleDrag = useCallback((e: React.DragEvent) => {
        e.preventDefault()
        e.stopPropagation()
        if (e.type === "dragenter" || e.type === "dragover") {
            setDragActive(true)
        } else if (e.type === "dragleave") {
            setDragActive(false)
        }
    }, [])

    const handleDrop = useCallback((e: React.DragEvent) => {
        e.preventDefault()
        e.stopPropagation()
        setDragActive(false)
        if (e.dataTransfer.files && e.dataTransfer.files[0]) {
            const newFiles = Array.from(e.dataTransfer.files)
            setFiles(prev => [...prev, ...newFiles])
        }
    }, [])

    const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files && e.target.files[0]) {
            const newFiles = Array.from(e.target.files)
            setFiles(prev => [...prev, ...newFiles])
        }
    }

    const removeFile = (index: number) => {
        setFiles(prev => prev.filter((_, i) => i !== index))
    }

    const handleStartUpload = () => {
        onUpload(files)
        setFiles([])
    }

    return (
        <Card className={cn(
            "border-2 border-dashed transition-all p-8 relative",
            dragActive ? "border-primary bg-primary/5" : "border-slate-200 bg-white/50",
            disabled && "opacity-60 cursor-not-allowed"
        )}>
            <div 
                onDragEnter={handleDrag}
                onDragLeave={handleDrag}
                onDragOver={handleDrag}
                onDrop={handleDrop}
                className="flex flex-col items-center justify-center text-center space-y-4"
            >
                <div className="w-16 h-16 rounded-3xl bg-slate-100 flex items-center justify-center text-slate-400">
                    <Inbox size={32} />
                </div>
                <div>
                    <p className="text-sm font-semibold text-slate-900 tracking-tight">
                        拖拽文件至此处，或者点击上传
                    </p>
                    <p className="text-xs text-slate-400 mt-1 font-medium">
                        支持 PDF、DOCX、TXT、HTML、Markdown
                    </p>
                </div>
                <input 
                    type="file" 
                    multiple 
                    disabled={disabled}
                    onChange={handleInputChange}
                    className="absolute inset-0 opacity-0 cursor-pointer"
                    accept=".pdf,.doc,.docx,.txt,.html,.htm,.md"
                />
            </div>

            <AnimatePresence>
                {files.length > 0 && (
                    <motion.div 
                        initial={{ opacity: 0, height: 0 }}
                        animate={{ opacity: 1, height: 'auto' }}
                        exit={{ opacity: 0, height: 0 }}
                        className="mt-8 space-y-3 pt-6 border-t border-slate-100"
                    >
                        <div className="flex items-center justify-between px-2">
                            <span className="text-xs font-bold text-slate-500 uppercase tracking-widest">
                                待上传列表 ({files.length})
                            </span>
                            <Button 
                                variant="default" 
                                size="sm" 
                                className="h-8 rounded-lg px-4 font-bold"
                                disabled={uploading}
                                onClick={handleStartUpload}
                            >
                                {uploading ? "正在上传..." : "开始导入索引"}
                            </Button>
                        </div>
                        <div className="space-y-2 max-h-[160px] overflow-y-auto pr-1">
                            {files.map((file, idx) => (
                                <motion.div 
                                    key={idx}
                                    initial={{ x: -10, opacity: 0 }}
                                    animate={{ x: 0, opacity: 1 }}
                                    className="flex items-center justify-between p-3 bg-white border border-slate-100 rounded-xl shadow-sm"
                                >
                                    <div className="flex items-center gap-3">
                                        <FileText size={18} className="text-blue-500" />
                                        <div className="overflow-hidden">
                                            <p className="text-sm font-semibold truncate max-w-[240px] tracking-tight">{file.name}</p>
                                            <p className="text-[10px] text-slate-400 font-bold">{(file.size / 1024).toFixed(1)} KB</p>
                                        </div>
                                    </div>
                                    <Button variant="ghost" size="icon" className="h-8 w-8 hover:bg-slate-100" onClick={() => removeFile(idx)}>
                                        <X size={14} />
                                    </Button>
                                </motion.div>
                            ))}
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>
        </Card>
    )
}
