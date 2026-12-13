import { useEffect, useRef, useState, type FormEvent } from 'react';
import { amount, money, Problem, request } from './api';
import css from './account.module.css';

const labels = {
  pending: 'На согласовании',
  approved: 'Одобрено',
  rejected: 'Отклонено',
};
type Status = keyof typeof labels;
type Card = {
  id: number;
  title: string;
  author: string;
  reviewer: string;
  amount: number;
  incoming: boolean;
  status: Status;
  created_at: string;
};
type Notice = {
  event_id: number;
  request_id: number;
  title: string;
  status: Status;
};
type Props = { api: string; token: string; expire: () => void };
function day(d: Date) {
  return new Date(+d - d.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 10);
}
export default function Approvals({ api, token, expire }: Props) {
  const [rows, setRows] = useState<Card[]>();
  const [events, setEvents] = useState<Notice[]>([]);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);
  const [revision, setRevision] = useState(0);
  const [editing, setEditing] = useState(false);
  const [from, setFrom] = useState(() =>
    day(new Date(new Date().getFullYear(), new Date().getMonth(), 1)),
  );
  const [to, setTo] = useState(() => day(new Date()));
  const [field, setField] = useState('');
  const [feedError, setFeedError] = useState('');
  const attempts = useRef(new Map<string, string>());
  const invalid = !!(from && to && from > to);
  const reload = () => setRevision((n) => n + 1);
  useEffect(() => {
    if (invalid) return;
    const c = new AbortController();
    const params = new URLSearchParams();
    if (from)
      params.set('start_date', new Date(from + 'T00:00:00').toISOString());
    if (to)
      params.set('end_date', new Date(to + 'T23:59:59.999').toISOString());
    let timer: ReturnType<typeof setTimeout>;
    async function update() {
      try {
        const [list, feed] = await Promise.all([
          request<Card[]>(
            api + '/expense-requests/?' + params,
            token,
            undefined,
            undefined,
            c.signal,
          ),
          request<Notice[]>(
            api + '/notifications/',
            token,
            undefined,
            undefined,
            c.signal,
          ),
        ]);
        if (c.signal.aborted) return;
        setRows(list);
        setEvents(feed);
        setFeedError('');
      } catch (err) {
        if (c.signal.aborted) return;
        if (err instanceof Problem && err.status === 401) {
          expire();
          return;
        }
        setFeedError('Не удалось обновить заявки. Повторяем подключение…');
      }
      if (!c.signal.aborted) timer = setTimeout(update, 3500);
    }
    update();
    return () => {
      clearTimeout(timer);
      c.abort();
    };
  }, [api, token, expire, from, to, invalid, revision]);
  async function send(path: string, body: object, form?: HTMLFormElement) {
    if (busy) return;
    setError('');
    setNotice('');
    setBusy(true);
    const fingerprint = path + JSON.stringify(body);
    try {
      const key = attempts.current.get(fingerprint) || crypto.randomUUID();
      attempts.current.set(fingerprint, key);
      const result = await request<Card>(api + path, token, body, key);
      attempts.current.delete(fingerprint);
      setNotice('Заявка №' + result.id + ' · ' + labels[result.status]);
      if (form) {
        form.reset();
        setEditing(false);
        const created = day(new Date(result.created_at));
        if (from && from > created) setFrom(created);
        if (to && to < created) setTo(created);
      }
      setRows(undefined);
      reload();
    } catch (err) {
      if (err instanceof Problem && err.status === 401) {
        expire();
        return;
      }
      if (form && err instanceof Problem && [404, 409].includes(err.status))
        setField('reviewer');
      setError(err instanceof Error ? err.message : 'Ошибка отправки');
    } finally {
      setBusy(false);
    }
  }
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const d = Object.fromEntries(new FormData(form)) as Record<string, string>;
    let value: number;
    try {
      value = amount(d.amount);
    } catch (err) {
      setError((err as Error).message);
      setField('amount');
      return;
    }
    setField('');
    send(
      '/expense-requests/',
      { title: d.title.trim(), amount: value, reviewer: d.reviewer.trim() },
      form,
    );
  }
  return (
    <>
      <div role="status">{notice}</div>
      <div className={css.row}>
        <h1>Заявки на расходы</h1>
        <button
          className={css.primary}
          disabled={busy}
          onClick={() => {
            setEditing(!editing);
            setError('');
            setField('');
          }}
        >
          {editing ? 'Закрыть форму' : 'Новая заявка'}
        </button>
      </div>
      {editing && (
        <article>
          <h2>Планируемый расход</h2>
          <p>
            Одобрение не списывает деньги. После покупки добавьте операцию
            отдельно.
          </p>
          <form onSubmit={submit}>
            <fieldset disabled={busy}>
              <label>
                Назначение
                <input
                  name="title"
                  required
                  maxLength={120}
                  pattern=".*\S.*"
                  placeholder="Например, ремонт ноутбука"
                />
              </label>
              <div className={css.grid}>
                <label>
                  Сумма, ₽
                  <input
                    name="amount"
                    required
                    inputMode="decimal"
                    aria-invalid={field === 'amount'}
                  />
                  {field === 'amount' && <span role="alert">{error}</span>}
                </label>
                <label>
                  Имя согласующего
                  <input
                    name="reviewer"
                    required
                    pattern=".*\S.*"
                    placeholder="Имя из профиля"
                    aria-invalid={field === 'reviewer'}
                  />
                  {field === 'reviewer' && <span role="alert">{error}</span>}
                </label>
              </div>
              <button className={css.primary}>
                {busy ? 'Отправляем…' : 'Отправить на согласование'}
              </button>
            </fieldset>
          </form>
        </article>
      )}
      {error && !field && <p role="alert">{error}</p>}
      {feedError && <p role="alert">{feedError}</p>}
      <article>
        <h2>Уведомления</h2>
        <div aria-live="polite">
          {!events.length
            ? 'Пока нет доставленных уведомлений'
            : events.slice(0, 4).map((n) => (
                <div key={n.event_id}>
                  №{n.request_id} · {n.title} — <b>{labels[n.status]}</b>
                </div>
              ))}
        </div>
      </article>
      <article>
        <div className={css.row}>
          <h2>Отчёт за период</h2>
          <button onClick={reload}>Обновить</button>
        </div>
        <p>Ваши и назначенные вам заявки по дате подачи</p>
        <div className={css.grid}>
          <label>
            Начало периода
            <input
              type="date"
              value={from}
              onChange={(e) => {
                setFrom(e.target.value);
                setRows(undefined);
              }}
            />
          </label>
          <label>
            Конец периода
            <input
              type="date"
              value={to}
              onChange={(e) => {
                setTo(e.target.value);
                setRows(undefined);
              }}
            />
          </label>
        </div>
        {invalid ? (
          <span role="alert">Конец периода раньше начала.</span>
        ) : !rows ? (
          <p role="status">Загружаем…</p>
        ) : (
          <div className={css.grid}>
            {(Object.keys(labels) as Status[]).map((status) => {
              const group = rows.filter((r) => r.status === status);
              return (
                <article key={status}>
                  <div>
                    {labels[status]} · {group.length}
                  </div>
                  <strong>
                    {money(
                      group.reduce(
                        (sum, r) => sum + Math.round(r.amount * 100),
                        0,
                      ) / 100,
                    )}
                  </strong>
                </article>
              );
            })}
          </div>
        )}
      </article>
      {!invalid && rows && (
        <>
          <h2>Заявки за период · {rows.length}</h2>
          {!rows.length && <p>За эти даты заявок нет.</p>}
          {rows.map((r) => (
            <article key={r.id}>
              <div className={css.row}>
                <h2>
                  №{r.id} · {r.title}
                </h2>
                <strong>{money(r.amount)}</strong>
              </div>
              <p>
                {new Date(r.created_at).toLocaleDateString('ru-RU')} ·{' '}
                {r.incoming ? 'Входящая' : 'Исходящая'} · {r.author} →{' '}
                {r.reviewer}
              </p>
              <div className={css.row}>
                <b>{labels[r.status]}</b>
                {r.incoming && r.status === 'pending' && (
                  <div className={css.row}>
                    {(['approved', 'rejected'] as const).map((s) => (
                      <button
                        key={s}
                        disabled={busy || editing}
                        className={s === 'approved' ? css.primary : undefined}
                        onClick={() =>
                          send('/expense-requests/' + r.id + '/decisions', {
                            status: s,
                          })
                        }
                      >
                        {s === 'approved' ? 'Одобрить' : 'Отклонить'}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </article>
          ))}
        </>
      )}
    </>
  );
}
