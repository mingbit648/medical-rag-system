'use client'

import type { CaseArtifactDetail } from '@/lib/api/legalRag'

export type ArtifactExportFormat = 'txt' | 'html' | 'docx' | 'pdf'

function sanitizeFilename(name: string) {
    const cleaned = (name || '案件产物').replace(/[\\/:*?"<>|]+/g, '_').trim()
    return cleaned || '案件产物'
}

function downloadBlob(blob: Blob, filename: string) {
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
}

export function buildArtifactFilename(title: string, format: ArtifactExportFormat) {
    return `${sanitizeFilename(title)}.${format}`
}

export async function exportCaseArtifact(artifact: CaseArtifactDetail, format: ArtifactExportFormat): Promise<void> {
    const title = artifact.title || artifact.content?.title || '案件产物'
    const sections = artifact.content?.sections || []
    const plainText =
        artifact.content?.plain_text ||
        [title, ...sections.flatMap((section) => ['', section.title || '未命名章节', section.body || '待补充'])].join('\n')
    const html =
        artifact.content?.html ||
        `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8" /><title>${title}</title></head><body><h1>${title}</h1>${sections
            .map((section) => `<h2>${section.title || '未命名章节'}</h2><p>${(section.body || '待补充').replace(/\n/g, '<br />')}</p>`)
            .join('')}</body></html>`

    if (format === 'txt') {
        downloadBlob(new Blob([plainText], { type: 'text/plain;charset=utf-8' }), buildArtifactFilename(title, format))
        return
    }

    if (format === 'html') {
        downloadBlob(new Blob([html], { type: 'text/html;charset=utf-8' }), buildArtifactFilename(title, format))
        return
    }

    if (format === 'docx') {
        const { Document, HeadingLevel, Packer, Paragraph } = await import('docx')
        const children = [
            new Paragraph({ text: title, heading: HeadingLevel.TITLE }),
            ...sections.flatMap((section) => {
                const bodyLines = (section.body || '待补充').split('\n')
                return [
                    new Paragraph({ text: section.title || '未命名章节', heading: HeadingLevel.HEADING_1 }),
                    ...bodyLines.map((line) => new Paragraph({ text: line || '' })),
                ]
            }),
        ]
        const document = new Document({
            sections: [{ children }],
        })
        const blob = await Packer.toBlob(document)
        downloadBlob(blob, buildArtifactFilename(title, format))
        return
    }

    const html2pdfModule = await import('html2pdf.js')
    const html2pdf = (html2pdfModule as any).default || (html2pdfModule as any)
    const container = document.createElement('div')
    container.style.position = 'fixed'
    container.style.left = '-9999px'
    container.style.top = '0'
    container.style.width = '794px'
    container.innerHTML = html
    document.body.appendChild(container)
    try {
        await html2pdf()
            .from(container)
            .set({
                margin: 18,
                filename: buildArtifactFilename(title, format),
                html2canvas: { scale: 2, useCORS: true },
                jsPDF: { unit: 'pt', format: 'a4', orientation: 'portrait' },
                pagebreak: { mode: ['css', 'legacy'] },
            })
            .save()
    } finally {
        document.body.removeChild(container)
    }
}
