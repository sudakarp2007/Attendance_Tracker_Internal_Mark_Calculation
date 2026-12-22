import { Link, Navigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function LandingPage() {
  const { auth } = useAuth();
  if (auth?.role === 'STUDENT') return <Navigate to="/student" replace />;
  if (auth?.role === 'STAFF') return <Navigate to="/staff" replace />;
  if (auth?.role === 'ADMIN') return <Navigate to="/admin" replace />;

  return (
    <div className="landing-hero d-flex flex-column justify-content-center py-5">
      <div className="container">
        <div className="text-center mb-5">
          <div className="d-inline-flex align-items-center gap-2 bg-white border rounded-pill px-3 py-1 mb-3 shadow-sm">
            <span className="badge bg-primary rounded-pill">Academic Portal</span>
            <span className="text-secondary small fw-medium">
              Attendance &amp; Internal Marks System
            </span>
          </div>
          <div className="d-flex justify-content-center align-items-center gap-3 mb-2">
            <div className="brand-icon" style={{ width: 46, height: 46, fontSize: '1.4rem' }}>
              <i className="bi bi-calendar2-check-fill" />
            </div>
            <h1 className="fw-bold mb-0 display-6">AttendanceTracker</h1>
          </div>
          <p className="text-secondary mx-auto" style={{ maxWidth: 560 }}>
            Select your role below to sign in to the College Attendance Management System &amp;
            Internal Marks Calculator.
          </p>
        </div>

        <div className="row g-4 justify-content-center">
          {/* 1. Student Login */}
          <div className="col-md-6 col-lg-4">
            <div className="login-role-card p-4 h-100 d-flex flex-column">
              <div
                className="kpi-icon-pill mb-3"
                style={{ background: '#eff6ff', color: '#2563eb', width: 48, height: 48, fontSize: '1.4rem' }}
              >
                <i className="bi bi-mortarboard-fill" />
              </div>
              <h4 className="fw-bold mb-2">Student Login</h4>
              <p className="text-secondary small flex-grow-1">
                Sign in with your Register Number and Date of Birth to view monthly attendance
                graphs and subject-wise internal marks.
              </p>
              <Link to="/login/student" className="btn btn-primary w-100 py-2 mt-3">
                <i className="bi bi-box-arrow-in-right me-1" /> Login as Student
              </Link>
            </div>
          </div>

          {/* 2. Staff Login */}
          <div className="col-md-6 col-lg-4">
            <div className="login-role-card p-4 h-100 d-flex flex-column">
              <div
                className="kpi-icon-pill mb-3"
                style={{ background: '#dcfce7', color: '#15803d', width: 48, height: 48, fontSize: '1.4rem' }}
              >
                <i className="bi bi-person-badge-fill" />
              </div>
              <h4 className="fw-bold mb-2">Staff Login</h4>
              <p className="text-secondary small flex-grow-1">
                Sign in with your Staff Unique ID and Password to manage your Class Incharge duties
                or mark subject attendance.
              </p>
              <Link to="/login/staff" className="btn btn-success w-100 py-2 mt-3" style={{ borderRadius: 10 }}>
                <i className="bi bi-box-arrow-in-right me-1" /> Login as Staff
              </Link>
            </div>
          </div>

          {/* 3. College Admin Login */}
          <div className="col-md-6 col-lg-4">
            <div className="login-role-card p-4 h-100 d-flex flex-column">
              <div
                className="kpi-icon-pill mb-3"
                style={{ background: '#fef3c7', color: '#b45309', width: 48, height: 48, fontSize: '1.4rem' }}
              >
                <i className="bi bi-shield-lock-fill" />
              </div>
              <h4 className="fw-bold mb-2">College Admin Login</h4>
              <p className="text-secondary small flex-grow-1">
                Sign in with your authorized Gmail ID and Password to manage departments, classes,
                staff accounts, and mark rules.
              </p>
              <Link to="/login/admin" className="btn btn-dark w-100 py-2 mt-3" style={{ borderRadius: 10 }}>
                <i className="bi bi-box-arrow-in-right me-1" /> Login as College Admin
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
