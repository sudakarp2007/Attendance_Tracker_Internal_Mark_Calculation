import { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams, useParams } from 'react-router-dom';
import { apiRequest } from '../api';
import PasswordInput from '../components/PasswordInput';

export function RegisterPage() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const initialRole = params.get('role') === 'STAFF' ? 'STAFF' : 'STUDENT';

  const [role, setRole] = useState(initialRole);
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [registerNumber, setRegisterNumber] = useState('');
  const [dob, setDob] = useState('');
  const [classId, setClassId] = useState('');
  const [uniqueId, setUniqueId] = useState('');
  const [departmentId, setDepartmentId] = useState('');
  const [password, setPassword] = useState('');
  const [classes, setClasses] = useState([]);
  const [departments, setDepartments] = useState([]);
  const [msg, setMsg] = useState({ type: '', text: '' });

  useEffect(() => {
    apiRequest('/api/admin/overview/').then((data) => {
      setClasses(data.classes || []);
      setDepartments(data.departments || []);
      if (data.classes?.length) setClassId(String(data.classes[0].id));
      if (data.departments?.length) setDepartmentId(String(data.departments[0].id));
    }).catch(() => {});
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMsg({ type: '', text: '' });
    try {
      const res = await apiRequest('/api/auth/register/', {
        method: 'POST',
        body: JSON.stringify({
          role,
          full_name: fullName,
          email,
          register_number: registerNumber,
          dob,
          class_id: classId,
          unique_id: uniqueId,
          department_id: departmentId,
          password,
        }),
      });
      setMsg({ type: 'success', text: res.message });
      setTimeout(() => navigate(role === 'STAFF' ? '/login/staff' : '/login/student'), 1200);
    } catch (err) {
      setMsg({ type: 'danger', text: err.message });
    }
  };

  return (
    <div className="landing-hero d-flex align-items-center justify-content-center py-5">
      <div className="container" style={{ maxWidth: 520 }}>
        <Link to="/" className="text-decoration-none text-secondary small d-inline-flex align-items-center gap-1 mb-3">
          <i className="bi bi-arrow-left" /> Back to Role Selection
        </Link>
        <div className="saas-card p-4 p-md-5">
          <div className="d-flex align-items-center gap-3 mb-4">
            <div className="kpi-icon-pill" style={{ background: '#eff6ff', color: '#2563eb', width: 44, height: 44, fontSize: '1.25rem' }}>
              <i className="bi bi-person-plus-fill" />
            </div>
            <div>
              <h4 className="fw-bold mb-0">Create New User</h4>
              <small className="text-secondary">Register a new Student or Staff account</small>
            </div>
          </div>

          {msg.text && <div className={`alert alert-${msg.type} py-2 small rounded-3`}>{msg.text}</div>}

          <form onSubmit={handleSubmit}>
            <div className="row g-3">
              <div className="col-md-6">
                <label className="form-label fw-medium small">Role</label>
                <select className="form-select" value={role} onChange={(e) => setRole(e.target.value)}>
                  <option value="STUDENT">Student</option>
                  <option value="STAFF">Staff</option>
                </select>
              </div>
              <div className="col-md-6">
                <label className="form-label fw-medium small">Full Name</label>
                <input className="form-control" value={fullName} onChange={(e) => setFullName(e.target.value)} required />
              </div>
              <div className="col-12">
                <label className="form-label fw-medium small">Email</label>
                <input type="email" className="form-control" value={email} onChange={(e) => setEmail(e.target.value)} />
              </div>

              {role === 'STUDENT' ? (
                <>
                  <div className="col-md-6">
                    <label className="form-label fw-medium small">Register Number</label>
                    <input className="form-control" value={registerNumber} onChange={(e) => setRegisterNumber(e.target.value)} required />
                  </div>
                  <div className="col-md-6">
                    <label className="form-label fw-medium small">Date of Birth</label>
                    <input type="date" className="form-control" value={dob} onChange={(e) => setDob(e.target.value)} required />
                  </div>
                  <div className="col-12">
                    <label className="form-label fw-medium small">Class Section</label>
                    <select className="form-select" value={classId} onChange={(e) => setClassId(e.target.value)}>
                      {classes.map((c) => (
                        <option key={c.id} value={c.id}>{c.display_name}</option>
                      ))}
                    </select>
                  </div>
                </>
              ) : (
                <>
                  <div className="col-md-6">
                    <label className="form-label fw-medium small">Staff Unique ID</label>
                    <input className="form-control" value={uniqueId} onChange={(e) => setUniqueId(e.target.value)} required />
                  </div>
                  <div className="col-md-6">
                    <label className="form-label fw-medium small">Department</label>
                    <select className="form-select" value={departmentId} onChange={(e) => setDepartmentId(e.target.value)}>
                      {departments.map((d) => (
                        <option key={d.id} value={d.id}>{d.code} - {d.name}</option>
                      ))}
                    </select>
                  </div>
                  <div className="col-12">
                    <label className="form-label fw-medium small">Password</label>
                    <PasswordInput value={password} onChange={(e) => setPassword(e.target.value)} />
                  </div>
                </>
              )}
            </div>
            <button type="submit" className="btn btn-primary w-100 py-2 mt-4">
              <i className="bi bi-person-plus-fill me-1" /> Create New User
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}

export function ForgotPasswordPage() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const [role, setRole] = useState(params.get('role') || 'STAFF');
  const [identifier, setIdentifier] = useState('');
  const [email, setEmail] = useState('');
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const data = await apiRequest('/api/auth/forgot-password/', {
        method: 'POST',
        body: JSON.stringify({ role, identifier, email }),
      });
      navigate(`/reset-password/${data.token}?role=${data.role}&name=${encodeURIComponent(data.full_name)}`);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="landing-hero d-flex align-items-center justify-content-center py-5">
      <div className="container" style={{ maxWidth: 460 }}>
        <Link to="/" className="text-decoration-none text-secondary small d-inline-flex align-items-center gap-1 mb-3">
          <i className="bi bi-arrow-left" /> Back to Role Selection
        </Link>
        <div className="saas-card p-4 p-md-5">
          <div className="d-flex align-items-center gap-3 mb-4">
            <div className="kpi-icon-pill" style={{ background: '#fef3c7', color: '#b45309', width: 44, height: 44, fontSize: '1.25rem' }}>
              <i className="bi bi-key-fill" />
            </div>
            <div>
              <h4 className="fw-bold mb-0">Forgot Password</h4>
              <small className="text-secondary">Verify your account to reset credentials</small>
            </div>
          </div>
          {error && <div className="alert alert-danger py-2 small rounded-3">{error}</div>}
          <form onSubmit={handleSubmit}>
            <div className="mb-3">
              <label className="form-label fw-medium small">Account Role</label>
              <select className="form-select" value={role} onChange={(e) => setRole(e.target.value)}>
                <option value="STAFF">Staff</option>
                <option value="ADMIN">College Admin</option>
                <option value="STUDENT">Student (Reset DOB)</option>
              </select>
            </div>
            <div className="mb-3">
              <label className="form-label fw-medium small">Account ID / Gmail</label>
              <input className="form-control" value={identifier} onChange={(e) => setIdentifier(e.target.value)} required />
            </div>
            <div className="mb-4">
              <label className="form-label fw-medium small">Registered Email (optional)</label>
              <input type="email" className="form-control" value={email} onChange={(e) => setEmail(e.target.value)} />
            </div>
            <button type="submit" className="btn btn-primary w-100 py-2">Verify &amp; Reset Password</button>
          </form>
        </div>
      </div>
    </div>
  );
}

export function ResetPasswordPage() {
  const { token } = useParams();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const targetRole = params.get('role') || 'STAFF';
  const targetName = params.get('name') || 'User';

  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [newDob, setNewDob] = useState('');
  const [msg, setMsg] = useState({ type: '', text: '' });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMsg({ type: '', text: '' });
    if (targetRole !== 'STUDENT' && newPassword !== confirmPassword) {
      setMsg({ type: 'danger', text: 'Passwords do not match.' });
      return;
    }
    try {
      const res = await apiRequest(`/api/auth/reset-password/${token}/`, {
        method: 'POST',
        body: JSON.stringify({ new_password: newPassword, new_dob: newDob }),
      });
      setMsg({ type: 'success', text: res.message });
      setTimeout(() => {
        navigate(targetRole === 'ADMIN' ? '/login/admin' : targetRole === 'STUDENT' ? '/login/student' : '/login/staff');
      }, 1200);
    } catch (err) {
      setMsg({ type: 'danger', text: err.message });
    }
  };

  return (
    <div className="landing-hero d-flex align-items-center justify-content-center py-5">
      <div className="container" style={{ maxWidth: 460 }}>
        <div className="saas-card p-4 p-md-5">
          <div className="d-flex align-items-center gap-3 mb-3">
            <div className="kpi-icon-pill" style={{ background: '#dcfce7', color: '#15803d', width: 44, height: 44, fontSize: '1.25rem' }}>
              <i className="bi bi-shield-check" />
            </div>
            <div>
              <h4 className="fw-bold mb-0">Reset Credentials</h4>
              <small className="text-secondary">Account: {targetName}</small>
            </div>
          </div>
          {msg.text && <div className={`alert alert-${msg.type} py-2 small rounded-3`}>{msg.text}</div>}
          <form onSubmit={handleSubmit}>
            {targetRole === 'STUDENT' ? (
              <div className="mb-4">
                <label className="form-label fw-medium small">New Date of Birth</label>
                <input type="date" className="form-control" value={newDob} onChange={(e) => setNewDob(e.target.value)} required />
              </div>
            ) : (
              <>
                <div className="mb-3">
                  <label className="form-label fw-medium small">New Password</label>
                  <PasswordInput value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
                </div>
                <div className="mb-4">
                  <label className="form-label fw-medium small">Confirm New Password</label>
                  <PasswordInput value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} />
                </div>
              </>
            )}
            <button type="submit" className="btn btn-success w-100 py-2" style={{ borderRadius: 10 }}>
              Save New Credentials
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
