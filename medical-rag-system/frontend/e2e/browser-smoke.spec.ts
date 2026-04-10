import { expect, test } from '@playwright/test'

const PROMPT =
    '我在深圳一家公司工作3年，月薪8000元，公司说经营困难要裁员并解除劳动合同，没有提前三十日通知。请问我可以主张什么，经济性裁员有哪些法定程序？'

test('registers a user, switches to system kb, asks a question, opens citation, and checks workbench', async ({
    page,
    context,
}) => {
    const uniqueId = `${Date.now()}-${Math.floor(Math.random() * 1000)}`
    const email = `e2e-smoke-${uniqueId}@example.com`
    const password = 'SmokePass123!'

    await page.goto('/register')

    await page.getByLabel('昵称').fill('E2E Smoke')
    await page.getByLabel('邮箱地址').fill(email)
    await page.getByLabel(/^密码$/).fill(password)
    await page.getByLabel('确认密码').fill(password)
    await page.getByRole('button', { name: '注册并进入系统' }).click()

    await page.waitForURL(/\/chat\/?$/, { timeout: 30_000 })
    await expect(page.getByRole('heading', { name: '聊天工作台' })).toBeVisible()

    const kbSelector = page.getByRole('combobox')
    await kbSelector.click()
    await page.getByRole('option', { name: /默认知识库/ }).click()
    await expect(page.getByRole('heading', { name: '默认知识库' })).toBeVisible()

    const promptBox = page.getByPlaceholder('描述您的问题，系统会结合案情分析并检索相关法律依据...')
    await promptBox.fill(PROMPT)
    await promptBox.press('Control+Enter')

    const citationButton = page.getByRole('button', { name: '查阅摘录' }).first()
    await expect(citationButton).toBeVisible({ timeout: 120_000 })
    await citationButton.click()

    await expect(page.getByText('引用原文详述')).toBeVisible()
    await expect(page.locator('body')).toContainText('Context & Source Details')
    await page.getByRole('button', { name: 'Close' }).click()
    await expect(page.getByText('引用原文详述')).toBeHidden()

    await expect(page.getByText('业务协作台')).toBeVisible({ timeout: 30_000 })
    await page.getByRole('tab', { name: '主张' }).click()
    await expect(page.getByRole('button', { name: /录入手动主张/ })).toBeVisible()

    const pagePromise = context.waitForEvent('page')
    await page.getByRole('button', { name: '打开原文' }).first().click()
    const docPage = await pagePromise
    await docPage.waitForLoadState('domcontentloaded')
    await expect(docPage).toHaveURL(/document-viewer/)
    await expect(docPage.locator('body')).toContainText('引用摘要')
    await docPage.close()
})
