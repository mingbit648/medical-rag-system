import {
    ALL_DOCUMENT_CATEGORY,
    UNCATEGORIZED_DOCUMENT_CATEGORY,
    buildDocumentCategoryOptions,
    filterDocumentsByCategory,
    getDocumentCategoryLabel,
    normalizeDocumentCategory,
} from '@/lib/knowledge/categories'


describe('knowledge category helpers', () => {
    const docs = [
        { doc_id: 'doc_1', category: '劳动争议' },
        { doc_id: 'doc_2', category: null },
        { doc_id: 'doc_3', category: '合同纠纷' },
        { doc_id: 'doc_4', category: '  劳动争议  ' },
    ]

    test('normalizeDocumentCategory trims and collapses whitespace', () => {
        expect(normalizeDocumentCategory('  劳动   争议  ')).toBe('劳动 争议')
        expect(normalizeDocumentCategory('   ')).toBeNull()
        expect(normalizeDocumentCategory(null)).toBeNull()
    })

    test('buildDocumentCategoryOptions prepends fixed options and deduplicates categories', () => {
        expect(buildDocumentCategoryOptions(docs)).toEqual([
            { label: '全部', value: ALL_DOCUMENT_CATEGORY },
            { label: '未分类', value: UNCATEGORIZED_DOCUMENT_CATEGORY },
            { label: '合同纠纷', value: '合同纠纷' },
            { label: '劳动争议', value: '劳动争议' },
        ])
    })

    test('filterDocumentsByCategory handles all, uncategorized, and explicit categories', () => {
        expect(filterDocumentsByCategory(docs, ALL_DOCUMENT_CATEGORY).map((doc) => doc.doc_id)).toEqual([
            'doc_1',
            'doc_2',
            'doc_3',
            'doc_4',
        ])
        expect(filterDocumentsByCategory(docs, UNCATEGORIZED_DOCUMENT_CATEGORY).map((doc) => doc.doc_id)).toEqual([
            'doc_2',
        ])
        expect(filterDocumentsByCategory(docs, '劳动争议').map((doc) => doc.doc_id)).toEqual(['doc_1', 'doc_4'])
    })

    test('getDocumentCategoryLabel falls back to uncategorized copy', () => {
        expect(getDocumentCategoryLabel('劳动争议')).toBe('劳动争议')
        expect(getDocumentCategoryLabel('   ')).toBe('未分类')
        expect(getDocumentCategoryLabel(undefined)).toBe('未分类')
    })
})
