import { apiClient } from './client'

export interface ApiEnvelope<T> {
    code: number
    message: string
    data: T
    trace_id: string
}

export interface AuthUser {
    user_id: string
    email: string
    display_name?: string | null
    role: 'admin' | 'user' | string
    status: 'active' | 'disabled' | string
    default_kb_id?: string | null
    created_at?: string
    updated_at?: string
}

export interface AuthResponse {
    user: AuthUser
    default_kb_id?: string | null
}

export interface SystemRuntimeProfile {
    name: 'demo' | 'ml' | string
    label: string
    configured_embedding_provider: string
    configured_embedding_model: string
    configured_rerank_provider: string
    configured_rerank_model: string
    auth_cookie_secure?: boolean
    auth_cookie_secure_mode?: string
}

export interface SystemHealthResponse {
    status: string
    app: string
    version: string
    mode: string
    runtime_profile?: SystemRuntimeProfile
    embedding_runtime?: Record<string, any>
}

export interface KnowledgeBaseSummary {
    kb_id: string
    name: string
    description?: string | null
    status: 'active' | 'disabled' | string
    visibility: 'private' | 'system' | string
    access_level: 'read' | 'write' | string
    owner_user_id?: string | null
    is_default: boolean
    document_count: number
    created_at?: string
    updated_at?: string
}

export interface DocImportResult {
    doc_id: string
    title: string
    doc_type: string
    status: string
    overwritten?: boolean
}

export interface DocIndexResult {
    job_id: string
    doc_id: string
    kb_id: string
    status: string
    parse_status: string
}

export interface DocLatestJob {
    job_id: string
    status: string
    attempts: number
    error_message?: string | null
    updated_at?: string
}

export interface DocStatusResult {
    doc_id: string
    kb_id: string
    title: string
    doc_type: string
    parse_status: string
    chunks: number
    created_at: string
    category?: string | null
    original_file_name?: string | null
    latest_job?: DocLatestJob
}

export interface DuplicateDocumentInfo {
    doc_id: string
    title: string
    doc_type: string
    parse_status: string
    chunks: number
    created_at: string
    original_file_name?: string | null
}

export interface ImportDocumentOptions {
    kbId?: string
    sourceUrl?: string
    docType?: string
    overwriteDocId?: string
}

export interface BatchImportProgress {
    total: number
    currentIndex: number
    fileName: string
    stage: 'awaiting_confirmation' | 'uploading' | 'indexing'
}

export interface BatchImportItemResult {
    fileName: string
    success: boolean
    doc_id?: string
    title?: string
    doc_type?: string
    status?: string
    skipped?: boolean
    overwritten?: boolean
    existingDocTitle?: string
    error?: string
    latestJob?: DocLatestJob
}

export interface BatchImportResult {
    items: BatchImportItemResult[]
    total: number
    successCount: number
    failureCount: number
    skippedCount: number
}

export interface DocumentDetailChunk {
    chunk_id: string
    chunk_index: number
    chunk_text: string
    start_pos?: number | null
    end_pos?: number | null
    section?: string | null
    article_no?: string | null
    page_start?: number | null
    page_end?: number | null
    locator_json?: Record<string, any> | null
}

export interface DocumentDetail {
    doc_id: string
    kb_id: string
    title: string
    doc_type: string
    parse_status: string
    chunks: number
    created_at: string
    category?: string | null
    original_file_name?: string | null
    viewer_mode?: string | null
    download_url?: string | null
    text: string
    chunk_items: DocumentDetailChunk[]
}

export interface CitationItem {
    citation_id: string
    chunk_id: string
    doc_id: string
    source: {
        title: string
        url_or_file: string
    }
    location: {
        page?: number | null
        section?: string | null
        article_no?: string | null
    }
    snippet: string
    scores: {
        bm25: number
        vector: number
        rrf: number
        rerank: number
    }
}

export type CaseProfileCompleteness = 'empty' | 'partial' | 'ready'
export type CaseProfileFieldKey =
    | 'matter_type'
    | 'incident_time'
    | 'incident_region'
    | 'user_role'
    | 'claim_goal'
    | 'facts_summary'
    | 'labor.employment_status'
    | 'labor.contract_status'
    | 'labor.salary_status'
    | 'labor.dispute_stage'
    | 'labor.employment_start_date'
    | 'labor.termination_date'
    | 'labor.avg_month_salary'
    | 'labor.termination_reason'
    | 'labor.social_insurance_status'
    | 'labor.wage_arrears_status'
    | 'labor.wage_arrears_amount_or_months'
    | 'labor.overtime_dispute'

export interface CaseProfileLabor {
    employment_status?: 'dismissed' | 'resigned' | 'employed' | null
    contract_status?: 'unsigned' | 'signed' | 'unknown' | null
    salary_status?: 'owed' | 'normal' | 'unknown' | null
    dispute_stage?: 'negotiation' | 'complaint' | 'arbitration' | 'litigation' | 'unknown' | null
    employment_start_date?: string | null
    termination_date?: string | null
    avg_month_salary?: string | null
    termination_reason?: string | null
    social_insurance_status?: 'paid' | 'unpaid' | 'partial' | 'unknown' | null
    wage_arrears_status?: 'owed' | 'none' | 'unknown' | null
    wage_arrears_amount_or_months?: string | null
    overtime_dispute?: 'yes' | 'no' | 'unknown' | null
}

export interface CaseProfile {
    version: number
    matter_type?: 'labor' | 'contract' | 'loan' | 'marriage' | 'tort' | 'other' | null
    incident_time?: string | null
    incident_region?: string | null
    user_role?: string | null
    claim_goal?: string | null
    facts_summary?: string | null
    labor: CaseProfileLabor
    completeness: CaseProfileCompleteness
    missing_fields: CaseProfileFieldKey[]
    last_updated_at?: string | null
    field_sources?: Partial<Record<CaseProfileFieldKey, 'user_edit' | 'query_extract'>>
}

export interface CaseProfilePatch {
    matter_type?: CaseProfile['matter_type']
    incident_time?: string | null
    incident_region?: string | null
    user_role?: string | null
    claim_goal?: string | null
    facts_summary?: string | null
    labor?: Partial<CaseProfileLabor>
}

export type ChatIntent = 'smalltalk' | 'legal_query' | 'clarify'
export type ChatResponseMode = 'smalltalk' | 'legal_with_evidence' | 'legal_without_evidence' | 'clarify'
export type WorkflowStage =
    | 'intake'
    | 'clarify'
    | 'issue_identification'
    | 'compensation_estimate'
    | 'evidence_checklist'
    | 'action_plan'
    | 'summary'

export interface CompensationSummaryItem {
    title: string
    amount?: number | null
    formula?: string | null
    detail?: string | null
}

export interface CompensationSummary {
    currency: 'CNY' | string
    items: CompensationSummaryItem[]
    total_amount?: number | null
    caution?: string | null
}

export interface EvidenceChecklistItem {
    title: string
    detail: string
}

export interface ActionPlanStep {
    title: string
    detail: string
}

export type ClaimItemStatus = 'ready' | 'needs_info' | string
export type EvidenceMatrixStatus = 'missing' | 'ready' | 'weak' | 'not_applicable'
export type ArtifactType = 'consultation_memo' | 'evidence_directory' | 'arbitration_application'

export interface ClaimItem {
    claim_type: string
    title: string
    status: ClaimItemStatus
    blocking_fields?: CaseProfileFieldKey[]
    estimated_amount?: number | null
    formula?: string | null
    reasoning?: string | null
    note?: string | null
    sort_order?: number
}

export interface EvidenceMatrixItem {
    evidence_item_id: string
    issue_code?: string | null
    title: string
    purpose?: string | null
    status: EvidenceMatrixStatus
    priority?: string | null
    source_hint?: string | null
    note?: string | null
    sort_order?: number
    created_at?: string
    updated_at?: string
}

export interface CaseArtifactSection {
    id?: string | null
    title: string
    body: string
}

export interface CaseArtifactContent {
    artifact_type: ArtifactType
    title: string
    sections: CaseArtifactSection[]
    plain_text?: string
    html?: string
}

export interface CaseArtifactSummary {
    artifact_id: string
    artifact_type: ArtifactType
    artifact_type_label?: string
    title: string
    status: 'generated' | 'edited' | string
    version: number
    source_artifact_id?: string | null
    preview?: string | null
    created_at?: string
    updated_at?: string
}

export interface CaseArtifactDetail {
    artifact_id: string
    artifact_type: ArtifactType
    title: string
    status: 'generated' | 'edited' | string
    version: number
    source_artifact_id?: string | null
    content: CaseArtifactContent
    created_at?: string
    updated_at?: string
}

export interface CaseWorkbenchSummary {
    case_title?: string | null
    claimant_name?: string | null
    respondent_name?: string | null
    notes?: string | null
}

export interface CaseWorkbenchWorkflow {
    workflow_stage?: WorkflowStage
    identified_issue_codes?: string[]
    identified_issues?: string[]
    can_estimate_compensation?: boolean
    claim_items?: ClaimItem[]
    evidence_requirements?: EvidenceMatrixItem[]
    compensation_summary?: CompensationSummary | null
    evidence_checklist?: EvidenceChecklistItem[]
    action_plan?: ActionPlanStep[]
    consultation_summary?: string | null
    missing_case_fields?: CaseProfileFieldKey[]
    follow_up_fields?: CaseProfileFieldKey[]
    blocking_missing_fields?: CaseProfileFieldKey[]
}

export interface CaseWorkbenchRecord {
    case_id: string
    session_id: string
    user_id: string
    kb_id: string
    case_profile: CaseProfile
    workflow: CaseWorkbenchWorkflow
    summary: CaseWorkbenchSummary
    created_at?: string
    updated_at?: string
}

export interface CaseWorkbenchData {
    case_record: CaseWorkbenchRecord
    claim_items: ClaimItem[]
    evidence_items: EvidenceMatrixItem[]
    artifacts: CaseArtifactSummary[]
}

export interface ChatMessageMeta {
    debug?: Record<string, any>
    citations_count?: number
    intent?: ChatIntent
    response_mode?: ChatResponseMode
    evidence_count?: number
    workflow_stage?: WorkflowStage
    identified_issues?: string[]
    can_estimate_compensation?: boolean
    claim_items?: ClaimItem[]
    evidence_requirements?: EvidenceMatrixItem[]
    compensation_summary?: CompensationSummary | null
    evidence_checklist?: EvidenceChecklistItem[]
    action_plan?: ActionPlanStep[]
    consultation_summary?: string | null
    [key: string]: any
}

export interface ChatSessionSummary {
    session_id: string
    kb_id: string
    kb_name?: string | null
    title: string
    status: 'active' | 'archived' | 'deleted' | string
    preview: string
    message_count: number
    created_at: string
    updated_at: string
    last_active_at: string
    active_summary_id?: string | null
    case_profile_completeness?: CaseProfileCompleteness
    case_profile?: CaseProfile | null
}

export interface ChatHistoryMessage {
    msg_id: string
    message_id?: string
    session_id: string
    session_seq?: number
    request_id?: string
    role: 'user' | 'assistant' | 'system' | string
    content: string
    status?: 'streaming' | 'completed' | 'error' | string
    message_type?: string
    created_at: string
    updated_at?: string
    completed_at?: string | null
    citations?: CitationItem[]
    meta_json?: ChatMessageMeta
}

export interface ChatCompletionData {
    session_id: string
    answer_md: string
    citations: CitationItem[]
    user_message_id?: string
    assistant_message_id?: string
    intent?: ChatIntent
    response_mode?: ChatResponseMode
    evidence_count?: number
    case_profile?: CaseProfile | null
    case_profile_completeness?: CaseProfileCompleteness
    missing_case_fields?: CaseProfileFieldKey[]
    follow_up_fields?: CaseProfileFieldKey[]
    workflow_stage?: WorkflowStage
    identified_issues?: string[]
    can_estimate_compensation?: boolean
    claim_items?: ClaimItem[]
    evidence_requirements?: EvidenceMatrixItem[]
    compensation_summary?: CompensationSummary | null
    evidence_checklist?: EvidenceChecklistItem[]
    action_plan?: ActionPlanStep[]
    consultation_summary?: string | null
    session?: ChatSessionSummary
    case_workbench?: CaseWorkbenchData | null
}

export interface ChatSessionDetail {
    session: ChatSessionSummary
    messages: ChatHistoryMessage[]
    case_profile?: CaseProfile | null
    case_workbench?: CaseWorkbenchData | null
    active_summary?: {
        snapshot_id: string
        from_seq: number
        to_seq: number
        summary_text: string
        meta_json?: Record<string, any>
    } | null
}

export interface ChatCompletionRequest {
    session_id?: string
    kb_id?: string
    request_id?: string
    query: string
    topn?: {
        bm25: number
        vector: number
    }
    fusion?: {
        method: string
        k: number
    }
    rerank?: {
        topk: number
        topm: number
    }
    llm?: {
        provider: string
        model: string
        temperature: number
        base_url?: string
        api_key?: string
    }
}

export interface CitationViewData {
    doc_id: string
    doc_type: string
    context_text: string
    highlight: {
        method: 'offset' | 'whole_chunk'
        start?: number
        end?: number
        chunk_text?: string
        reason?: string
    }
    fallback: any
}

export interface CitationOpenTarget {
    doc_id: string
    title: string
    doc_type: string
    target_kind: 'pdf' | 'text_viewer'
    url: string
    page?: number | null
    segment_label?: string | null
    download_url?: string | null
    viewer_ready: boolean
}

export interface DocumentViewerContent {
    doc_id: string
    title: string
    doc_type: string
    viewer_mode: string
    download_url: string
    text: string
    highlight: {
        start: number
        end: number
    }
    citation_meta: {
        section?: string | null
        article_no?: string | null
        snippet: string
    }
}

export interface StreamHandlers {
    onToken?: (token: string) => void
    onMetadata?: (payload: {
        session_id: string
        user_message_id?: string
        assistant_message_id?: string
        citations: CitationItem[]
        intent?: ChatIntent
        response_mode?: ChatResponseMode
        evidence_count?: number
        case_profile?: CaseProfile | null
        case_profile_completeness?: CaseProfileCompleteness
        missing_case_fields?: CaseProfileFieldKey[]
        follow_up_fields?: CaseProfileFieldKey[]
        workflow_stage?: WorkflowStage
        identified_issues?: string[]
        can_estimate_compensation?: boolean
        claim_items?: ClaimItem[]
        evidence_requirements?: EvidenceMatrixItem[]
        compensation_summary?: CompensationSummary | null
        evidence_checklist?: EvidenceChecklistItem[]
        action_plan?: ActionPlanStep[]
        consultation_summary?: string | null
        session?: ChatSessionSummary
        case_workbench?: CaseWorkbenchData | null
    }) => void
    onDone?: (payload: {
        session_id: string
        user_message_id?: string
        assistant_message_id?: string
        citations: CitationItem[]
        intent?: ChatIntent
        response_mode?: ChatResponseMode
        evidence_count?: number
        case_profile?: CaseProfile | null
        case_profile_completeness?: CaseProfileCompleteness
        missing_case_fields?: CaseProfileFieldKey[]
        follow_up_fields?: CaseProfileFieldKey[]
        workflow_stage?: WorkflowStage
        identified_issues?: string[]
        can_estimate_compensation?: boolean
        claim_items?: ClaimItem[]
        evidence_requirements?: EvidenceMatrixItem[]
        compensation_summary?: CompensationSummary | null
        evidence_checklist?: EvidenceChecklistItem[]
        action_plan?: ActionPlanStep[]
        consultation_summary?: string | null
        session?: ChatSessionSummary
        case_workbench?: CaseWorkbenchData | null
        trace_id: string
    }) => void
    onError?: (message: string) => void
}

export interface ExperimentCaseInput {
    query: string
    relevant_chunk_ids?: string[]
    relevant_doc_ids?: string[]
    expected_categories?: string[]
    expected_workflow_stage?: WorkflowStage
    expected_issue_codes?: string[]
    expected_can_estimate_compensation?: boolean
}

export interface ExperimentRunResult {
    run_id: string
    mode: string
    metrics: {
        baseline: {
            'recall@5': number
            mrr: number
        }
        improved: {
            'recall@5': number
            mrr: number
        }
        total_cases: number
        cases: Array<Record<string, any>>
    }
}

function unwrap<T>(envelope: ApiEnvelope<T>): T {
    if (envelope.code !== 0) {
        throw new Error(envelope.message || '请求失败')
    }
    return envelope.data
}

function withDefaults(request: ChatCompletionRequest): ChatCompletionRequest {
    return {
        ...request,
        topn: request.topn || { bm25: 50, vector: 50 },
        fusion: request.fusion || { method: 'rrf', k: 60 },
        rerank: request.rerank || { topk: 30, topm: 8 },
        llm: request.llm || { provider: 'deepseek', model: 'deepseek-chat', temperature: 0.2 },
    }
}

async function buildMultipartError(error: any): Promise<Error> {
    return error instanceof Error ? error : new Error('文档导入失败')
}

async function consumeEventStream(response: Response, handlers: StreamHandlers = {}): Promise<void> {
    if (!response.ok || !response.body) {
        const text = await response.text()
        throw new Error(text || '流式请求失败')
    }

    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
        const { value, done } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })

        const events = buffer.split('\n\n')
        buffer = events.pop() || ''

        for (const block of events) {
            const lines = block.split('\n')
            const eventLine = lines.find((line) => line.startsWith('event:'))
            const dataLine = lines.find((line) => line.startsWith('data:'))
            if (!eventLine || !dataLine) continue

            const event = eventLine.replace('event:', '').trim()
            const data = dataLine.replace('data:', '').trim()

            if (event === 'metadata') {
                handlers.onMetadata?.(JSON.parse(data))
            } else if (event === 'token') {
                try {
                    handlers.onToken?.(JSON.parse(data))
                } catch {
                    handlers.onToken?.(data)
                }
            } else if (event === 'done') {
                handlers.onDone?.(JSON.parse(data))
            } else if (event === 'error') {
                try {
                    const payload = JSON.parse(data)
                    handlers.onError?.(payload.message || 'stream error')
                } catch {
                    handlers.onError?.(data || 'stream error')
                }
            }
        }
    }
}

export async function getCurrentUser(): Promise<AuthResponse> {
    const envelope = await apiClient.get<ApiEnvelope<AuthResponse>>('/api/v1/auth/me')
    return unwrap(envelope)
}

export async function getSystemHealth(): Promise<SystemHealthResponse> {
    const response = await fetch(`${apiClient.getBaseUrl()}/health`, { credentials: 'include' })
    if (!response.ok) {
        throw new Error('加载系统状态失败')
    }
    return response.json()
}

export async function login(payload: { email: string; password: string }): Promise<AuthResponse> {
    const envelope = await apiClient.post<ApiEnvelope<AuthResponse>>('/api/v1/auth/login', payload)
    return unwrap(envelope)
}

export async function register(payload: { email: string; password: string; display_name?: string }): Promise<AuthResponse> {
    const envelope = await apiClient.post<ApiEnvelope<AuthResponse>>('/api/v1/auth/register', payload)
    return unwrap(envelope)
}

export async function logout(): Promise<void> {
    await apiClient.post<ApiEnvelope<{ success: boolean }>>('/api/v1/auth/logout')
}

export async function listKnowledgeBases(): Promise<{ items: KnowledgeBaseSummary[] }> {
    const envelope = await apiClient.get<ApiEnvelope<{ items: KnowledgeBaseSummary[] }>>('/api/v1/knowledge-bases')
    return unwrap(envelope)
}

export async function createKnowledgeBase(payload: { name: string; description?: string }): Promise<KnowledgeBaseSummary> {
    const envelope = await apiClient.post<ApiEnvelope<KnowledgeBaseSummary>>('/api/v1/knowledge-bases', payload)
    return unwrap(envelope)
}

export async function updateKnowledgeBase(
    kbId: string,
    payload: { name?: string; description?: string; status?: 'active' | 'disabled' }
): Promise<KnowledgeBaseSummary> {
    const envelope = await apiClient.patch<ApiEnvelope<KnowledgeBaseSummary>>(`/api/v1/knowledge-bases/${kbId}`, payload)
    return unwrap(envelope)
}

export async function deleteKnowledgeBase(kbId: string): Promise<{ kb_id: string; deleted: boolean }> {
    const envelope = await apiClient.delete<ApiEnvelope<{ kb_id: string; deleted: boolean }>>(`/api/v1/knowledge-bases/${kbId}`)
    return unwrap(envelope)
}

export async function importDocument(file: File, options: ImportDocumentOptions = {}): Promise<DocImportResult> {
    const formData = new FormData()
    formData.append('file', file)
    if (options.kbId) formData.append('kb_id', options.kbId)
    if (options.sourceUrl) formData.append('source_url', options.sourceUrl)
    if (options.docType) formData.append('doc_type', options.docType)
    if (options.overwriteDocId) formData.append('overwrite_doc_id', options.overwriteDocId)

    try {
        const envelope = await apiClient.postForm<ApiEnvelope<DocImportResult>>('/api/v1/docs/import', formData)
        return unwrap(envelope)
    } catch (error: any) {
        throw await buildMultipartError(error)
    }
}

export async function importDocuments(
    files: File[],
    options: {
        kbId?: string
        sourceUrl?: string
        docType?: string
        chunkSize?: number
        overlap?: number
        onProgress?: (progress: BatchImportProgress) => void
        onDuplicate?: (payload: {
            file: File
            currentIndex: number
            total: number
            existingDocument: DuplicateDocumentInfo
        }) => Promise<'overwrite' | 'skip'>
    } = {}
): Promise<BatchImportResult> {
    const normalizedFiles = files.filter((file): file is File => file instanceof File)
    const items: BatchImportItemResult[] = []

    for (const [index, file] of normalizedFiles.entries()) {
        try {
            options.onProgress?.({
                total: normalizedFiles.length,
                currentIndex: index + 1,
                fileName: file.name,
                stage: 'uploading',
            })

            let imported: DocImportResult
            try {
                imported = await importDocument(file, {
                    kbId: options.kbId,
                    sourceUrl: options.sourceUrl,
                    docType: options.docType,
                })
            } catch (error: any) {
                const existingDocument = error?.existingDocument as DuplicateDocumentInfo | undefined
                const canConfirm =
                    error?.status === 409 &&
                    error?.code === 'DOCUMENT_ALREADY_EXISTS' &&
                    existingDocument &&
                    options.onDuplicate

                if (!canConfirm) {
                    throw error
                }

                options.onProgress?.({
                    total: normalizedFiles.length,
                    currentIndex: index + 1,
                    fileName: file.name,
                    stage: 'awaiting_confirmation',
                })
                const decision = await options.onDuplicate!({
                    file,
                    currentIndex: index + 1,
                    total: normalizedFiles.length,
                    existingDocument,
                })
                if (decision === 'skip') {
                    items.push({
                        fileName: file.name,
                        success: false,
                        skipped: true,
                        existingDocTitle: existingDocument.title,
                        error: `已放弃覆盖《${existingDocument.title || file.name}》`,
                    })
                    continue
                }

                imported = await importDocument(file, {
                    kbId: options.kbId,
                    sourceUrl: options.sourceUrl,
                    docType: options.docType,
                    overwriteDocId: existingDocument.doc_id,
                })
            }

            options.onProgress?.({
                total: normalizedFiles.length,
                currentIndex: index + 1,
                fileName: file.name,
                stage: 'indexing',
            })
            const indexed = await indexDocument(imported.doc_id, options.chunkSize, options.overlap)
            items.push({
                fileName: file.name,
                success: true,
                doc_id: imported.doc_id,
                title: imported.title,
                doc_type: imported.doc_type,
                status: indexed.parse_status,
                overwritten: imported.overwritten,
                latestJob: {
                    job_id: indexed.job_id,
                    status: indexed.status,
                    attempts: 0,
                },
            })
        } catch (error: any) {
            items.push({
                fileName: file.name,
                success: false,
                error: error?.message || '未知错误',
            })
        }
    }

    const successCount = items.filter((item) => item.success).length
    const skippedCount = items.filter((item) => item.skipped).length
    const failureCount = items.filter((item) => !item.success && !item.skipped).length

    return {
        items,
        total: normalizedFiles.length,
        successCount,
        failureCount,
        skippedCount,
    }
}

export async function indexDocument(docId: string, chunkSize = 800, overlap = 200): Promise<DocIndexResult> {
    const envelope = await apiClient.post<ApiEnvelope<DocIndexResult>>(`/api/v1/docs/${docId}/index`, {
        chunk: { size: chunkSize, overlap },
        bm25: { enabled: true },
        vector: { enabled: true, embed_model: 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2' },
    })
    return unwrap(envelope)
}

export async function getDocumentStatus(docId: string): Promise<DocStatusResult> {
    const envelope = await apiClient.get<ApiEnvelope<DocStatusResult>>(`/api/v1/docs/${docId}/status`)
    return unwrap(envelope)
}

export async function getDocumentDetail(docId: string): Promise<DocumentDetail> {
    const envelope = await apiClient.get<ApiEnvelope<DocumentDetail>>(`/api/v1/docs/${docId}/detail`)
    return unwrap(envelope)
}

export async function listDocuments(kbId: string): Promise<{ items: DocStatusResult[] }> {
    const envelope = await apiClient.get<ApiEnvelope<{ items: DocStatusResult[] }>>('/api/v1/docs', { kb_id: kbId })
    return unwrap(envelope)
}

export async function deleteDocument(docId: string): Promise<{ doc_id: string; deleted: boolean }> {
    const envelope = await apiClient.delete<ApiEnvelope<{ doc_id: string; deleted: boolean }>>(`/api/v1/docs/${docId}`)
    return unwrap(envelope)
}

export async function updateDocumentCategory(
    docId: string,
    payload: { category: string | null }
): Promise<DocStatusResult> {
    const envelope = await apiClient.patch<ApiEnvelope<DocStatusResult>>(`/api/v1/docs/${docId}/category`, payload)
    return unwrap(envelope)
}

export async function chatCompletion(request: ChatCompletionRequest): Promise<ChatCompletionData> {
    const envelope = await apiClient.post<ApiEnvelope<ChatCompletionData>>('/api/v1/chat/completions', withDefaults(request))
    return unwrap(envelope)
}

export async function chatCompletionStream(request: ChatCompletionRequest, handlers: StreamHandlers = {}): Promise<void> {
    const response = await fetch(`${apiClient.getBaseUrl()}/api/v1/chat/completions:stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
        body: JSON.stringify(withDefaults(request)),
    })
    await consumeEventStream(response, handlers)
}

export async function createChatSession(kbId: string, title?: string): Promise<ChatSessionSummary> {
    const envelope = await apiClient.post<ApiEnvelope<ChatSessionSummary>>('/api/v1/chat/sessions', { kb_id: kbId, title })
    return unwrap(envelope)
}

export async function listChatSessions(
    kbId: string,
    limit = 20,
    status: 'active' | 'archived' | 'all' = 'active'
): Promise<{ items: ChatSessionSummary[] }> {
    const envelope = await apiClient.get<ApiEnvelope<{ items: ChatSessionSummary[] }>>('/api/v1/chat/sessions', {
        kb_id: kbId,
        limit,
        status,
    })
    return unwrap(envelope)
}

export async function getChatSessionDetail(sessionId: string, messageLimit = 50): Promise<ChatSessionDetail> {
    const envelope = await apiClient.get<ApiEnvelope<ChatSessionDetail>>(`/api/v1/chat/sessions/${sessionId}`, {
        message_limit: messageLimit,
    })
    return unwrap(envelope)
}

export async function getChatSessionMessages(
    sessionId: string,
    limit = 50,
    beforeSeq?: number
): Promise<{ session_id: string; messages: ChatHistoryMessage[] }> {
    const envelope = await apiClient.get<ApiEnvelope<{ session_id: string; messages: ChatHistoryMessage[] }>>(
        `/api/v1/chat/sessions/${sessionId}/messages`,
        { limit, before_seq: beforeSeq }
    )
    return unwrap(envelope)
}

export async function updateChatSession(
    sessionId: string,
    payload: { title?: string; status?: 'active' | 'archived' | 'deleted' }
): Promise<ChatSessionSummary> {
    const envelope = await apiClient.patch<ApiEnvelope<ChatSessionSummary>>(`/api/v1/chat/sessions/${sessionId}`, payload)
    return unwrap(envelope)
}

export async function patchChatSessionCaseProfile(
    sessionId: string,
    payload: CaseProfilePatch
): Promise<{
    session: ChatSessionSummary
    case_profile: CaseProfile
    case_profile_completeness: CaseProfileCompleteness
    missing_fields: CaseProfileFieldKey[]
    case_workbench?: CaseWorkbenchData
}> {
    const envelope = await apiClient.patch<
        ApiEnvelope<{
            session: ChatSessionSummary
            case_profile: CaseProfile
            case_profile_completeness: CaseProfileCompleteness
            missing_fields: CaseProfileFieldKey[]
            case_workbench?: CaseWorkbenchData
        }>
    >(`/api/v1/chat/sessions/${sessionId}/case-profile`, payload)
    return unwrap(envelope)
}

export async function getChatSessionCaseWorkbench(sessionId: string): Promise<CaseWorkbenchData> {
    const envelope = await apiClient.get<ApiEnvelope<CaseWorkbenchData>>(`/api/v1/chat/sessions/${sessionId}/case-workbench`)
    return unwrap(envelope)
}

export async function patchChatSessionCaseWorkbench(
    sessionId: string,
    payload: {
        case_profile?: CaseProfilePatch
        claim_items?: Array<Pick<ClaimItem, 'claim_type' | 'note'>>
        summary?: Partial<CaseWorkbenchSummary>
    }
): Promise<CaseWorkbenchData> {
    const envelope = await apiClient.patch<ApiEnvelope<CaseWorkbenchData>>(
        `/api/v1/chat/sessions/${sessionId}/case-workbench`,
        payload
    )
    return unwrap(envelope)
}

export async function putChatSessionEvidenceMatrix(
    sessionId: string,
    items: Array<Pick<EvidenceMatrixItem, 'evidence_item_id' | 'status' | 'note'>>
): Promise<CaseWorkbenchData> {
    const envelope = await apiClient.put<ApiEnvelope<CaseWorkbenchData>>(
        `/api/v1/chat/sessions/${sessionId}/evidence-matrix`,
        { items }
    )
    return unwrap(envelope)
}

export async function generateChatSessionArtifact(
    sessionId: string,
    payload: { artifact_type: ArtifactType; regenerate_from_version?: number }
): Promise<{ artifact: CaseArtifactDetail; workbench: CaseWorkbenchData }> {
    const envelope = await apiClient.post<ApiEnvelope<{ artifact: CaseArtifactDetail; workbench: CaseWorkbenchData }>>(
        `/api/v1/chat/sessions/${sessionId}/artifacts:generate`,
        payload
    )
    return unwrap(envelope)
}

export async function getChatSessionArtifact(sessionId: string, artifactId: string): Promise<CaseArtifactDetail> {
    const envelope = await apiClient.get<ApiEnvelope<CaseArtifactDetail>>(`/api/v1/chat/sessions/${sessionId}/artifacts/${artifactId}`)
    return unwrap(envelope)
}

export async function patchChatSessionArtifact(
    sessionId: string,
    artifactId: string,
    payload: { title?: string; sections?: CaseArtifactSection[] }
): Promise<CaseArtifactDetail> {
    const envelope = await apiClient.patch<ApiEnvelope<CaseArtifactDetail>>(
        `/api/v1/chat/sessions/${sessionId}/artifacts/${artifactId}`,
        payload
    )
    return unwrap(envelope)
}

export async function deleteChatSession(sessionId: string): Promise<{ session_id: string; deleted: boolean }> {
    const envelope = await apiClient.delete<ApiEnvelope<{ session_id: string; deleted: boolean }>>(`/api/v1/chat/sessions/${sessionId}`)
    return unwrap(envelope)
}

export async function chatSessionMessage(
    sessionId: string,
    request: Omit<ChatCompletionRequest, 'session_id' | 'kb_id'>
): Promise<ChatCompletionData> {
    const envelope = await apiClient.post<ApiEnvelope<ChatCompletionData>>(
        `/api/v1/chat/sessions/${sessionId}/messages`,
        withDefaults({ ...request, session_id: sessionId })
    )
    return unwrap(envelope)
}

export async function chatSessionMessageStream(
    sessionId: string,
    request: Omit<ChatCompletionRequest, 'session_id' | 'kb_id'>,
    handlers: StreamHandlers = {}
): Promise<void> {
    const response = await fetch(`${apiClient.getBaseUrl()}/api/v1/chat/sessions/${sessionId}/messages:stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
        body: JSON.stringify(withDefaults({ ...request, session_id: sessionId })),
    })
    await consumeEventStream(response, handlers)
}

export async function getCitationView(citationId: string, contextBefore = 400, contextAfter = 400): Promise<CitationViewData> {
    const envelope = await apiClient.get<ApiEnvelope<CitationViewData>>(`/api/v1/citations/${citationId}/view`, {
        context_before: contextBefore,
        context_after: contextAfter,
    })
    return unwrap(envelope)
}

export async function getCitationOpenTarget(citationId: string): Promise<CitationOpenTarget> {
    const envelope = await apiClient.get<ApiEnvelope<CitationOpenTarget>>(`/api/v1/citations/${citationId}/open-target`)
    return unwrap(envelope)
}

export async function getDocumentViewerContent(docId: string, citationId: string): Promise<DocumentViewerContent> {
    const envelope = await apiClient.get<ApiEnvelope<DocumentViewerContent>>(`/api/v1/docs/${docId}/viewer-content`, {
        citation_id: citationId,
    })
    return unwrap(envelope)
}

export async function getChatHistory(sessionId: string, limit = 50): Promise<{ session_id: string; messages: ChatHistoryMessage[] }> {
    const envelope = await apiClient.get<ApiEnvelope<{ session_id: string; messages: ChatHistoryMessage[] }>>(
        `/api/v1/chat/history/${sessionId}`,
        { limit }
    )
    return unwrap(envelope)
}

export async function runExperiment(
    kbIdOrCases: string | ExperimentCaseInput[],
    maybeCases?: ExperimentCaseInput[]
): Promise<ExperimentRunResult> {
    const kbId = Array.isArray(kbIdOrCases) ? '' : kbIdOrCases
    const cases = Array.isArray(kbIdOrCases) ? kbIdOrCases : maybeCases || []
    const envelope = await apiClient.post<ApiEnvelope<ExperimentRunResult>>('/api/v1/experiments/run', {
        kb_id: kbId,
        dataset: cases,
        topn: { bm25: 50, vector: 50 },
        fusion: { method: 'rrf', k: 60 },
        rerank: { topk: 30, topm: 8 },
    })
    return unwrap(envelope)
}

export async function listRuns(kbId: string, limit = 20): Promise<{ items: Array<Record<string, any>> }> {
    const envelope = await apiClient.get<ApiEnvelope<{ items: Array<Record<string, any>> }>>('/api/v1/experiments/runs', {
        kb_id: kbId,
        limit,
    })
    return unwrap(envelope)
}
