import { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { refundsApi, type RefundDetailItem } from '../api/client';
import styles from './RefundDetail.module.css';

export default function RefundDetail() {
  const { id } = useParams<{ id: string }>();
  const [refund, setRefund] = useState<RefundDetailItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!id) return;
    let cancelled = false;
    setLoading(true);
    refundsApi
      .get(id)
      .then((data) => {
        if (!cancelled) setRefund(data);
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Failed to load');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => { cancelled = true; };
  }, [id]);

  if (loading) return <div className={styles.loading}>Loading…</div>;
  if (error) return <div className={styles.error}>{error}</div>;
  if (!refund) return <div className={styles.error}>Refund not found</div>;

  const ev = refund.evaluation;
  const formatCents = (c: number) => `$${(c / 100).toFixed(2)}`;

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <Link to="/refunds" className={styles.back}>← Refunds</Link>
        <h1 className={styles.title}>Refund {refund.id.slice(0, 8)}</h1>
      </header>

      <section className={styles.section}>
        <h2 className={styles.sectionTitle}>Details</h2>
        <dl className={styles.dl}>
          <dt>Order ID</dt>
          <dd className={styles.mono}>{refund.order_id}</dd>
          <dt>User ID</dt>
          <dd>
            <Link to={`/users/${refund.user_id}/risk`} className={styles.link}>
              {refund.user_id}
            </Link>
          </dd>
          <dt>Amount</dt>
          <dd>{formatCents(refund.amount_cents)} {refund.currency}</dd>
          <dt>Status</dt>
          <dd>{refund.status}</dd>
          <dt>Decision</dt>
          <dd>{refund.decision ?? '—'}</dd>
          <dt>Decision reason</dt>
          <dd>{refund.decision_reason ?? '—'}</dd>
          <dt>Risk score</dt>
          <dd>{refund.risk_score ?? '—'}</dd>
          <dt>Created</dt>
          <dd>{new Date(refund.created_at).toLocaleString()}</dd>
        </dl>
      </section>

      {ev && (
        <>
          <section className={styles.section}>
            <h2 className={styles.sectionTitle}>Evaluation</h2>
            <dl className={styles.dl}>
              <dt>Final score</dt>
              <dd className={ev.final_score >= 71 ? styles.scoreHigh : ev.final_score >= 31 ? styles.scoreMid : styles.scoreLow}>
                {ev.final_score}
              </dd>
              <dt>Decision</dt>
              <dd>{ev.decision}</dd>
              <dt>Decision reason</dt>
              <dd>{ev.decision_reason ?? '—'}</dd>
              <dt>ML used</dt>
              <dd>{ev.ml_used ? `Yes (${ev.ml_score != null ? (ev.ml_score * 100).toFixed(1) : '?'}%)` : 'No'}</dd>
            </dl>
          </section>

          {ev.triggered_rules && ev.triggered_rules.length > 0 && (
            <section className={styles.section}>
              <h2 className={styles.sectionTitle}>Triggered rules</h2>
              <ul className={styles.ruleList}>
                {ev.triggered_rules.map((rule, i) => (
                  <li key={i} className={styles.ruleItem}>
                    <strong>{rule.rule_name}</strong> ({rule.rule_key}): {rule.message}
                    {rule.score_contribution > 0 && (
                      <span className={styles.ruleScore}> +{rule.score_contribution}</span>
                    )}
                  </li>
                ))}
              </ul>
            </section>
          )}

          {ev.rule_contributions && ev.rule_contributions.length > 0 && (
            <section className={styles.section}>
              <h2 className={styles.sectionTitle}>Rule contributions</h2>
              <table className={styles.table}>
                <thead>
                  <tr>
                    <th>Rule</th>
                    <th>Weight</th>
                    <th>Contribution</th>
                    <th>Triggered</th>
                  </tr>
                </thead>
                <tbody>
                  {ev.rule_contributions.map((r, i) => (
                    <tr key={i}>
                      <td className={styles.mono}>{r.rule_key}</td>
                      <td>{r.weight}</td>
                      <td>{r.score_contribution}</td>
                      <td>{r.triggered ? 'Yes' : 'No'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>
          )}
        </>
      )}
    </div>
  );
}
