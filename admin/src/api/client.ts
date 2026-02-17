const API_BASE = import.meta.env.VITE_API_BASE || '';

function getToken(): string | null {
  return localStorage.getItem('access_token');
}

export async function api<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getToken();
  const headers: HeadersInit = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  };
  if (token) (headers as Record<string, string>)['Authorization'] = `Bearer ${token}`;

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (res.status === 401) {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    window.location.href = '/login';
    throw new Error('Unauthorized');
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(typeof err.detail === 'string' ? err.detail : JSON.stringify(err.detail));
  }
  if (res.status === 204 || res.headers.get('content-length') === '0') return undefined as T;
  return res.json();
}

export const authApi = {
  login: (email: string, password: string) =>
    api<{ access_token: string; refresh_token: string }>('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),
  me: () => api<{ id: string; email: string; full_name: string | null; role: string; is_active: boolean }>('/api/v1/auth/me'),
};

export interface RefundItem {
  id: string;
  order_id: string;
  user_id: string;
  amount_cents: number;
  currency: string;
  status: string;
  decision: string | null;
  decision_reason: string | null;
  risk_score: number | null;
  evaluation_id: string | null;
  created_at: string;
}

export interface RefundDetailItem extends RefundItem {
  evaluation: {
    id: string;
    final_score: number;
    decision: string;
    decision_reason: string | null;
    triggered_rules: Array<{ rule_key: string; rule_name: string; message: string; score_contribution: number }>;
    rule_contributions: Array<{ rule_key: string; weight: number; score_contribution: number; triggered: boolean }>;
    ml_score: number | null;
    ml_used: boolean;
    features_snapshot: Record<string, unknown> | null;
    created_at: string;
  } | null;
}

export const refundsApi = {
  list: (params?: { status?: string; skip?: number; limit?: number }) => {
    const sp = new URLSearchParams();
    if (params?.status) sp.set('status', params.status);
    if (params?.skip != null) sp.set('skip', String(params.skip));
    if (params?.limit != null) sp.set('limit', String(params.limit));
    const q = sp.toString();
    return api<RefundItem[]>(`/api/v1/refunds${q ? `?${q}` : ''}`);
  },
  get: (id: string) => api<RefundDetailItem>(`/api/v1/refunds/${id}`),
};

export interface FraudRule {
  id: string;
  rule_key: string;
  name: string;
  description: string | null;
  rule_type: string;
  config: Record<string, unknown>;
  weight: number;
  is_enabled: boolean;
  sort_order: number;
  created_at: string;
}

export const fraudApi = {
  listRules: () => api<FraudRule[]>('/api/v1/fraud/rules'),
  updateRule: (id: string, body: Partial<{ name: string; description: string; config: Record<string, unknown>; weight: number; is_enabled: boolean; sort_order: number }>) =>
    api<FraudRule>(`/api/v1/fraud/rules/${id}`, { method: 'PUT', body: JSON.stringify(body) }),
};

export interface RiskBucket {
  bucket: string;
  count: number;
  percentage: number;
}

export const analyticsApi = {
  riskDistribution: (days = 30) =>
    api<{ buckets: RiskBucket[]; total: number }>(`/api/v1/analytics/risk-distribution?days=${days}`),
};

export interface UserListItem {
  id: string;
  email: string;
  full_name: string | null;
  role: string;
  is_active: boolean;
}

export interface UserRiskProfile {
  user_id: string;
  refund_count_90d: number;
  order_count: number;
  chargeback_count: number;
  distinct_cards: number;
  last_refund_at: string | null;
  risk_summary: string;
}

export const usersApi = {
  list: () => api<UserListItem[]>('/api/v1/users'),
  create: (body: { email: string; password: string; full_name?: string; role: string }) =>
    api<UserListItem>('/api/v1/users', { method: 'POST', body: JSON.stringify(body) }),
  riskProfile: (userId: string) =>
    api<UserRiskProfile>(`/api/v1/users/${userId}/risk-profile`),
};
