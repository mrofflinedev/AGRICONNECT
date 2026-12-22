import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import Navbar from './components/Navbar';
import HomePage from './pages/HomePage';
import RegisterPage from './pages/auth/RegisterPage';
import LoginPage from './pages/auth/LoginPage';
import ProfileKYCPage from './pages/auth/ProfileKYCPage';
import AdminPortalPage from './pages/dashboards/AdminPortalPage';
import MarketplacePage from './pages/marketplace/MarketplacePage';
import OrdersEscrowPage from './pages/marketplace/OrdersEscrowPage';
import AdvisoryPage from './pages/advisory/AdvisoryPage';
import ChatPage from './pages/messaging/ChatPage';

const ADMIN_ROLES = ['SUPER_ADMIN', 'REGIONAL_ADMIN', 'COUNTY_ADMIN', 'SUBCOUNTY_ADMIN'];

function ProtectedRoute({ children }) {
  const { user } = useAuth();
  if (!user) return <Navigate to="/login" replace />;
  return children;
}

function AdminRoute({ children }) {
  const { user } = useAuth();
  if (!user || !ADMIN_ROLES.includes(user.role)) {
    return <Navigate to="/login" replace />;
  }
  return children;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <div className="app-container">
          <Navbar />
          <main className="page-wrapper">
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/register" element={<RegisterPage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/marketplace" element={<MarketplacePage />} />
              <Route path="/advisory" element={<AdvisoryPage />} />

              <Route
                path="/profile"
                element={
                  <ProtectedRoute>
                    <ProfileKYCPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/orders"
                element={
                  <ProtectedRoute>
                    <OrdersEscrowPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/messages"
                element={
                  <ProtectedRoute>
                    <ChatPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin-portal"
                element={
                  <AdminRoute>
                    <AdminPortalPage />
                  </AdminRoute>
                }
              />
            </Routes>
          </main>
        </div>
      </BrowserRouter>
    </AuthProvider>
  );
}
