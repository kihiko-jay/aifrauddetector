import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { refundsApi, type RefundItem } from '../api/client';
import styles from './Refunds.module.css';

const statusBadge = (status: string) => {
  const s = status.toLowerCase();
  if (s === 'approved' || s === 'refunded') return 'success';
  if (s === 'rejected' || s === 'failed') return 'danger';
  if (s === 'escalated') return 'warn';
  return 'muted';
};

export default function Refunds() {
  const [refunds, setRefunds] = useState<RefundItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('');

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    refundsApi
      .list({ status: statusFilter || undefined, limit: 100 })
      .then((data) => {
        if (!cancelled) setRefunds(data);
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Failed to load');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => { cancelled = true; };
  }, [statusFilter]);

  const formatCents = (cents: number) => `$${(cents / 100).toFixed(2)}`;
  const shortId = (id: string) => id.slice(0, 8);

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <h1 className={styles.title}>Refunds</h1>
        <div className={styles.filters}>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className={styles.select}
          >
            <option value="">All statuses</option>
            <option value="pending">Pending</option>
            <option value="approved">Approved</option>
            <option value="rejected">Rejected</option>
            <option value="escalated">Escalated</option>
            <option value="refunded">Refunded</option>
          </select>
        </div>
      </header>

      {error && <div className={styles.error}>{error}</div>}
      {loading ? (
        <div className={styles.loading}>Loading refunds…</div>
      ) : (
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>ID</th>
                <th>Order</th>
                <th>Amount</th>
                <th>Status</th>
                <th>Decision</th>
                <th>Risk</th>
                <th>Created</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {refunds.map((r) => (
                <tr key={r.id}>
                  <td className={styles.mono}>{shortId(r.id)}</td>
                  <td className={styles.mono}>{shortId(r.order_id)}</td>
                  <td>{formatCents(r.amount_cents)}</td>
                  <td>
                    <span className={styles.badge} data-variant={statusBadge(r.status)}>
                      {r.status}
                    </span>
                  </td>
                  <td>{r.decision ?? '—'}</td>
                  <td>
                    {r.risk_score != null ? (
                      <span className={r.risk_score >= 71 ? styles.riskHigh : r.risk_score >= 31 ? styles.riskMid : styles.riskLow}>
                        {r.risk_score}
                      </span>
                    ) : '—'}
                  </td>
                  <td>{new Date(r.created_at).toLocaleDateString()}</td>
                  <td>
                    <Link to={`/refunds/${r.id}`} className={styles.link}>View</Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {refunds.length === 0 && (
            <p className={styles.empty}>No refunds found.</p>
          )}
        </div>
      )}
    </div>
  );
}
