const { chromium } = require('playwright'),
  assert = require('node:assert/strict');
(async () => {
  let browser = await chromium.launch({
    executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe',
  });
  try {
    const p = await browser.newPage({
      viewport: { width: 1280, height: 840 },
      locale: 'ru-RU',
    });
    p.setDefaultTimeout(4500);
    p.on('pageerror', (err) => console.log(err.message));
    p.on('response', (r) => {
      if (r.url().includes('api/v1'))
        console.log(
          r.request().method(),
          new URL(r.url()).pathname,
          r.status(),
        );
    });
    let click = (name) =>
        p.getByRole('button', { name, exact: true }).first().click(),
      fill = (n, v) => p.locator('input[name=' + n + ']').fill(v),
      see = (s) => p.getByText(s, { exact: true }).first().waitFor(),
      check = async () =>
        assert.equal(
          await p.evaluate(
            () => document.documentElement.scrollWidth > innerWidth,
          ),
          false,
        );
    try {
      await p.goto('http://127.0.0.1:3107/account', {
        waitUntil: 'networkidle',
      });
      await p.screenshot({ path: 'docs/module7/implementation/login.png' });
      await click('Создать аккаунт');
      await fill('email', 'test@example.org');
      await fill('username', 'Test7');
      await fill('password', 'example');
      await click('Зарегистрироваться');
      await see('Профиль создан. Войдите с указанной почтой.');
      await fill('password', 'incorrect');
      await click('Войти');
      await see('Неверный email или пароль');
      await p.screenshot({ path: 'docs/module7/implementation/error.png' });
      await fill('password', 'example');
      await click('Войти');
      await see('Последние операции');
      await click('Добавить операцию');
      await fill('description', 'Кофе');
      await fill('amount', '0');
      await click('Сохранить');
      assert.equal(
        await p.locator('input[name=description]').inputValue(),
        'Кофе',
      );
      await fill('amount', '125,50');
      let dropped = false,
        keys = [];
      await p.route('**/api/v1/transactions/', async (route) => {
        if (route.request().method() === 'POST') {
          keys.push(route.request().headers()['idempotency-key']);
          if (!dropped) {
            dropped = true;
            const res = await route.fetch();
            assert.equal(res.status(), 201);
            await route.abort();
            return;
          }
        }
        await route.continue();
      });
      await click('Сохранить');
      await p.locator('dialog [role=alert]').waitFor();
      await click('Сохранить');
      await see('Кофе');
      assert(keys[0] && keys[0] === keys[1]);
      assert.equal(await p.getByText('Кофе', { exact: true }).count(), 1);
      await p.screenshot({ path: 'docs/module7/implementation/overview.png' });
      await click('Все операции');
      await see('Кофе');
      await p.selectOption('[name=category_filter]', 'transport');
      await see('Нет операций. Добавьте запись или измените фильтры.');
      await click('Сбросить фильтры');
      await see('Кофе');
      await p.setViewportSize({ width: 360, height: 800 });
      await check();
      await click('Цели');
      await click('Новая цель');
      await fill('title', 'Наушники');
      await fill('target_amount', '200');
      await click('Создать цель');
      await click('Пополнить');
      await fill('amount', '200');
      await p.keyboard.press('Enter');
      await see('Цель достигнута');
      await p.selectOption('[name=status_filter]', 'completed');
      await see('Наушники');
      await check();
      assert.equal(await p.locator('progress').getAttribute('value'), '100');
      await p.screenshot({ path: 'docs/module7/implementation/goal.png' });
      await click('Профиль');
      await see('Test7');
      await click('Выйти');
      await fill('email', 'test@example.org');
      await fill('password', 'example');
      await click('Войти');
      await see('Кофе');
      console.log('Full UI OK');
    } catch (err) {
      throw err;
    }
  } finally {
    await browser.close();
  }
})().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
