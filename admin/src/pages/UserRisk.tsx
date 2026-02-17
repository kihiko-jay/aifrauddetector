import { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { usersApi, type UserRiskProfile } from '../api/client';
import styles from './UserRisk.module.css';

export default function UserRisk() {
  const { userId } = useParams<{ userId: string }>();
  const [profile, setProfile] = useState<UserRiskProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!userId || userId === '__id__') {
      setLoading(false);
      setError('Provide a user ID in the URL (e.g. /users/550e8400-e29b-41d4-a716-446655440000/risk)');
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError('');
    usersApi
      .riskProfile(userId)
      .then((data) => {
        if (!cancelled) setProfile(data);
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Failed to load');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => { cancelled = true; };
  }, [userId]);

  if (userId === '__id__') {
    return (
      <div className={styles.page}>
        <h1 className={styles.title}>User risk profile</h1>
        <p className={styles.subtitle}>
          Open a refund from <Link to="/refunds" className={styles.link}>Refunds</Link>, copy the User ID, then visit:{' '}
          <code>/users/&lt;user-uuid&gt;/risk</code>
        </p>
      </div>
    );
  }

  if (loading) return <div className={styles.loading}>Loading…</div>;
  if (error) return <div className={styles.error}>{error}</div>;
  if (!profile) return <div className={styles.error}>Profile not found</div>;

  const summaryVariant =
    profile.risk_summary.toLowerCase().includes('elevated') ? 'high' :
    profile.risk_summary.toLowerCase().includes('moderate') ? 'mid' : 'low';

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <Link to="/refunds" className={styles.back}>← Refunds</Link>
        <h1 className={styles.title}>User risk profile</h1>
        <p className={styles.mono}>{profile.user_id}</p>
      </header>

      <div className={styles.summary} data-variant={summaryVariant}>
        <span className={styles.summaryLabel}>Risk summary</span>
        <span className={styles.summaryValue}>{profile.risk_summary}</span>
      </div>

      <section className={styles.section}>
        <h2 className={styles.sectionTitle}>Metrics</h2>
        <dl className={styles.dl}>
          <dt>Refunds (90 days)</dt>
          <dd>{profile.refund_count_90d}</dd>
          <dt>Total orders</dt>
          <dd>{profile.order_count}</dd>
          <dt>Chargebacks</dt>
          <dd>{profile.chargeback_count}</dd>
          <dt>Distinct cards</dt>
          <dd>{profile.distinct_cards}</dd>
          <dt>Last refund at</dt>
          <dd>{profile.last_refund_at ? new Date(profile.last_refund_at).toLocaleString() : '—'}</dd>
        </dl>
      </section>
    </div>
  );
}
