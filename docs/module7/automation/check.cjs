const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const api = 'http://127.0.0.1:8107/api/v1';
const root = 'http://127.0.0.1:3107/account';
const body = { title: 'Ремонт ноутбука', amount: 4500, reviewer: 'Anna' };
const shot = (p, name) =>
  p.screenshot({
    path: 'docs/module7/automation/' + name + '.png',
    fullPage: true,
  });
const click = (p, name) => p.getByRole('button', { name, exact: true }).click();
async function account(browser, name, width) {
  const page = await browser.newPage({
    viewport: { width, height: 820 },
    locale: 'ru-RU',
  });
  page.setDefaultTimeout(13000);
  const email = name.toLowerCase() + '@example.org',
    password = crypto.randomUUID();
  const response = await page.request.post(api + '/auth/register', {
    data: { username: name, email, password },
  });
  assert.equal(response.status(), 201);
  await page.goto(root, { waitUntil: 'networkidle' });
  await page.fill('input[name=email]', email);
  await page.fill('input[name=password]', password);
  const login = page.waitForResponse((r) => r.url().endsWith('/auth/login'));
  await click(page, 'Войти');
  const token = (await (await login).json()).access_token;
  await click(page, 'Заявки');
  return { page, token };
}
(async () => {
  const browser = await chromium.launch({
    executablePath:
      process.env.CHROME_PATH ||
      'C:/Program Files/Google/Chrome/Application/chrome.exe',
  });
  try {
    const { page: a, token: author } = await account(browser, 'Max', 1280);
    const { page: b, token: reviewer } = await account(browser, 'Anna', 390);
    async function call(path, token, status, data, key) {
      const result = await a.request.fetch(api + path, {
        method: data ? 'POST' : 'GET',
        headers: {
          ...(token ? { Authorization: 'Bearer ' + token } : {}),
          ...(key ? { 'Idempotency-Key': key } : {}),
        },
        data,
      });
      assert.equal(
        result.status(),
        status,
        path + ' ' + (await result.text()).slice(0, 120),
      );
      return result.json();
    }
    const list = '/expense-requests/',
      inbox = '/notifications/';
    await call(list, null, 401);
    await call(
      list,
      author,
      409,
      { ...body, reviewer: 'Max' },
      crypto.randomUUID(),
    );
    await call(
      list,
      author,
      404,
      { ...body, reviewer: 'Unknown' },
      crypto.randomUUID(),
    );
    await call(list, author, 422, { ...body, amount: 0 }, crypto.randomUUID());
    await call('/webhooks/expenses', null, 401, { event_id: 1 });
    assert.deepEqual(await call(inbox, author, 200), []);
    await click(a, 'Новая заявка');
    for (const [name, value] of Object.entries(body))
      await a.fill('input[name=' + name + ']', String(value));
    await shot(a, '01-form');
    const sent = a.waitForResponse(
      (r) => r.url() === api + list && r.request().method() === 'POST',
    );
    await click(a, 'Отправить на согласование');
    const response = await sent;
    assert.equal(response.status(), 201);
    const key = response.request().headers()['idempotency-key'];
    const card = await response.json();
    const decision = list + card.id + '/decisions';
    assert.equal((await call(list, author, 201, body, key)).id, card.id);
    await call(list, author, 409, { ...body, amount: 1 }, key);
    assert.equal((await call(list, author, 200)).length, 1);
    await call(
      decision,
      author,
      403,
      { status: 'approved' },
      crypto.randomUUID(),
    );
    await b.getByRole('button', { name: 'Одобрить' }).waitFor();
    await b.locator('[aria-live]').getByText('На согласовании').waitFor();
    await shot(b, '02-review');
    const resolved = b.waitForResponse((r) => r.url() === api + decision);
    await click(b, 'Одобрить');
    const res = await resolved;
    assert.equal(res.status(), 201);
    await call(
      decision,
      reviewer,
      201,
      { status: 'approved' },
      res.request().headers()['idempotency-key'],
    );
    await call(
      decision,
      reviewer,
      409,
      { status: 'rejected' },
      crypto.randomUUID(),
    );
    await a.locator('[aria-live]').getByText('Одобрено').waitFor();
    await a.getByText('Одобрено · 1').waitFor();
    await shot(a, '03-notification');
    for (const token of [author, reviewer])
      assert.deepEqual(
        (await call(inbox, token, 200)).map((x) => x.status),
        ['approved', 'pending'],
      );
    assert.equal(
      (await call('/transactions/summary', author, 200)).transaction_count,
      0,
    );
    const second = await call(
      list,
      author,
      201,
      { ...body, title: 'Подписка', amount: 550 },
      crypto.randomUUID(),
    );
    await call(
      list + second.id + '/decisions',
      reviewer,
      201,
      { status: 'rejected' },
      crypto.randomUUID(),
    );
    await a.locator('[aria-live]').getByText('Отклонено').waitFor();
    await a.getByText('Отклонено · 1').waitFor();
    await a.getByLabel('Начало периода').fill('2020-01-01');
    await a.getByLabel('Конец периода').fill('2020-01-31');
    await a.getByText('За эти даты заявок нет.').waitFor();
    const today = await a.evaluate(() => {
      let d = new Date();
      return new Date(+d - d.getTimezoneOffset() * 60000)
        .toISOString()
        .slice(0, 10);
    });
    await a.getByLabel('Конец периода').fill(today);
    await a.getByLabel('Начало периода').fill(today);
    await a.getByText('Заявки за период · 2').waitFor();
    await shot(a, '04-report');
    assert.equal((await call(inbox, reviewer, 200)).length, 4);
    console.log(
      'Approval flow passed: 2 users, 2 requests, 4 events, no duplicate; 401/403/404/409/422 OK',
    );
  } finally {
    await browser.close();
  }
})().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
