const { chromium } = require('playwright'),
  assert = require('node:assert/strict');
(async () => {
  let browser = await chromium.launch({
    executablePath:
      process.env.CHROME_PATH ||
      'C:/Program Files/Google/Chrome/Application/chrome.exe',
    args: ['--disable-gpu'],
  });
  try {
    for (let width of [1280, 360]) {
      const p = await browser.newPage({
        viewport: { width, height: 840 },
        locale: 'ru-RU',
      });
      p.setDefaultTimeout(2800);
      const errors = [];
      p.on('pageerror', (err) => errors.push(err.message));
      await p.goto(
        require('node:url').pathToFileURL(
          require('node:path').resolve('docs/module7/prototype/index.html'),
        ).href,
      );
      let click = (name) =>
          p.getByRole('button', { name, exact: true }).first().click(),
        fill = (n, v) => p.locator('[name=' + n + ']').fill(v),
        see = (s) => p.getByText(s, { exact: true }).first().waitFor(),
        check = async () =>
          assert.equal(
            await p.evaluate(
              () => document.documentElement.scrollWidth > innerWidth,
            ),
            false,
          );
      await click('Создать аккаунт');
      await fill('email', 'wrong');
      await click('Зарегистрироваться');
      await see('Проверьте адрес почты.');
      await fill('email', 'test@example.org');
      await fill('username', 'Тест');
      await fill('password', 'example');
      await click('Зарегистрироваться');
      await see('Учебный профиль создан');
      await check();
      await click('Добавить операцию');
      await fill('description', 'Кофе');
      await fill('amount', '0');
      await click('Сохранить');
      assert.equal(await p.locator('[name=description]').inputValue(), 'Кофе');
      await see(
        'Введите от 0,01 до 999 999 999 999,99 ₽, до двух знаков после запятой.',
      );
      await fill('amount', '125,50');
      await click('Сохранить');
      await see('Кофе');
      await click('Все операции');
      await check();
      await p.selectOption('[name=category_filter]', 'food');
      assert.equal(await p.locator('.entry').count(), 2);
      await fill('start_date', '2026-03-03');
      await fill('end_date', '2026-03-01');
      await see('Конец периода раньше начала.');
      assert.equal(
        await p.locator('.entry').count(),
        0,
        'Invalid date range must hide stale results',
      );
      await click('Сбросить фильтры');
      assert.equal(await p.locator('.entry').count(), 4);
      await click('Цели');
      await click('Новая цель');
      await p.keyboard.press('Escape');
      assert.equal(await p.locator('dialog').isVisible(), false);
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
      await click('Профиль');
      await see('Тест');
      await click('Выйти');
      await click('Войти в деморежим');
      await see('Продукты');
      assert.deepEqual(errors, []);
      console.log(width, 'OK');
      await p.close();
    }
  } finally {
    await browser.close();
  }
})().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
