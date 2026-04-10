import { expect, test } from '@playwright/test'
import { createPrivateKnowledgeBase, registerAndReachChat, switchKnowledgeBase } from './helpers'

test('shows legal_without_evidence notice when asking in an empty private kb', async ({ page }) => {
    await registerAndReachChat(page)

    const privateKbName = `E2E 空库 ${Date.now()}`
    await createPrivateKnowledgeBase(page, privateKbName, 'empty kb for no-evidence regression')
    await page.reload()
    await page.waitForURL(/\/chat\/?$/, { timeout: 30_000 })

    await switchKnowledgeBase(page, new RegExp(privateKbName))
    await expect(page.getByRole('heading', { name: privateKbName })).toBeVisible()

    const promptBox = page.getByPlaceholder('描述您的问题，系统会结合案情分析并检索相关法律依据...')
    await promptBox.fill('公司拖欠工资两个月但我先只想知道一般性处理思路。')
    await promptBox.press('Control+Enter')

    await expect(page.getByText('未引用当前知识库材料')).toBeVisible({ timeout: 120_000 })
    await expect(page.getByRole('button', { name: '查阅摘录' })).toHaveCount(0)
})
