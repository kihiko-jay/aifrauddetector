import { useState, useEffect } from 'react';
import { fraudApi, type FraudRule } from '../api/client';
import styles from './FraudRules.module.css';

export default function FraudRules() {
  const [rules, setRules] = useState<FraudRule[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [updating, setUpdating] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    fraudApi
      .listRules()
      .then(setRules)
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const toggleEnabled = (r: FraudRule) => {
    setUpdating(r.id);
    fraudApi
      .updateRule(r.id, { is_enabled: !r.is_enabled })
      .then((updated) => {
        setRules((prev) => prev.map((x) => (x.id === updated.id ? updated : x)));
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Update failed'))
      .finally(() => setUpdating(null));
  };

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <h1 className={styles.title}>Fraud Rules</h1>
        <p className={styles.subtitle}>Configure rule weights and enable/disable from DB</p>
      </header>

      {error && (
        <div className={styles.error} onClick={() => setError('')}>
          {error}
        </div>
      )}
      {loading ? (
        <div className={styles.loading}>Loading rules…</div>
      ) : (
        <div className={styles.grid}>
          {rules.map((r) => (
            <div key={r.id} className={styles.card}>
              <div className={styles.cardHeader}>
                <span className={styles.ruleKey}>{r.rule_key}</span>
                <label className={styles.toggle}>
                  <input
                    type="checkbox"
                    checked={r.is_enabled}
                    onChange={() => toggleEnabled(r)}
                    disabled={updating === r.id}
                  />
                  <span>{r.is_enabled ? 'On' : 'Off'}</span>
                </label>
              </div>
              <h3 className={styles.ruleName}>{r.name}</h3>
              {r.description && <p className={styles.description}>{r.description}</p>}
              <dl className={styles.meta}>
                <dt>Type</dt>
                <dd>{r.rule_type}</dd>
                <dt>Weight</dt>
                <dd>{r.weight}</dd>
                <dt>Sort</dt>
                <dd>{r.sort_order}</dd>
              </dl>
              {r.config && Object.keys(r.config).length > 0 && (
                <pre className={styles.config}>{JSON.stringify(r.config, null, 2)}</pre>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
