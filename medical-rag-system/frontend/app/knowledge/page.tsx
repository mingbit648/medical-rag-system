'use client'

import {
    Alert,
    Button,
    Card,
    Descriptions,
    Drawer,
    Empty,
    Form,
    Grid,
    Input,
    Layout,
    List,
    Modal,
    Select,
    Space,
    Spin,
    Table,
    Tag,
    Typography,
    Upload,
    message,
    type TableProps,
    type UploadFile,
} from 'antd'
import {
    ArrowLeftOutlined,
    DeleteOutlined,
    EditOutlined,
    FolderOpenOutlined,
    InboxOutlined,
    LogoutOutlined,
    PlusOutlined,
    ReloadOutlined,
    TagsOutlined,
    UploadOutlined,
} from '@ant-design/icons'
import dayjs from 'dayjs'
import { useRouter } from 'next/navigation'
import { useEffect, useMemo, useState } from 'react'
import AuthGuard from '@/components/AuthGuard'
import {
    createKnowledgeBase,
    deleteDocument,
    deleteKnowledgeBase,
    getDocumentDetail,
    importDocuments,
    indexDocument,
    listDocuments,
    updateDocumentCategory,
    updateKnowledgeBase,
    type DocStatusResult,
    type DocumentDetail,
} from '@/lib/api/legalRag'
import { resolveApiUrl } from '@/lib/api/client'
import {
    ALL_DOCUMENT_CATEGORY,
    UNCATEGORIZED_DOCUMENT_CATEGORY,
    buildDocumentCategoryOptions,
    filterDocumentsByCategory,
    getDocumentCategoryLabel,
    normalizeDocumentCategory,
} from '@/lib/knowledge/categories'
import { useAppSession } from '@/lib/session/AppSessionProvider'

const { Header, Content } = Layout
const { Title, Text, Paragraph } = Typography
const { Dragger } = Upload
const { useBreakpoint } = Grid

type KnowledgeModalMode = 'create' | 'edit'

function getStatusColor(status: string): string {
    if (status === 'indexed') return 'success'
    if (status === 'indexing') return 'processing'
    if (status === 'failed') return 'error'
    return 'default'
}

function getAccessColor(accessLevel?: string): string {
    if (accessLevel === 'write') return 'processing'
    return 'default'
}

function getUploadFiles(files: UploadFile[]): File[] {
    const normalized: File[] = []
    files.forEach((item) => {
        if (item.originFileObj) {
            normalized.push(item.originFileObj as File)
        }
    })
    return normalized
}

export default function KnowledgeManagementPage() {
    const router = useRouter()
    const screens = useBreakpoint()
    const [messageApi, messageContextHolder] = message.useMessage()
    const [modal, modalContextHolder] = Modal.useModal()
    const [kbForm] = Form.useForm<{ name: string; description?: string }>()

    const {
        loading,
        knowledgeBases,
        currentKnowledgeBase,
        currentKnowledgeBaseId,
        refreshKnowledgeBases,
        selectKnowledgeBase,
        logout,
    } = useAppSession()

    const [docs, setDocs] = useState<DocStatusResult[]>([])
    const [docsLoading, setDocsLoading] = useState(false)
    const [uploadFiles, setUploadFiles] = useState<UploadFile[]>([])
    const [uploading, setUploading] = useState(false)
    const [knowledgeModalOpen, setKnowledgeModalOpen] = useState(false)
    const [knowledgeModalMode, setKnowledgeModalMode] = useState<KnowledgeModalMode>('create')
    const [knowledgeSubmitting, setKnowledgeSubmitting] = useState(false)
    const [detailOpen, setDetailOpen] = useState(false)
    const [detailLoading, setDetailLoading] = useState(false)
    const [detailRecord, setDetailRecord] = useState<DocumentDetail | null>(null)
    const [categoryFilter, setCategoryFilter] = useState<string>(ALL_DOCUMENT_CATEGORY)
    const [categoryModalOpen, setCategoryModalOpen] = useState(false)
    const [categorySubmitting, setCategorySubmitting] = useState(false)
    const [editingCategoryDoc, setEditingCategoryDoc] = useState<DocStatusResult | null>(null)
    const [categoryDraft, setCategoryDraft] = useState<string | undefined>(undefined)
    const [categorySearch, setCategorySearch] = useState('')

    const canWrite = currentKnowledgeBase?.access_level === 'write'
    const isMobile = !screens.lg

    const loadDocuments = async (kbId: string) => {
        setDocsLoading(true)
        try {
            const result = await listDocuments(kbId)
            setDocs(result.items || [])
        } catch (error: any) {
            setDocs([])
            messageApi.error(error?.message || '加载文档列表失败')
        } finally {
            setDocsLoading(false)
        }
    }

    useEffect(() => {
        setCategoryFilter(ALL_DOCUMENT_CATEGORY)
        setDetailOpen(false)
        setDetailRecord(null)

        if (!currentKnowledgeBaseId) {
            setDocs([])
            return
        }
        void loadDocuments(currentKnowledgeBaseId)
    }, [currentKnowledgeBaseId])

    const categoryOptions = useMemo(() => buildDocumentCategoryOptions(docs), [docs])
    const filteredDocs = useMemo(() => filterDocumentsByCategory(docs, categoryFilter), [docs, categoryFilter])
    const indexedCount = useMemo(() => docs.filter((item) => item.parse_status === 'indexed').length, [docs])
    const uncategorizedCount = useMemo(
        () => docs.filter((item) => !normalizeDocumentCategory(item.category)).length,
        [docs]
    )
    const customCategoryCount = Math.max(0, categoryOptions.length - 2)

    const categoryEditOptions = useMemo(() => {
        const baseOptions = categoryOptions
            .filter((item) => item.value !== ALL_DOCUMENT_CATEGORY && item.value !== UNCATEGORIZED_DOCUMENT_CATEGORY)
            .map((item) => ({ label: item.label, value: String(item.value) }))

        const normalizedSearch = normalizeDocumentCategory(categorySearch)
        if (normalizedSearch && !baseOptions.some((item) => item.value === normalizedSearch)) {
            return [{ label: `新建类别：${normalizedSearch}`, value: normalizedSearch }, ...baseOptions]
        }
        return baseOptions
    }, [categoryOptions, categorySearch])

    const handleLogout = async () => {
        await logout()
        router.replace('/login')
    }

    const handleOpenKnowledgeModal = (mode: KnowledgeModalMode) => {
        setKnowledgeModalMode(mode)
        if (mode === 'edit' && currentKnowledgeBase) {
            kbForm.setFieldsValue({
                name: currentKnowledgeBase.name,
                description: currentKnowledgeBase.description || undefined,
            })
        } else {
            kbForm.resetFields()
        }
        setKnowledgeModalOpen(true)
    }

    const handleSubmitKnowledgeBase = async () => {
        try {
            const values = await kbForm.validateFields()
            setKnowledgeSubmitting(true)
            if (knowledgeModalMode === 'create') {
                const created = await createKnowledgeBase(values)
                await refreshKnowledgeBases(created.kb_id)
                messageApi.success('知识库已创建')
            } else if (currentKnowledgeBaseId) {
                await updateKnowledgeBase(currentKnowledgeBaseId, values)
                await refreshKnowledgeBases(currentKnowledgeBaseId)
                messageApi.success('知识库信息已更新')
            }
            setKnowledgeModalOpen(false)
        } catch (error: any) {
            if (error?.errorFields) return
            messageApi.error(error?.message || '保存知识库失败')
        } finally {
            setKnowledgeSubmitting(false)
        }
    }

    const handleDeleteKnowledgeBase = async () => {
        if (!currentKnowledgeBaseId || !currentKnowledgeBase) return
        modal.confirm({
            title: `删除知识库“${currentKnowledgeBase.name}”`,
            content: '会连同其中的文档一起删掉，这操作不回头。',
            okText: '确认删除',
            okButtonProps: { danger: true },
            cancelText: '取消',
            onOk: async () => {
                await deleteKnowledgeBase(currentKnowledgeBaseId)
                await refreshKnowledgeBases()
                messageApi.success('知识库已删除')
            },
        })
    }

    const handleImportDocuments = async () => {
        if (!currentKnowledgeBaseId) {
            messageApi.warning('先选一个知识库再导入文档')
            return
        }

        const files = getUploadFiles(uploadFiles)
        if (files.length === 0) {
            messageApi.warning('先选择要导入的文档')
            return
        }

        setUploading(true)
        try {
            const result = await importDocuments(files, {
                kbId: currentKnowledgeBaseId,
                onDuplicate: ({ file, existingDocument }) =>
                    new Promise<'overwrite' | 'skip'>((resolve) => {
                        modal.confirm({
                            title: `文档“${file.name}”已存在`,
                            content: `知识库里已经有“${existingDocument.title}”，要覆盖旧文档还是跳过？`,
                            okText: '覆盖',
                            cancelText: '跳过',
                            onOk: async () => resolve('overwrite'),
                            onCancel: async () => resolve('skip'),
                        })
                    }),
            })

            await loadDocuments(currentKnowledgeBaseId)
            setUploadFiles([])

            if (result.failureCount === 0) {
                messageApi.success(`导入完成，成功 ${result.successCount} 个文档`)
            } else {
                messageApi.warning(
                    `导入完成，成功 ${result.successCount} 个，失败 ${result.failureCount} 个，跳过 ${result.skippedCount} 个`
                )
            }
        } catch (error: any) {
            messageApi.error(error?.message || '导入文档失败')
        } finally {
            setUploading(false)
        }
    }

    const handleReindexDocument = async (record: DocStatusResult) => {
        try {
            await indexDocument(record.doc_id)
            messageApi.success(`已提交“${record.title}”的重建索引任务`)
            if (currentKnowledgeBaseId) {
                await loadDocuments(currentKnowledgeBaseId)
            }
        } catch (error: any) {
            messageApi.error(error?.message || '提交索引任务失败')
        }
    }

    const handleDeleteDocument = async (record: DocStatusResult) => {
        modal.confirm({
            title: `删除文档“${record.title}”`,
            content: '文档内容、切片和索引都会删掉，这操作不回头。',
            okText: '确认删除',
            okButtonProps: { danger: true },
            cancelText: '取消',
            onOk: async () => {
                await deleteDocument(record.doc_id)
                if (detailRecord?.doc_id === record.doc_id) {
                    setDetailOpen(false)
                    setDetailRecord(null)
                }
                if (currentKnowledgeBaseId) {
                    await loadDocuments(currentKnowledgeBaseId)
                }
                messageApi.success('文档已删除')
            },
        })
    }

    const handleOpenDocumentDetail = async (record: DocStatusResult) => {
        setDetailOpen(true)
        setDetailLoading(true)
        try {
            const detail = await getDocumentDetail(record.doc_id)
            setDetailRecord(detail)
        } catch (error: any) {
            setDetailRecord(null)
            messageApi.error(error?.message || '加载文档详情失败')
        } finally {
            setDetailLoading(false)
        }
    }

    const handleOpenCategoryModal = (record: DocStatusResult) => {
        setEditingCategoryDoc(record)
        setCategoryDraft(normalizeDocumentCategory(record.category) || undefined)
        setCategorySearch('')
        setCategoryModalOpen(true)
    }

    const handleSubmitCategory = async () => {
        if (!editingCategoryDoc) return

        const normalizedCategory = normalizeDocumentCategory(categoryDraft ?? categorySearch)

        setCategorySubmitting(true)
        try {
            const updated = await updateDocumentCategory(editingCategoryDoc.doc_id, {
                category: normalizedCategory,
            })
            if (currentKnowledgeBaseId) {
                await loadDocuments(currentKnowledgeBaseId)
            }
            if (detailRecord?.doc_id === updated.doc_id) {
                setDetailRecord((prev) => (prev ? { ...prev, category: updated.category } : prev))
            }
            setCategoryModalOpen(false)
            setEditingCategoryDoc(null)
            setCategoryDraft(undefined)
            setCategorySearch('')
            messageApi.success('文档类别已更新')
        } catch (error: any) {
            messageApi.error(error?.message || '更新文档类别失败')
        } finally {
            setCategorySubmitting(false)
        }
    }

    const columns: TableProps<DocStatusResult>['columns'] = [
        {
            title: '文档',
            dataIndex: 'title',
            key: 'title',
            render: (_value, record) => (
                <Space direction="vertical" size={2}>
                    <Text strong>{record.title}</Text>
                    <Text type="secondary">{record.doc_type.toUpperCase()}</Text>
                </Space>
            ),
        },
        {
            title: '类别',
            dataIndex: 'category',
            key: 'category',
            width: 160,
            render: (value) =>
                normalizeDocumentCategory(value) ? (
                    <Tag color="geekblue">{getDocumentCategoryLabel(value)}</Tag>
                ) : (
                    <Tag>未分类</Tag>
                ),
        },
        {
            title: '状态',
            dataIndex: 'parse_status',
            key: 'parse_status',
            width: 140,
            render: (value) => <Tag color={getStatusColor(String(value))}>{value}</Tag>,
        },
        {
            title: '分块数',
            dataIndex: 'chunks',
            key: 'chunks',
            width: 100,
        },
        {
            title: '导入时间',
            dataIndex: 'created_at',
            key: 'created_at',
            width: 180,
            render: (value) => dayjs(value).format('YYYY-MM-DD HH:mm'),
        },
        {
            title: '操作',
            key: 'actions',
            width: 260,
            render: (_value, record) => (
                <Space wrap>
                    <Button size="small" onClick={() => void handleOpenDocumentDetail(record)}>
                        详情
                    </Button>
                    {canWrite && (
                        <Button size="small" icon={<TagsOutlined />} onClick={() => handleOpenCategoryModal(record)}>
                            分类
                        </Button>
                    )}
                    {canWrite && (
                        <Button size="small" icon={<ReloadOutlined />} onClick={() => void handleReindexDocument(record)}>
                            重建索引
                        </Button>
                    )}
                    {canWrite && (
                        <Button size="small" danger icon={<DeleteOutlined />} onClick={() => void handleDeleteDocument(record)}>
                            删除
                        </Button>
                    )}
                </Space>
            ),
        },
    ]

    return (
        <AuthGuard>
            {messageContextHolder}
            {modalContextHolder}
            <Layout style={{ minHeight: '100vh', background: '#f5f5f0' }}>
                <Header
                    style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        gap: 16,
                        background:
                            'linear-gradient(120deg, rgba(32,45,28,0.96), rgba(99,78,44,0.92) 58%, rgba(178,128,56,0.88))',
                        paddingInline: 24,
                    }}
                >
                    <Space align="center" size="middle">
                        <div>
                            <Title level={3} style={{ color: '#f8f4e8', margin: 0, fontFamily: '"Noto Serif SC", serif' }}>
                                知识库管理
                            </Title>
                            <Text style={{ color: 'rgba(248, 244, 232, 0.78)' }}>
                                文档导入、索引、分类和查看全放这儿，别再让资料堆成垃圾场。
                            </Text>
                        </div>
                    </Space>
                    <Space wrap>
                        <Button icon={<ArrowLeftOutlined />} onClick={() => router.push('/chat')}>
                            返回聊天
                        </Button>
                        <Button icon={<LogoutOutlined />} onClick={() => void handleLogout()}>
                            退出登录
                        </Button>
                    </Space>
                </Header>

                <Content style={{ padding: isMobile ? 16 : 24 }}>
                    {loading ? (
                        <div style={{ minHeight: 320, display: 'grid', placeItems: 'center' }}>
                            <Spin size="large" />
                        </div>
                    ) : (
                        <Space direction="vertical" size={16} style={{ display: 'flex' }}>
                            <Card
                                bordered={false}
                                style={{
                                    background:
                                        'linear-gradient(135deg, rgba(255,248,230,0.95), rgba(247,239,220,0.98) 60%, rgba(236,223,188,0.98))',
                                    boxShadow: '0 24px 48px rgba(55, 39, 19, 0.08)',
                                }}
                            >
                                <Space
                                    direction={isMobile ? 'vertical' : 'horizontal'}
                                    size="large"
                                    style={{ width: '100%', justifyContent: 'space-between' }}
                                >
                                    <Space direction="vertical" size={4}>
                                        <Text type="secondary">当前知识库</Text>
                                        <Space wrap>
                                            <Select
                                                placeholder="选择知识库"
                                                style={{ minWidth: isMobile ? '100%' : 280 }}
                                                value={currentKnowledgeBaseId || undefined}
                                                onChange={selectKnowledgeBase}
                                                options={knowledgeBases.map((kb) => ({
                                                    label: kb.name,
                                                    value: kb.kb_id,
                                                }))}
                                            />
                                            <Button type="primary" icon={<PlusOutlined />} onClick={() => handleOpenKnowledgeModal('create')}>
                                                新建知识库
                                            </Button>
                                            {currentKnowledgeBase && canWrite && (
                                                <Button icon={<EditOutlined />} onClick={() => handleOpenKnowledgeModal('edit')}>
                                                    编辑知识库
                                                </Button>
                                            )}
                                            {currentKnowledgeBase && canWrite && (
                                                <Button danger icon={<DeleteOutlined />} onClick={() => void handleDeleteKnowledgeBase()}>
                                                    删除知识库
                                                </Button>
                                            )}
                                        </Space>
                                    </Space>

                                    {currentKnowledgeBase ? (
                                        <Space direction="vertical" size={4} align={isMobile ? 'start' : 'end'}>
                                            <Space wrap>
                                                <Tag color={getAccessColor(currentKnowledgeBase.access_level)}>
                                                    {currentKnowledgeBase.access_level === 'write' ? '可写' : '只读'}
                                                </Tag>
                                                <Tag>{currentKnowledgeBase.visibility === 'system' ? '系统知识库' : '私有知识库'}</Tag>
                                                {currentKnowledgeBase.is_default && <Tag color="gold">默认</Tag>}
                                            </Space>
                                            <Text type="secondary">{currentKnowledgeBase.description || '这个知识库还没写描述。'}</Text>
                                        </Space>
                                    ) : (
                                        <Text type="secondary">还没有可用知识库，先建一个再说。</Text>
                                    )}
                                </Space>
                            </Card>

                            {currentKnowledgeBase && !canWrite && (
                                <Alert
                                    type="info"
                                    showIcon
                                    message="当前知识库为只读"
                                    description="可以筛选、查看文档和类别，但不能导入、改类、重建索引或删除。"
                                />
                            )}

                            <Space
                                direction={isMobile ? 'vertical' : 'horizontal'}
                                size={16}
                                style={{ display: 'flex', alignItems: 'stretch' }}
                            >
                                <Card title="知识库概览" style={{ flex: 1 }}>
                                    <Space size={24} wrap>
                                        <div>
                                            <Text type="secondary">文档总数</Text>
                                            <Title level={3} style={{ margin: '6px 0 0' }}>
                                                {docs.length}
                                            </Title>
                                        </div>
                                        <div>
                                            <Text type="secondary">已索引</Text>
                                            <Title level={3} style={{ margin: '6px 0 0' }}>
                                                {indexedCount}
                                            </Title>
                                        </div>
                                        <div>
                                            <Text type="secondary">自定义类别</Text>
                                            <Title level={3} style={{ margin: '6px 0 0' }}>
                                                {customCategoryCount}
                                            </Title>
                                        </div>
                                        <div>
                                            <Text type="secondary">未分类</Text>
                                            <Title level={3} style={{ margin: '6px 0 0' }}>
                                                {uncategorizedCount}
                                            </Title>
                                        </div>
                                    </Space>
                                </Card>

                                <Card
                                    title="导入文档"
                                    style={{ flex: 1 }}
                                    extra={
                                        <Button
                                            type="primary"
                                            icon={<UploadOutlined />}
                                            onClick={() => void handleImportDocuments()}
                                            loading={uploading}
                                            disabled={!canWrite || !currentKnowledgeBaseId}
                                        >
                                            导入并索引
                                        </Button>
                                    }
                                >
                                    <Dragger
                                        multiple
                                        fileList={uploadFiles}
                                        disabled={!canWrite || !currentKnowledgeBaseId}
                                        beforeUpload={() => false}
                                        onChange={({ fileList }) => setUploadFiles(fileList)}
                                        onRemove={(file) => {
                                            setUploadFiles((current) => current.filter((item) => item.uid !== file.uid))
                                        }}
                                        accept=".pdf,.doc,.docx,.txt,.html,.htm,.md"
                                    >
                                        <p className="ant-upload-drag-icon">
                                            <InboxOutlined />
                                        </p>
                                        <p className="ant-upload-text">把文档拖进来，或者点这里选择文件</p>
                                        <p className="ant-upload-hint">支持 PDF、DOCX、TXT、HTML、Markdown。导入后自动提交索引任务。</p>
                                    </Dragger>
                                </Card>
                            </Space>

                            <Card
                                bordered={false}
                                title="文档列表"
                                extra={
                                    <Space wrap>
                                        <Select
                                            value={categoryFilter}
                                            style={{ minWidth: 180 }}
                                            options={categoryOptions}
                                            onChange={setCategoryFilter}
                                        />
                                        <Button
                                            icon={<FolderOpenOutlined />}
                                            onClick={() => currentKnowledgeBaseId && void loadDocuments(currentKnowledgeBaseId)}
                                            disabled={!currentKnowledgeBaseId}
                                        >
                                            刷新列表
                                        </Button>
                                    </Space>
                                }
                            >
                                {!currentKnowledgeBaseId ? (
                                    <Empty description="先选择一个知识库" />
                                ) : (
                                    <Table
                                        rowKey="doc_id"
                                        loading={docsLoading}
                                        columns={columns}
                                        dataSource={filteredDocs}
                                        pagination={{ pageSize: 8, showSizeChanger: false }}
                                        locale={{ emptyText: '当前筛选下没有文档' }}
                                        scroll={{ x: 980 }}
                                    />
                                )}
                            </Card>
                        </Space>
                    )}
                </Content>
            </Layout>

            <Modal
                title={knowledgeModalMode === 'create' ? '新建知识库' : '编辑知识库'}
                open={knowledgeModalOpen}
                onCancel={() => setKnowledgeModalOpen(false)}
                onOk={() => void handleSubmitKnowledgeBase()}
                confirmLoading={knowledgeSubmitting}
                destroyOnClose
            >
                <Form form={kbForm} layout="vertical">
                    <Form.Item label="名称" name="name" rules={[{ required: true, message: '知识库名称不能为空' }]}>
                        <Input maxLength={60} placeholder="例如：劳动仲裁案例库" />
                    </Form.Item>
                    <Form.Item label="描述" name="description">
                        <Input.TextArea rows={4} maxLength={240} placeholder="写清楚知识库用途，省得以后自己都看不懂。" />
                    </Form.Item>
                </Form>
            </Modal>

            <Modal
                title={editingCategoryDoc ? `设置类别：${editingCategoryDoc.title}` : '设置文档类别'}
                open={categoryModalOpen}
                onCancel={() => setCategoryModalOpen(false)}
                onOk={() => void handleSubmitCategory()}
                confirmLoading={categorySubmitting}
                destroyOnClose
            >
                <Space direction="vertical" size={12} style={{ display: 'flex' }}>
                    <Select
                        showSearch
                        allowClear
                        placeholder="选择已有类别，或输入一个新类别"
                        value={categoryDraft}
                        searchValue={categorySearch}
                        onSearch={setCategorySearch}
                        onChange={(value) => setCategoryDraft(value)}
                        onClear={() => {
                            setCategoryDraft(undefined)
                            setCategorySearch('')
                        }}
                        options={categoryEditOptions}
                        filterOption={(input, option) =>
                            String(option?.label || '')
                                .toLowerCase()
                                .includes(input.toLowerCase())
                        }
                    />
                    <Paragraph type="secondary" style={{ marginBottom: 0 }}>
                        留空就是“未分类”。类别是当前知识库内自定义的单选值，不搞多标签那套花活。
                    </Paragraph>
                </Space>
            </Modal>

            <Drawer
                title={detailRecord?.title || '文档详情'}
                open={detailOpen}
                onClose={() => setDetailOpen(false)}
                width={isMobile ? '100%' : 560}
            >
                {detailLoading ? (
                    <div style={{ minHeight: 240, display: 'grid', placeItems: 'center' }}>
                        <Spin />
                    </div>
                ) : !detailRecord ? (
                    <Empty description="没拿到文档详情" />
                ) : (
                    <Space direction="vertical" size={16} style={{ display: 'flex' }}>
                        <Descriptions column={1} size="small" bordered>
                            <Descriptions.Item label="文档类型">{detailRecord.doc_type.toUpperCase()}</Descriptions.Item>
                            <Descriptions.Item label="类别">{getDocumentCategoryLabel(detailRecord.category)}</Descriptions.Item>
                            <Descriptions.Item label="索引状态">
                                <Tag color={getStatusColor(detailRecord.parse_status)}>{detailRecord.parse_status}</Tag>
                            </Descriptions.Item>
                            <Descriptions.Item label="分块数">{detailRecord.chunks}</Descriptions.Item>
                            <Descriptions.Item label="导入时间">
                                {dayjs(detailRecord.created_at).format('YYYY-MM-DD HH:mm:ss')}
                            </Descriptions.Item>
                            <Descriptions.Item label="原始文件名">
                                {detailRecord.original_file_name || '未记录'}
                            </Descriptions.Item>
                        </Descriptions>

                        {detailRecord.download_url && (
                            <Button onClick={() => window.open(resolveApiUrl(detailRecord.download_url!), '_blank', 'noopener,noreferrer')}>
                                打开原始文件
                            </Button>
                        )}

                        <Card title="文本预览" size="small">
                            <Paragraph
                                style={{
                                    marginBottom: 0,
                                    whiteSpace: 'pre-wrap',
                                    maxHeight: 220,
                                    overflowY: 'auto',
                                }}
                            >
                                {detailRecord.text || '文档正文为空'}
                            </Paragraph>
                        </Card>

                        <Card title={`分块明细 (${detailRecord.chunk_items.length})`} size="small">
                            <List
                                dataSource={detailRecord.chunk_items}
                                locale={{ emptyText: '还没有分块数据' }}
                                renderItem={(chunk) => (
                                    <List.Item>
                                        <Space direction="vertical" size={4} style={{ display: 'flex', width: '100%' }}>
                                            <Space wrap>
                                                <Tag>#{chunk.chunk_index}</Tag>
                                                {chunk.section && <Tag color="blue">{chunk.section}</Tag>}
                                                {chunk.article_no && <Tag color="purple">{chunk.article_no}</Tag>}
                                            </Space>
                                            <Text style={{ whiteSpace: 'pre-wrap' }}>{chunk.chunk_text}</Text>
                                        </Space>
                                    </List.Item>
                                )}
                            />
                        </Card>
                    </Space>
                )}
            </Drawer>
        </AuthGuard>
    )
}
