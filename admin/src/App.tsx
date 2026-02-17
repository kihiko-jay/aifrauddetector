import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from './contexts/AuthContext';
import Layout from './components/Layout';
import Login from './pages/Login';
import Refunds from './pages/Refunds';
import RefundDetail from './pages/RefundDetail';
import FraudRules from './pages/FraudRules';
import Analytics from './pages/Analytics';
import Users from './pages/Users';
import UserRisk from './pages/UserRisk';

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { token } = useAuth();
  if (!token) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="/refunds" replace />} />
        <Route path="refunds" element={<Refunds />} />
        <Route path="refunds/:id" element={<RefundDetail />} />
        <Route path="fraud-rules" element={<FraudRules />} />
        <Route path="analytics" element={<Analytics />} />
        <Route path="users" element={<Users />} />
        <Route path="users/:userId/risk" element={<UserRisk />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
