import { useState, useEffect, FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { usersApi, type UserListItem } from '../api/client';
import styles from './Users.module.css';

export default function Users() {
  const [users, setUsers] = useState<UserListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showAddForm, setShowAddForm] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [full_name, setFullName] = useState('');
  const [role, setRole] = useState<'user' | 'admin' | 'support'>('user');
  const [submitError, setSubmitError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const load = () => {
    setLoading(true);
    usersApi
      .list()
      .then(setUsers)
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSubmitError('');
    setSubmitting(true);
    try {
      await usersApi.create({
        email,
        password,
        full_name: full_name.trim() || undefined,
        role,
      });
      setShowAddForm(false);
      setEmail('');
      setPassword('');
      setFullName('');
      setRole('user');
      load();
    } catch (err) {
      setSubmitError(err instanceof Error ? err.message : 'Create failed');
    } finally {
      setSubmitting(false);
    }
  };

  const shortId = (id: string) => id.slice(0, 8);

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <h1 className={styles.title}>Users</h1>
        <button
          type="button"
          className={styles.btnPrimary}
          onClick={() => {
            setShowAddForm(!showAddForm);
            setSubmitError('');
          }}
        >
          {showAddForm ? 'Cancel' : 'Add user'}
        </button>
      </header>

      {error && (
        <div className={styles.error} onClick={() => setError('')}>
          {error}
        </div>
      )}

      {showAddForm && (
        <form onSubmit={handleSubmit} className={styles.form}>
          {submitError && <div className={styles.error}>{submitError}</div>}
          <div className={styles.formRow}>
            <label className={styles.label}>
              Email
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className={styles.input}
                required
                autoComplete="email"
              />
            </label>
            <label className={styles.label}>
              Password
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className={styles.input}
                required
                autoComplete="new-password"
              />
            </label>
          </div>
          <div className={styles.formRow}>
            <label className={styles.label}>
              Full name (optional)
              <input
                type="text"
                value={full_name}
                onChange={(e) => setFullName(e.target.value)}
                className={styles.input}
              />
            </label>
            <label className={styles.label}>
              Role
              <select
                value={role}
                onChange={(e) => setRole(e.target.value as 'user' | 'admin' | 'support')}
                className={styles.select}
              >
                <option value="user">user</option>
                <option value="admin">admin</option>
                <option value="support">support</option>
              </select>
            </label>
          </div>
          <button type="submit" className={styles.btnPrimary} disabled={submitting}>
            {submitting ? 'Creating…' : 'Create user'}
          </button>
        </form>
      )}

      {loading ? (
        <div className={styles.loading}>Loading users…</div>
      ) : (
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>ID</th>
                <th>Email</th>
                <th>Full name</th>
                <th>Role</th>
                <th>Active</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id}>
                  <td className={styles.mono}>{shortId(u.id)}</td>
                  <td>{u.email}</td>
                  <td>{u.full_name ?? '—'}</td>
                  <td>
                    <span className={styles.badge} data-variant="muted">
                      {u.role}
                    </span>
                  </td>
                  <td>
                    <span className={styles.badge} data-variant={u.is_active ? 'success' : 'danger'}>
                      {u.is_active ? 'Yes' : 'No'}
                    </span>
                  </td>
                  <td>
                    <Link to={`/users/${u.id}/risk`} className={styles.link}>
                      Risk
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {users.length === 0 && (
            <p className={styles.empty}>No users found.</p>
          )}
        </div>
      )}
    </div>
  );
}
