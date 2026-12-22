import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import AdminDashboard from './pages/AdminDashboard';
import { ForgotPasswordPage, RegisterPage, ResetPasswordPage } from './pages/AuthPages';
import LandingPage from './pages/LandingPage';
import LoginPage from './pages/LoginPage';
import StaffDashboard from './pages/StaffDashboard';
import StudentDashboard from './pages/StudentDashboard';

function ProtectedRoute({ allowedRole, children }) {
  const { auth } = useAuth();
  if (!auth) return <Navigate to="/" replace />;
  if (auth.role !== allowedRole) {
    if (auth.role === 'STUDENT') return <Navigate to="/student" replace />;
    if (auth.role === 'STAFF') return <Navigate to="/staff" replace />;
    if (auth.role === 'ADMIN') return <Navigate to="/admin" replace />;
    return <Navigate to="/" replace />;
  }
  return children;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login/student" element={<LoginPage role="STUDENT" />} />
          <Route path="/login/staff" element={<LoginPage role="STAFF" />} />
          <Route path="/login/admin" element={<LoginPage role="ADMIN" />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password/:token" element={<ResetPasswordPage />} />
          <Route
            path="/student"
            element={
              <ProtectedRoute allowedRole="STUDENT">
                <StudentDashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/staff"
            element={
              <ProtectedRoute allowedRole="STAFF">
                <StaffDashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin"
            element={
              <ProtectedRoute allowedRole="ADMIN">
                <AdminDashboard />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
