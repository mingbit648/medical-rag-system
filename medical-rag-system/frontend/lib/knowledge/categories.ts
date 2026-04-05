import type { DocStatusResult } from '@/lib/api/legalRag'

export const ALL_DOCUMENT_CATEGORY = '__all__'
export const UNCATEGORIZED_DOCUMENT_CATEGORY = '__uncategorized__'

export type DocumentCategoryFilter = typeof ALL_DOCUMENT_CATEGORY | typeof UNCATEGORIZED_DOCUMENT_CATEGORY | string

export interface DocumentCategoryOption {
    label: string
    value: DocumentCategoryFilter
}

export const LABOR_DOCUMENT_CATEGORY_PRESETS = [
    '法条',
    '司法解释',
    '指导意见',
    '裁判规则',
    '仲裁流程',
    '文书模板',
    '企业制度',
    '证据样本',
] as const

export const LABOR_DOCUMENT_CATEGORY_SCENARIOS = [
    { scenario: '未签劳动合同', categories: ['法条', '司法解释', '裁判规则'] },
    { scenario: '被辞退/经济补偿', categories: ['法条', '司法解释', '裁判规则'] },
    { scenario: '拖欠工资', categories: ['法条', '指导意见', '裁判规则'] },
    { scenario: '劳动仲裁流程', categories: ['仲裁流程', '文书模板'] },
    { scenario: '咨询纪要/文书模板', categories: ['文书模板', '证据样本'] },
] as const

export function normalizeDocumentCategory(category?: string | null): string | null {
    if (typeof category !== 'string') return null
    const normalized = category.trim().replace(/\s+/g, ' ')
    return normalized || null
}

export function getDocumentCategoryLabel(category?: string | null): string {
    return normalizeDocumentCategory(category) || '未分类'
}

export function buildDocumentCategoryOptions(
    docs: Pick<DocStatusResult, 'category'>[]
): DocumentCategoryOption[] {
    const categories = Array.from(
        new Set(
            docs
                .map((doc) => normalizeDocumentCategory(doc.category))
                .filter((category): category is string => Boolean(category))
        )
    ).sort((left, right) => left.localeCompare(right, 'zh-CN'))

    const options: DocumentCategoryOption[] = [
        { label: '全部', value: ALL_DOCUMENT_CATEGORY },
        { label: '未分类', value: UNCATEGORIZED_DOCUMENT_CATEGORY },
    ]

    return options.concat(categories.map((category) => ({ label: category, value: category })))
}

export function buildCategoryDraftOptions(
    docs: Pick<DocStatusResult, 'category'>[],
    search?: string
): Array<{ label: string; value: string }> {
    const existingCategories = docs
        .map((doc) => normalizeDocumentCategory(doc.category))
        .filter((category): category is string => Boolean(category))

    const normalizedSearch = normalizeDocumentCategory(search)
    const merged = Array.from(new Set([...LABOR_DOCUMENT_CATEGORY_PRESETS, ...existingCategories])).sort((left, right) =>
        left.localeCompare(right, 'zh-CN')
    )

    const options = merged.map((category) => ({ label: category, value: category }))
    if (normalizedSearch && !merged.includes(normalizedSearch)) {
        return [{ label: `新建类别：${normalizedSearch}`, value: normalizedSearch }, ...options]
    }
    return options
}

export function filterDocumentsByCategory<T extends Pick<DocStatusResult, 'category'>>(
    docs: T[],
    categoryFilter: DocumentCategoryFilter
): T[] {
    if (categoryFilter === ALL_DOCUMENT_CATEGORY) {
        return docs
    }

    if (categoryFilter === UNCATEGORIZED_DOCUMENT_CATEGORY) {
        return docs.filter((doc) => !normalizeDocumentCategory(doc.category))
    }

    const normalizedFilter = normalizeDocumentCategory(categoryFilter)
    if (!normalizedFilter) {
        return docs
    }
    return docs.filter((doc) => normalizeDocumentCategory(doc.category) === normalizedFilter)
}
