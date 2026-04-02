import type { DocStatusResult } from '@/lib/api/legalRag'

export const ALL_DOCUMENT_CATEGORY = '__all__'
export const UNCATEGORIZED_DOCUMENT_CATEGORY = '__uncategorized__'

export type DocumentCategoryFilter = typeof ALL_DOCUMENT_CATEGORY | typeof UNCATEGORIZED_DOCUMENT_CATEGORY | string

export interface DocumentCategoryOption {
    label: string
    value: DocumentCategoryFilter
}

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
