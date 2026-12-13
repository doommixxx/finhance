export const categories = {
  food: 'Еда',
  transport: 'Транспорт',
  entertainment: 'Развлечения',
  health: 'Здоровье',
  education: 'Образование',
  shopping: 'Покупки',
  bills: 'Счета',
  salary: 'Зарплата',
  freelance: 'Фриланс',
  investment: 'Инвестиции',
  other: 'Другое',
};
export const types = { expense: 'Расход', income: 'Доход' };
export const statuses = {
  active: 'Активна',
  paused: 'На паузе',
  completed: 'Достигнута',
  cancelled: 'Отменена',
};
export type Profile = { email: string; username: string };
export type Summary = {
  balance: number;
  total_income: number;
  total_expenses: number;
  transaction_count: number;
};
export type Entry = {
  id: number;
  date: string;
  description: string | null;
  amount: number;
  type: keyof typeof types;
  category: keyof typeof categories;
};
export type Goal = {
  id: number;
  title: string;
  description: string | null;
  target_amount: number;
  current_amount: number;
  status: keyof typeof statuses;
  target_date: string | null;
};
export type Progress = { goal_id: number; progress_percentage: number };
export const money = (value: number) =>
  value.toLocaleString('ru-RU', { style: 'currency', currency: 'RUB' });
export function amount(value: string) {
  const s = value.trim().replace(',', '.');
  if (
    !/^\d+(\.\d{1,2})?$/.test(s) ||
    Number(s) < 0.01 ||
    Number(s) > 999999999999.99
  )
    throw new Error(
      'Введите от 0,01 до 999 999 999 999,99 ₽ с точностью до копейки.',
    );
  return Number(s);
}
export class Problem extends Error {
  constructor(
    public status: number,
    detail: string,
    public field = '',
  ) {
    super(detail);
  }
}
export function translate(status: number, detail: string) {
  const messages: Record<number, string> = {
    400: 'Проверьте параметры запроса.',
    401: 'Войдите снова.',
    403: 'Нет доступа к этой записи.',
    404: 'Запись уже недоступна.',
    409: 'Конфликт данных. Проверьте введённые значения.',
    422: 'Проверьте значение поля.',
  };
  const field = detail.match(/^body\.(\w+):/)?.[1] || '';
  let message =
    messages[status] || 'Сервис временно недоступен. Повторите попытку позже.';
  if (status < 500 && /[а-яё]/i.test(detail) && !field) message = detail;
  else if (
    field === 'email' ||
    (field === 'username' && detail.includes('email'))
  )
    message = 'Проверьте адрес почты.';
  else if (field === 'amount' || field === 'target_amount')
    message = 'Введите положительную сумму с точностью до копейки.';
  else if (field === 'password')
    message = 'Проверьте пароль. Допускается от 1 до 72 байт.';
  else if (field === 'title' || field === 'username')
    message = 'Введите текст, содержащий не только пробелы.';
  return new Problem(status, message, field);
}
export async function request<T>(
  url: string,
  token: string,
  body?: object,
  key?: string,
  signal?: AbortSignal,
): Promise<T> {
  const headers = new Headers();
  if (token) headers.set('Authorization', 'Bearer ' + token);
  if (key) headers.set('Idempotency-Key', key);
  const encoded = body instanceof URLSearchParams;
  if (body && !encoded) headers.set('Content-Type', 'application/json');
  const controller = new AbortController();
  const abort = () => controller.abort();
  signal?.addEventListener('abort', abort);
  const timer = setTimeout(abort, 15000);
  try {
    const response = await fetch(url, {
      headers,
      method: body ? 'POST' : 'GET',
      signal: controller.signal,
      cache: 'no-store',
      body: encoded ? body : JSON.stringify(body),
    });
    const data = await response.json();
    if (!response.ok)
      throw translate(
        response.status,
        typeof data?.detail === 'string' ? data.detail : '',
      );
    return data;
  } catch (error) {
    if (error instanceof Problem) throw error;
    throw new Problem(
      0,
      'Не удалось получить ответ. Проверьте подключение к API и повторите запрос.',
    );
  } finally {
    clearTimeout(timer);
    signal?.removeEventListener('abort', abort);
  }
}
