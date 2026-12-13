import Account from '@/src/account/Account';

export const dynamic = 'force-dynamic';

export default function AccountPage() {
  const api =
    process.env.FINHANCE_API_URL ||
    'http://127.0.0.1:' + (process.env.BACKEND_PORT || '8000') + '/api/v1';
  return <Account api={api.replace(/\/$/, '')} />;
}
