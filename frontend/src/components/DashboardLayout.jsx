import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function DashboardLayout({
  breadcrumb,
  heading,
  topbarActions,
  sidebarItems,
  activeKey,
  onSelectNav,
  children,
}) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { auth, logoutUser } = useAuth();
  const navigate = useNavigate();

  const displayName = auth?.user?.full_name || 'User';
  const roleLabel =
    auth?.role === 'ADMIN'
      ? 'College Admin'
      : auth?.role === 'STAFF'
      ? 'Staff'
      : 'Student';

  const handleLogout = () => {
    logoutUser();
    navigate('/');
  };

  return (
    <div className="app-shell">
      <aside className={`app-sidebar ${sidebarOpen ? 'show' : ''}`}>
        <div className="sidebar-brand">
          <div className="brand-icon">
            <i className="bi bi-calendar2-check-fill" />
          </div>
          <div>
            <div className="fw-bold fs-6 lh-1 text-dark">AttendanceTracker</div>
            <small className="text-secondary" style={{ fontSize: '0.72rem' }}>
              Academic &amp; Student Portal
            </small>
          </div>
        </div>

        <nav className="sidebar-nav">
          {sidebarItems.map((item) => (
            <button
              key={item.key}
              type="button"
              className={`nav-item-link ${activeKey === item.key ? 'active' : ''}`}
              onClick={() => {
                onSelectNav(item.key);
                setSidebarOpen(false);
              }}
            >
              <i className={`bi ${item.icon}`} />
              <span>{item.label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="d-flex align-items-center gap-2 overflow-hidden">
            <div className="avatar-circle">{displayName.slice(0, 1).toUpperCase()}</div>
            <div className="overflow-hidden">
              <div className="fw-semibold text-truncate" style={{ fontSize: '0.85rem' }}>
                {displayName}
              </div>
              <div className="text-secondary text-truncate" style={{ fontSize: '0.74rem' }}>
                {roleLabel}
              </div>
            </div>
          </div>
          <button
            type="button"
            className="btn btn-sm btn-light border"
            title="Logout"
            onClick={handleLogout}
          >
            <i className="bi bi-box-arrow-right" />
          </button>
        </div>
      </aside>

      <div className="app-main">
        <header className="app-topbar">
          <div className="d-flex align-items-center gap-3">
            <button
              type="button"
              className="btn btn-light border d-lg-none"
              onClick={() => setSidebarOpen((o) => !o)}
            >
              <i className="bi bi-list" />
            </button>
            <div>
              <div className="text-secondary" style={{ fontSize: '0.78rem' }}>
                {breadcrumb}
              </div>
              <h5 className="mb-0 fw-bold">{heading}</h5>
            </div>
          </div>
          <div className="d-flex align-items-center gap-2 flex-wrap">{topbarActions}</div>
        </header>

        <main className="app-content">{children}</main>
      </div>
    </div>
  );
}
