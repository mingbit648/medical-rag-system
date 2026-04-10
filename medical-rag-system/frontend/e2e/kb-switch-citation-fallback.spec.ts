import { expect, test } from '@playwright/test'
import { createPrivateKnowledgeBase, registerAndReachChat, switchKnowledgeBase } from './helpers'

const PROMPT =
    '公司说经营困难要裁员并解除我的劳动合同，没有提前三十日通知。我想先确认赔偿和仲裁思路。'

test('keeps the chat resumable across kb switches and shows citation-open failure feedback', async ({ page }) => {
    await registerAndReachChat(page)

    const privateKbName = `E2E 切换库 ${Date.now()}`
    await createPrivateKnowledgeBase(page, privateKbName, 'kb switch continuity regression')
    await page.reload()
    await page.waitForURL(/\/chat\/?$/, { timeout: 30_000 })

    await switchKnowledgeBase(page, /默认知识库/)
    await expect(page.getByRole('heading', { name: '默认知识库' })).toBeVisible()

    const promptBox = page.getByPlaceholder('描述您的问题，系统会结合案情分析并检索相关法律依据...')
    await promptBox.fill(PROMPT)
    await promptBox.press('Control+Enter')

    const citationButton = page.getByRole('button', { name: '打开原文' }).first()
    await expect(citationButton).toBeVisible({ timeout: 120_000 })

    await page.route('**/api/v1/citations/*/open-target', async (route) => {
        await route.fulfill({
            status: 409,
            contentType: 'application/json',
            body: JSON.stringify({
                detail: {
                    code: 'ORIGINAL_VIEW_UNAVAILABLE',
                    message: '原文暂不可用，请先结合引用摘要核对。',
                },
            }),
        })
    })

    await citationButton.click()
    await expect(page.getByText('原文暂不可用，请先结合引用摘要核对。').first()).toBeVisible()

    await switchKnowledgeBase(page, new RegExp(privateKbName))
    await expect(page.getByRole('heading', { name: privateKbName })).toBeVisible()

    await switchKnowledgeBase(page, /默认知识库/)
    await expect(page.getByRole('heading', { name: '默认知识库' })).toBeVisible()
    await expect(page.getByText(PROMPT, { exact: true }).first()).toBeVisible({ timeout: 30_000 })
})
