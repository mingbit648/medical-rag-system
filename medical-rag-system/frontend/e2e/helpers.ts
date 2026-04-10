import { expect, type Page } from '@playwright/test'

export async function registerAndReachChat(page: Page) {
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
    return { email, password }
}

export async function createPrivateKnowledgeBase(page: Page, name: string, description = '') {
    await page.evaluate(
        async ({ kbName, kbDescription }) => {
            const response = await fetch('/api/v1/knowledge-bases', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                credentials: 'include',
                body: JSON.stringify({ name: kbName, description: kbDescription }),
            })
            if (!response.ok) {
                const body = await response.text()
                throw new Error(`create kb failed: ${response.status} ${body}`)
            }
            return response.json()
        },
        { kbName: name, kbDescription: description }
    )
}

export async function switchKnowledgeBase(page: Page, optionName: RegExp | string) {
    const kbSelector = page.getByRole('combobox')
    await kbSelector.click()
    await page.getByRole('option', { name: optionName }).click()
}
