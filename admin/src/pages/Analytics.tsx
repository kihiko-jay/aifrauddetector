import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { analyticsApi, type RiskBucket } from '../api/client';
import styles from './Analytics.module.css';

export default function Analytics() {
  const [buckets, setBuckets] = useState<RiskBucket[]>([]);
  const [total, setTotal] = useState(0);
  const [days, setDays] = useState(30);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    analyticsApi
      .riskDistribution(days)
      .then((data) => {
        if (!cancelled) {
          setBuckets(data.buckets);
          setTotal(data.total);
        }
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Failed to load');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => { cancelled = true; };
  }, [days]);

  const variant = (bucket: string) => {
    if (bucket === '0-30') return 'low';
    if (bucket === '31-70') return 'mid';
    if (bucket === '71-100') return 'high';
    return 'muted';
  };

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <h1 className={styles.title}>Risk distribution</h1>
        <p className={styles.subtitle}>
          Refund evaluations by risk score bucket (last{' '}
          <select
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
            className={styles.select}
          >
            <option value={7}>7</option>
            <option value={30}>30</option>
            <option value={90}>90</option>
          </select>{' '}
          days)
        </p>
      </header>

      {error && <div className={styles.error}>{error}</div>}
      {loading ? (
        <div className={styles.loading}>Loading…</div>
      ) : (
        <>
          <div className={styles.summary}>
            <span className={styles.totalLabel}>Total evaluations</span>
            <span className={styles.totalValue}>{total}</span>
          </div>
          <div className={styles.chart}>
            {buckets.map((b) => (
              <div
                key={b.bucket}
                className={styles.barWrap}
                data-variant={variant(b.bucket)}
              >
                <div
                  className={styles.bar}
                  style={{ height: total ? `${(b.count / total) * 100}%` : 0 }}
                  title={`${b.bucket}: ${b.count} (${b.percentage}%)`}
                />
                <div className={styles.barLabel}>
                  <span className={styles.barBucket}>{b.bucket}</span>
                  <span className={styles.barCount}>{b.count}</span>
                  <span className={styles.barPct}>{b.percentage}%</span>
                </div>
              </div>
            ))}
          </div>
          <div className={styles.legend}>
            <span data-variant="low">0–30 Approve</span>
            <span data-variant="mid">31–70 Review</span>
            <span data-variant="high">71–100 Reject</span>
          </div>
          <p className={styles.hint}>
            View user-level risk: go to Refunds → open a refund → use User ID in{' '}
            <Link to="/users/__id__/risk" className={styles.link}>
              User risk profile
            </Link>{' '}
            (replace <code>__id__</code> with the user UUID).
          </p>
        </>
      )}
    </div>
  );
}
