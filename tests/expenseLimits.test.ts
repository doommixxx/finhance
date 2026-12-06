import { describe, expect, it } from 'vitest';
import {
  expenseLimitPeriodKey,
  isExpenseLimitBackup,
  validateExpenseLimit,
} from '../app/expenseLimits';

const limit = { category: 'Еда', month: 11, year: 2026, amount: 100 };

describe('validateExpenseLimit', () => {
  it.each([100, 0.25])('accepts positive amount %s', (amount) => {
    expect(validateExpenseLimit({ ...limit, amount })).toBeNull();
  });
  it.each([0, -1, NaN, Infinity, -Infinity])('rejects amount %s', (amount) => {
    expect(validateExpenseLimit({ ...limit, amount })).toBe(
      'Введите сумму больше нуля.',
    );
  });
  it('rejects unknown category', () => {
    expect(validateExpenseLimit({ ...limit, category: 'unknown' })).toBe(
      'Выберите категорию.',
    );
  });
  it.each([
    [1, 1],
    [12, 9999],
  ])('accepts boundary month %i and year %i', (month, year) => {
    expect(validateExpenseLimit({ ...limit, month, year })).toBeNull();
  });
  it.each([
    [0, 2026],
    [13, 2026],
    [1.5, 2026],
    [1, 0],
    [1, 10000],
    [1, 2026.5],
  ])('rejects invalid month %s or year %s', (month, year) => {
    expect(validateExpenseLimit({ ...limit, month, year })).toBe(
      'Укажите месяц и год от 1 до 9999.',
    );
  });
});

describe('expenseLimitPeriodKey', () => {
  it('uses category, month and year but not amount', () => {
    const key = expenseLimitPeriodKey(limit);
    const changedAmount = { ...limit, amount: 999 };
    expect(expenseLimitPeriodKey(changedAmount)).toBe(key);
    expect(expenseLimitPeriodKey({ ...limit, month: 12 })).not.toBe(key);
    expect(expenseLimitPeriodKey({ ...limit, year: 2027 })).not.toBe(key);
    expect(expenseLimitPeriodKey({ ...limit, category: 'Транспорт' })).not.toBe(
      key,
    );
  });
});

describe('isExpenseLimitBackup', () => {
  const first = { ...limit, id: 1 };
  const second = { ...limit, id: 2, month: 12 };
  it('accepts valid and empty backups', () => {
    expect(isExpenseLimitBackup([first, second])).toBe(true);
    expect(isExpenseLimitBackup([])).toBe(true);
  });
  it.each([null, {}, 'bad'])('rejects non-array data', (data) => {
    expect(isExpenseLimitBackup(data)).toBe(false);
  });
  it('rejects repeated IDs and periods', () => {
    expect(isExpenseLimitBackup([first, { ...second, id: 1 }])).toBe(false);
    expect(isExpenseLimitBackup([first, { ...first, id: 2 }])).toBe(false);
  });
  it.each([null, { ...first, id: NaN }, { ...first, amount: 0 }])(
    'rejects invalid records',
    (record) => {
      expect(isExpenseLimitBackup([record])).toBe(false);
    },
  );
});
