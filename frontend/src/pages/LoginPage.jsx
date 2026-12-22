import { useState } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { apiRequest } from '../api';
import PasswordInput from '../components/PasswordInput';
import { useAuth } from '../context/AuthContext';

const ROLE_CONFIG = {
  STUDENT: {
    title: 'Student Login',
    subtitle: 'Use Register Number & Date of Birth',
    icon: 'bi-mortarboard-fill',
    iconBg: '#eff6ff',
    iconColor: '#2563eb',
    idLabel: 'Register Number',
    idPlaceholder: 'e.g. 2023CSE001',
    idType: 'text',
    secretLabel: 'Date of Birth',
    secretDefaultType: 'date',
    btnClass: 'btn-primary',
    btnText: 'Sign In to Student Portal',
    redirect: '/student',
    showRegister: true,
  },
  STAFF: {
    title: 'Staff Login',
    subtitle: 'Use Staff Unique ID & Password',
    icon: 'bi-person-badge-fill',
    iconBg: '#dcfce7',
    iconColor: '#15803d',
    idLabel: 'Staff Unique ID',
    idPlaceholder: 'e.g. STF-CSE-001',
    idType: 'text',
    secretLabel: 'Password',
    secretDefaultType: 'password',
    btnClass: 'btn-success',
    btnText: 'Sign In to Staff Portal',
    redirect: '/staff',
    showRegister: true,
  },
  ADMIN: {
    title: 'College Admin Login',
    subtitle: 'Use Authorized Gmail ID & Password',
    icon: 'bi-shield-lock-fill',
    iconBg: '#fef3c7',
    iconColor: '#b45309',
    idLabel: 'Gmail ID',
    idPlaceholder: 'admin@gmail.com',
    idType: 'email',
    secretLabel: 'Password',
    secretDefaultType: 'password',
    btnClass: 'btn-dark',
    btnText: 'Sign In to Admin Portal',
    redirect: '/admin',
    showRegister: false,
  },
};

export default function LoginPage({ role }) {
  const cfg = ROLE_CONFIG[role];
  const { auth, loginUser } = useAuth();
  const navigate = useNavigate();

  const [identifier, setIdentifier] = useState('');
  const [secret, setSecret] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  if (auth?.role === 'STUDENT') return <Navigate to="/student" replace />;
  if (auth?.role === 'STAFF') return <Navigate to="/staff" replace />;
  if (auth?.role === 'ADMIN') return <Navigate to="/admin" replace />;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const data = await apiRequest('/api/auth/login/', {
        method: 'POST',
        body: JSON.stringify({ role, identifier, secret }),
      });
      loginUser(data);
      navigate(cfg.redirect);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="landing-hero d-flex align-items-center justify-content-center py-5">
      <div className="container" style={{ maxWidth: 440 }}>
        <Link
          to="/"
          className="text-decoration-none text-secondary small d-inline-flex align-items-center gap-1 mb-3"
        >
          <i className="bi bi-arrow-left" /> Back to Role Selection
        </Link>

        <div className="saas-card p-4 p-md-5">
          <div className="d-flex align-items-center gap-3 mb-4">
            <div
              className="kpi-icon-pill"
              style={{ background: cfg.iconBg, color: cfg.iconColor, width: 44, height: 44, fontSize: '1.25rem' }}
            >
              <i className={`bi ${cfg.icon}`} />
            </div>
            <div>
              <h4 className="fw-bold mb-0">{cfg.title}</h4>
              <small className="text-secondary">{cfg.subtitle}</small>
            </div>
          </div>

          {error && <div className="alert alert-danger py-2 small rounded-3">{error}</div>}

          <form onSubmit={handleSubmit}>
            <div className="mb-3">
              <label className="form-label fw-medium small">{cfg.idLabel}</label>
              <input
                type={cfg.idType}
                className="form-control"
                placeholder={cfg.idPlaceholder}
                value={identifier}
                onChange={(e) => setIdentifier(e.target.value)}
                required
              />
            </div>

            <div className="mb-4">
              <label className="form-label fw-medium small">{cfg.secretLabel}</label>
              <PasswordInput
                value={secret}
                onChange={(e) => setSecret(e.target.value)}
                defaultType={cfg.secretDefaultType}
                placeholder={cfg.secretDefaultType === 'date' ? '' : 'Enter password'}
              />
            </div>

            <button
              type="submit"
              className={`btn ${cfg.btnClass} w-100 py-2`}
              style={{ borderRadius: 10 }}
              disabled={loading}
            >
              {loading ? 'Signing in...' : cfg.btnText}
            </button>
          </form>

          <div className="d-flex justify-content-between align-items-center mt-3 pt-3 border-top small">
            {cfg.showRegister ? (
              <Link to={`/register?role=${role}`} className="text-decoration-none fw-medium">
                <i className="bi bi-person-plus-fill me-1" /> Create New User
              </Link>
            ) : (
              <span />
            )}
            <Link to={`/forgot-password?role=${role}`} className="text-decoration-none text-secondary">
              <i className="bi bi-key me-1" /> Forgot Password?
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
