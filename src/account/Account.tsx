'use client';
import Link from 'next/link';
import {
  useState,
  useEffect,
  useRef,
  type FormEvent,
  type InputHTMLAttributes,
} from 'react';
import {
  categories,
  types,
  statuses,
  money,
  amount,
  request,
  Problem,
  type Goal,
  type Entry,
  type Progress,
  type Profile,
  type Summary,
} from './api';
import css from './account.module.css';
import Approvals from './Approvals';

type Failure = { field: string; message: string };
type Page = 'home' | 'entries' | 'goals' | 'profile' | 'requests';
type Action = 'entry' | 'goal' | Goal;
type Session = { api: string; token: string; logout: () => void };
const pages: Record<Page, string> = {
  home: 'Обзор',
  entries: 'Операции',
  goals: 'Цели',
  requests: 'Заявки',
  profile: 'Профиль',
};
const size = 10;
const date = (v: string) => new Date(v).toLocaleDateString('ru-RU');
function fieldError(e: unknown, form: HTMLFormElement): Failure {
  let field = e instanceof Problem ? e.field : '';
  if (e instanceof Problem && e.status === 409 && e.message.includes('email'))
    field = 'email';
  const el = form.elements.namedItem(field);
  if (el instanceof HTMLElement) el.focus();
  else field = '';
  return {
    field,
    message: e instanceof Error ? e.message : 'Повторите запрос.',
  };
}
function Input({
  name,
  label,
  error,
  ...props
}: InputHTMLAttributes<HTMLInputElement> & {
  name: string;
  label: string;
  error?: Failure;
}) {
  const invalid = error?.field === name;
  return (
    <label>
      {label}
      <input
        name={name}
        {...props}
        aria-invalid={invalid}
        aria-describedby={invalid ? 'error-' + name : undefined}
      />
      {invalid && (
        <span role="alert" id={'error-' + name}>
          {error.message}
        </span>
      )}
    </label>
  );
}
function choices(items: Record<string, string>) {
  return Object.entries(items).map(([v, t]) => (
    <option key={v} value={v}>
      {t}
    </option>
  ));
}

export default function Account({ api }: { api: string }) {
  const [token, setToken] = useState('');
  const [expired, setExpired] = useState(false);
  return (
    <div className={css.shell}>
      <main>
        <header>
          <Link href="/" aria-label="Finhance, локальный режим">
            <strong>
              Fin<span>hance</span>
            </strong>
          </Link>
          <Link href="/">Локальный режим ↗</Link>
        </header>
        {token ? (
          <Dashboard
            api={api}
            token={token}
            logout={() => setToken('')}
            expire={() => {
              setToken('');
              setExpired(true);
            }}
          />
        ) : (
          <Login
            api={api}
            expired={expired}
            enter={(value) => {
              setExpired(false);
              setToken(value);
            }}
          />
        )}
      </main>
    </div>
  );
}

function Login({
  api,
  enter,
  expired,
}: {
  api: string;
  enter: (token: string) => void;
  expired: boolean;
}) {
  const [register, setRegister] = useState(false);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState(
    expired ? 'Сеанс завершён. Войдите снова.' : '',
  );
  const [error, setError] = useState<Failure>();
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy) return;
    const form = e.currentTarget;
    const { email, password, username } = Object.fromEntries(
      new FormData(form),
    ) as Record<string, string>;
    setError(undefined);
    setBusy(true);
    try {
      if (new TextEncoder().encode(password).length > 72)
        throw new Problem(
          422,
          'Пароль не должен превышать 72 байта.',
          'password',
        );
      if (register) {
        await request(api + '/auth/register', '', {
          email,
          password,
          username: username.trim(),
        });
        setRegister(false);
        setNotice('Профиль создан. Войдите с указанной почтой.');
      } else {
        const data = await request<{ access_token: string }>(
          api + '/auth/login',
          '',
          new URLSearchParams({ username: email, password }),
        );
        enter(data.access_token);
      }
    } catch (err) {
      if (err instanceof Problem && err.field === 'username' && !register)
        err.field = 'email';
      setError(fieldError(err, form));
    } finally {
      setBusy(false);
    }
  }
  return (
    <article className={css.login}>
      <h1>{register ? 'Регистрация' : 'Вход в кабинет'}</h1>
      <p>
        Операции и цели этого профиля хранятся на сервере. Записи из браузера
        остаются в локальном режиме.
      </p>
      {notice && <p role="status">{notice}</p>}
      <form onSubmit={submit} aria-busy={busy}>
        <Input
          name="email"
          type="email"
          label="Электронная почта"
          autoComplete="email"
          required
          error={error}
        />
        {register && (
          <Input
            name="username"
            label="Имя пользователя"
            required
            autoComplete="username"
            error={error}
          />
        )}
        <Input
          key={String(register)}
          name="password"
          type="password"
          required
          label="Пароль"
          autoComplete={register ? 'new-password' : 'current-password'}
          error={error}
        />
        {error && !error.field && <span role="alert">{error.message}</span>}
        <button disabled={busy} className={css.primary}>
          {busy ? 'Подождите…' : register ? 'Зарегистрироваться' : 'Войти'}
        </button>
        <button
          type="button"
          disabled={busy}
          onClick={() => {
            setRegister(!register);
            setError(undefined);
            setNotice('');
          }}
        >
          {register ? 'Уже есть аккаунт' : 'Создать аккаунт'}
        </button>
      </form>
    </article>
  );
}
function Editor({
  action,
  session,
  close,
  saved,
  expire,
}: {
  action: Action;
  session: Session;
  close: () => void;
  saved: (msg: string) => void;
  expire: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const retry = useRef({ body: '', key: '' });
  const [error, setError] = useState<Failure>();
  const [busy, setBusy] = useState(false);
  const goal = action === 'goal',
    entry = action === 'entry';
  const name = goal ? 'target_amount' : 'amount';
  useEffect(() => {
    const el = dialog.current!;
    el.showModal();
    return () => el.close();
  }, []);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy) return;
    const form = e.currentTarget;
    const d = Object.fromEntries(new FormData(form)) as Record<string, string>;
    setBusy(true);
    setError(undefined);
    try {
      const payload: Record<string, string | number> = {};
      try {
        payload[name] = amount(d[name]);
      } catch (err) {
        throw new Problem(422, (err as Error).message, name);
      }
      if (entry) {
        payload.type = d.type;
        payload.category = d.category;
        if (d.date) payload.date = new Date(d.date).toISOString();
      }
      if (goal) {
        if (!d.title.trim())
          throw new Problem(422, 'Введите название цели.', 'title');
        payload.title = d.title.trim();
        if (d.target_date)
          payload.target_date = new Date(d.target_date).toISOString();
      }
      if (d.description?.trim()) payload.description = d.description.trim();
      const body = JSON.stringify(payload);
      if (retry.current.body !== body)
        retry.current = { body, key: crypto.randomUUID() };
      const path =
        typeof action === 'object'
          ? '/goals/' + action.id + '/contributions'
          : entry
            ? '/transactions/'
            : '/goals/';
      const result = await request<Goal | Entry>(
        session.api + path,
        session.token,
        payload,
        retry.current.key,
      );
      saved(
        entry
          ? 'Операция сохранена'
          : goal
            ? 'Цель создана'
            : 'status' in result && result.status === 'completed'
              ? 'Цель достигнута'
              : 'Взнос добавлен',
      );
    } catch (err) {
      if (err instanceof Problem && err.status === 401) {
        expire();
        return;
      }
      setError(fieldError(err, form));
    } finally {
      setBusy(false);
    }
  }
  return (
    <dialog
      ref={dialog}
      onCancel={(e) => {
        e.preventDefault();
        if (!busy) close();
      }}
      aria-labelledby="edit-title"
    >
      <h2 id="edit-title">
        {typeof action === 'object'
          ? 'Пополнить цель «' + action.title + '»'
          : entry
            ? 'Новая операция'
            : 'Новая цель'}
      </h2>
      <form onSubmit={submit}>
        <fieldset disabled={busy}>
          {entry && (
            <>
              <label>
                Тип<select name="type">{choices(types)}</select>
              </label>
              <label>
                Категория<select name="category">{choices(categories)}</select>
              </label>
            </>
          )}
          {goal && (
            <Input label="Название" name="title" required error={error} />
          )}
          <Input
            name={name}
            label={goal ? 'Целевая сумма, ₽' : 'Сумма, ₽'}
            inputMode="decimal"
            placeholder="0,00"
            required
            error={error}
          />
          {(entry || goal) && (
            <>
              <Input name="description" label="Описание" error={error} />
              <Input
                type="datetime-local"
                name={goal ? 'target_date' : 'date'}
                label={
                  goal
                    ? 'Срок (необязательно)'
                    : 'Дата и время (по умолчанию сейчас)'
                }
                error={error}
              />
            </>
          )}
          {error && !error.field && <span role="alert">{error.message}</span>}
          <div className={css.row}>
            <button className={css.primary}>
              {busy
                ? 'Сохраняем…'
                : goal
                  ? 'Создать цель'
                  : entry
                    ? 'Сохранить'
                    : 'Внести'}
            </button>
            <button type="button" onClick={close}>
              Отмена
            </button>
          </div>
        </fieldset>
      </form>
    </dialog>
  );
}

type Data = {
  entries?: Entry[];
  goals?: Goal[];
  progress?: Progress[];
  summary?: Summary;
  profile?: Profile;
};
async function load(
  page: Page,
  query: string,
  get: <T>(path: string) => Promise<T>,
): Promise<Data> {
  if (page === 'profile') return { profile: await get<Profile>('/users/me') };
  if (page === 'goals') {
    const [goals, progress] = await Promise.all([
      get<Goal[]>('/goals/?' + query),
      get<Progress[]>('/goals/progress'),
    ]);
    return { goals, progress };
  }
  if (page === 'home') {
    const [summary, entries] = await Promise.all([
      get<Summary>('/transactions/summary'),
      get<Entry[]>('/transactions/?limit=5'),
    ]);
    return { summary, entries };
  }
  return { entries: await get<Entry[]>('/transactions/?' + query) };
}
function Dashboard({
  api,
  token,
  logout,
  expire,
}: Session & { expire: () => void }) {
  const [page, setPage] = useState<Page>('home');
  const [reset, setReset] = useState(0);
  const [offset, setOffset] = useState(0);
  const [filters, setFilters] = useState<Record<string, string>>({});
  const [editor, setEditor] = useState<Action>();
  const [data, setData] = useState<Data>();
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');
  const [revision, setRevision] = useState(0);
  const expired = useRef(expire);
  useEffect(() => {
    expired.current = expire;
  }, [expire]);
  const invalid = !!(
    filters.start_date &&
    filters.end_date &&
    filters.start_date > filters.end_date
  );
  useEffect(() => {
    const controller = new AbortController();
    if (invalid || page === 'requests') return;
    const params = new URLSearchParams({
      skip: String(offset),
      limit: String(size + 1),
    });
    for (const [key, value] of Object.entries(filters)) {
      if (!value) continue;
      if (key === 'start_date' || key === 'end_date')
        params.set(
          key,
          new Date(
            value + (key === 'start_date' ? 'T00:00:00' : 'T23:59:59.999'),
          ).toISOString(),
        );
      else params.set(key, value);
    }
    load(page, params.toString(), <T,>(path: string) =>
      request<T>(api + path, token, undefined, undefined, controller.signal),
    )
      .then((result) => {
        if (!controller.signal.aborted) setData(result);
      })
      .catch((err) => {
        if (controller.signal.aborted) return;
        if (err instanceof Problem && err.status === 401) expired.current();
        else setError(err.message);
      });
    return () => controller.abort();
  }, [api, token, page, filters, offset, revision, invalid]);
  function refresh() {
    setError('');
    setData(undefined);
    setRevision((n) => n + 1);
  }
  function navigate(next: Page, msg = '') {
    setReset((r) => r + 1);
    setPage(next);
    setFilters({});
    setOffset(0);
    setNotice(msg);
    refresh();
  }
  const count = data?.entries?.length ?? data?.goals?.length ?? 0;
  const summary = data?.summary;
  return (
    <>
      <nav>
        {(Object.keys(pages) as Page[]).map((k) => (
          <button
            key={k}
            aria-current={page === k ? 'page' : undefined}
            onClick={() => navigate(k)}
          >
            {pages[k]}
          </button>
        ))}
        <button onClick={logout}>Выйти</button>
      </nav>
      {page === 'requests' ? (
        <Approvals api={api} token={token} expire={expire} />
      ) : (
        <>
          <div role="status">{notice}</div>
          <div className={css.row}>
            <h1>{pages[page]}</h1>
            {page !== 'profile' && (
              <button
                className={css.primary}
                onClick={() => setEditor(page === 'goals' ? 'goal' : 'entry')}
              >
                {page === 'goals' ? 'Новая цель' : 'Добавить операцию'}
              </button>
            )}
          </div>
          {(page === 'entries' || page === 'goals') && (
            <form
              key={reset}
              className={css.filters}
              onSubmit={(e) => e.preventDefault()}
              onChange={(e) => {
                setFilters(
                  Object.fromEntries(new FormData(e.currentTarget)) as Record<
                    string,
                    string
                  >,
                );
                setOffset(0);
                setNotice('');
                refresh();
              }}
            >
              {page === 'entries' ? (
                <>
                  <label>
                    Тип
                    <select name="type_filter">
                      <option value="">Все</option>
                      {choices(types)}
                    </select>
                  </label>
                  <label>
                    Категория
                    <select name="category_filter">
                      <option value="">Все</option>
                      {choices(categories)}
                    </select>
                  </label>
                  <Input name="start_date" label="С" type="date" />
                  <Input
                    name="end_date"
                    label="По"
                    type="date"
                    error={
                      invalid
                        ? {
                            field: 'end_date',
                            message: 'Конец периода раньше начала.',
                          }
                        : undefined
                    }
                  />
                </>
              ) : (
                <label>
                  Статус
                  <select name="status_filter">
                    <option value="">Все</option>
                    {choices(statuses)}
                  </select>
                </label>
              )}
              <button type="reset" onClick={() => navigate(page)}>
                Сбросить фильтры
              </button>
            </form>
          )}
          {!invalid &&
            (error ? (
              <article>
                <p role="alert">{error}</p>
                <button onClick={refresh}>Повторить</button>
              </article>
            ) : !data ? (
              <p role="status">Загружаем…</p>
            ) : (
              <>
                {summary && (
                  <div className={css.grid}>
                    {[
                      ['Баланс', summary.balance],
                      ['Доходы', summary.total_income],
                      ['Расходы', summary.total_expenses],
                    ].map(([label, value]) => (
                      <article key={label}>
                        <div>{label}</div>
                        <strong>{money(Number(value))}</strong>
                      </article>
                    ))}
                  </div>
                )}
                {data.entries && (
                  <article>
                    {summary && (
                      <div className={css.row}>
                        <h2>Последние операции</h2>
                        <button onClick={() => navigate('entries')}>
                          Все операции
                        </button>
                      </div>
                    )}
                    {!count && (
                      <p>Нет операций. Добавьте запись или измените фильтры.</p>
                    )}
                    {data.entries.slice(0, size).map((t) => (
                      <div key={t.id} className={css.entry}>
                        <div>
                          <b>{t.description || categories[t.category]}</b>
                          <p>
                            {categories[t.category]} · {date(t.date)}
                          </p>
                        </div>
                        <b>
                          {t.type === 'income' ? '+ ' : '− '}
                          {money(t.amount)}
                        </b>
                      </div>
                    ))}
                  </article>
                )}
                {data.goals && !count && (
                  <article>Нет целей для этой выборки.</article>
                )}
                {data.goals?.slice(0, size).map((g) => (
                  <article key={g.id}>
                    <div className={css.row}>
                      <h2>{g.title}</h2>
                      <b>{statuses[g.status]}</b>
                    </div>
                    <p>
                      {g.description}{' '}
                      {g.target_date && 'до ' + date(g.target_date)}
                    </p>
                    <progress
                      aria-label={'Прогресс ' + g.title}
                      value={
                        data.progress?.find((x) => x.goal_id === g.id)
                          ?.progress_percentage ??
                        (g.current_amount / g.target_amount) * 100
                      }
                      max={100}
                    />
                    <div className={css.row}>
                      {money(g.current_amount)} из {money(g.target_amount)}
                      {g.status === 'active' && (
                        <button onClick={() => setEditor(g)}>Пополнить</button>
                      )}
                    </div>
                  </article>
                ))}
                {data.profile && (
                  <article>
                    <h2>{data.profile.username}</h2>
                    <p>{data.profile.email}</p>
                  </article>
                )}
                {(offset > 0 || count > size) && (
                  <div className={css.row}>
                    {[-1, 1].map((n) => (
                      <button
                        key={n}
                        disabled={n === 1 ? count <= size : !offset}
                        onClick={() => {
                          setOffset(offset + size * n);
                          refresh();
                        }}
                      >
                        {n === 1 ? 'Далее' : 'Назад'}
                      </button>
                    ))}
                  </div>
                )}
              </>
            ))}
          {editor && (
            <Editor
              action={editor}
              session={{ api, token, logout }}
              close={() => setEditor(undefined)}
              expire={expire}
              saved={(msg) => {
                setEditor(undefined);
                navigate(page, msg);
              }}
            />
          )}
        </>
      )}
    </>
  );
}
