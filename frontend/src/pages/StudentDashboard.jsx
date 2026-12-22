import { useEffect, useState } from 'react';
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
} from 'chart.js';
import { Bar, Doughnut } from 'react-chartjs-2';
import { apiRequest } from '../api';
import DashboardLayout from '../components/DashboardLayout';
import { useAuth } from '../context/AuthContext';

ChartJS.register(CategoryScale, LinearScale, BarElement, ArcElement, Tooltip, Legend);

export default function StudentDashboard() {
  const { auth } = useAuth();
  const [activeNav, setActiveNav] = useState('overview');
  const [overview, setOverview] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!auth?.user?.register_number) return;
    apiRequest(`/api/students/${encodeURIComponent(auth.user.register_number)}/overview/`)
      .then(setOverview)
      .catch((err) => setError(err.message));
  }, [auth]);

  const sidebarItems = [
    { key: 'overview', label: 'Dashboard', icon: 'bi-grid-1x2-fill' },
    { key: 'monthly', label: 'Monthly Attendance', icon: 'bi-bar-chart-line' },
    { key: 'marks', label: 'Internal Marks', icon: 'bi-award' },
  ];

  const monthlyChartData = {
    labels: (overview?.monthly_stats || []).map((m) => m.month),
    datasets: [
      {
        label: 'Present Days',
        data: (overview?.monthly_stats || []).map((m) => m.present),
        backgroundColor: '#2563eb',
        borderRadius: 6,
      },
      {
        label: 'Absent Days',
        data: (overview?.monthly_stats || []).map((m) => m.absent),
        backgroundColor: '#ef4444',
        borderRadius: 6,
      },
    ],
  };

  const donutData = {
    labels: ['Present', 'Absent'],
    datasets: [
      {
        data: [overview?.total_present_days || 0, overview?.total_absent_days || 0],
        backgroundColor: ['#10b981', '#ef4444'],
        borderWidth: 0,
      },
    ],
  };

  return (
    <DashboardLayout
      breadcrumb="Student Portal / Attendance Overview"
      heading={`Welcome, ${auth?.user?.full_name || 'Student'}`}
      sidebarItems={sidebarItems}
      activeKey={activeNav}
      onSelectNav={(k) => {
        setActiveNav(k);
        const el = document.getElementById(`stu-${k}`);
        if (el) el.scrollIntoView({ behavior: 'smooth' });
      }}
      topbarActions={
        <>
          <span className="badge bg-light text-dark border px-3 py-2 rounded-3">
            <i className="bi bi-building me-1 text-primary" /> {auth?.user?.class_name}
          </span>
          <span className="badge bg-primary-subtle text-primary border border-primary-subtle px-3 py-2 rounded-3">
            Reg No: {auth?.user?.register_number}
          </span>
        </>
      }
    >
      {error && <div className="alert alert-danger rounded-3">{error}</div>}
      {!overview ? (
        <div className="saas-card p-5 text-center text-secondary">Loading your attendance &amp; marks...</div>
      ) : (
        <>
          {/* KPI Cards */}
          <div id="stu-overview" className="row g-3 mb-4">
            <div className="col-sm-6 col-xl-3">
              <div className="saas-card kpi-card">
                <div className="d-flex justify-content-between align-items-start mb-2">
                  <span className="text-secondary small fw-medium">Total Working Days</span>
                  <div className="kpi-icon-pill" style={{ background: '#eff6ff', color: '#2563eb' }}>
                    <i className="bi bi-calendar3" />
                  </div>
                </div>
                <div className="kpi-value">{overview.total_working_days}</div>
                <small className="text-secondary">Recorded sessions</small>
              </div>
            </div>
            <div className="col-sm-6 col-xl-3">
              <div className="saas-card kpi-card">
                <div className="d-flex justify-content-between align-items-start mb-2">
                  <span className="text-secondary small fw-medium">Total Present Days</span>
                  <div className="kpi-icon-pill" style={{ background: '#dcfce7', color: '#15803d' }}>
                    <i className="bi bi-check-circle-fill" />
                  </div>
                </div>
                <div className="kpi-value text-success">{overview.total_present_days}</div>
                <small className="text-success">Attended classes</small>
              </div>
            </div>
            <div className="col-sm-6 col-xl-3">
              <div className="saas-card kpi-card">
                <div className="d-flex justify-content-between align-items-start mb-2">
                  <span className="text-secondary small fw-medium">Total Absent Days</span>
                  <div className="kpi-icon-pill" style={{ background: '#fee2e2', color: '#b91c1c' }}>
                    <i className="bi bi-x-circle-fill" />
                  </div>
                </div>
                <div className="kpi-value text-danger">{overview.total_absent_days}</div>
                <small className="text-danger">Missed classes</small>
              </div>
            </div>
            <div className="col-sm-6 col-xl-3">
              <div className="saas-card kpi-card">
                <div className="d-flex justify-content-between align-items-start mb-2">
                  <span className="text-secondary small fw-medium">Overall Attendance %</span>
                  <div className="kpi-icon-pill" style={{ background: '#fef3c7', color: '#b45309' }}>
                    <i className="bi bi-pie-chart-fill" />
                  </div>
                </div>
                <div className="kpi-value">{overview.overall_percentage}%</div>
                <small className="text-secondary">
                  {overview.overall_percentage >= 75 ? 'Good standing' : 'Needs attention (<75%)'}
                </small>
              </div>
            </div>
          </div>

          {/* Charts Row */}
          <div id="stu-monthly" className="row g-3 mb-4">
            <div className="col-lg-8">
              <div className="saas-card p-4 h-100">
                <h6 className="fw-bold mb-0">Monthly Attendance Trend</h6>
                <small className="text-secondary d-block mb-3">Present vs Absent days per month</small>
                {overview.monthly_stats.length ? (
                  <div style={{ height: 270 }}>
                    <Bar
                      data={monthlyChartData}
                      options={{
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: { legend: { position: 'bottom' } },
                        scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
                      }}
                    />
                  </div>
                ) : (
                  <div className="text-center text-secondary py-5">No attendance records available yet.</div>
                )}
              </div>
            </div>
            <div className="col-lg-4">
              <div className="saas-card p-4 h-100 d-flex flex-column">
                <h6 className="fw-bold mb-1">Attendance Summary</h6>
                <small className="text-secondary mb-3">Overall Present vs Absent split</small>
                <div className="position-relative mx-auto my-auto" style={{ width: 190, height: 190 }}>
                  <Doughnut data={donutData} options={{ cutout: '72%', plugins: { legend: { display: false } } }} />
                  <div className="position-absolute top-50 start-50 translate-middle text-center">
                    <div className="fw-bold fs-4">{overview.overall_percentage}%</div>
                    <small className="text-secondary">Present</small>
                  </div>
                </div>
                <div className="d-flex justify-content-around mt-3 pt-2 border-top small">
                  <span className="status-pill pill-present">Present: {overview.total_present_days}</span>
                  <span className="status-pill pill-absent">Absent: {overview.total_absent_days}</span>
                </div>
              </div>
            </div>
          </div>

          {/* Month-wise Stats */}
          <div className="saas-card mb-4 overflow-hidden">
            <div className="p-3 px-4 border-bottom d-flex justify-content-between align-items-center">
              <h6 className="fw-bold mb-0">Month-wise Attendance Statistics</h6>
              <span className="badge bg-light text-secondary border">Read Only</span>
            </div>
            <div className="table-responsive">
              <table className="table table-saas mb-0">
                <thead>
                  <tr>
                    <th>Month</th>
                    <th>Working Days</th>
                    <th>Present</th>
                    <th>Absent</th>
                    <th>Attendance %</th>
                  </tr>
                </thead>
                <tbody>
                  {overview.monthly_stats.map((r) => (
                    <tr key={r.month}>
                      <td className="fw-semibold">{r.month}</td>
                      <td>{r.total}</td>
                      <td><span className="status-pill pill-present">{r.present}</span></td>
                      <td><span className="status-pill pill-absent">{r.absent}</span></td>
                      <td className="fw-bold">{r.percentage}%</td>
                    </tr>
                  ))}
                  {!overview.monthly_stats.length && (
                    <tr>
                      <td colSpan="5" className="text-center text-secondary py-4">No monthly data yet.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* Subject-wise Internal Marks */}
          <div id="stu-marks" className="saas-card overflow-hidden">
            <div className="p-3 px-4 border-bottom d-flex justify-content-between align-items-center">
              <div>
                <h6 className="fw-bold mb-0">Subject-wise Internal Marks</h6>
                <small className="text-secondary">Calculated dynamically from your subject attendance</small>
              </div>
              <span className="badge bg-light text-secondary border">View Only</span>
            </div>
            <div className="table-responsive">
              <table className="table table-saas mb-0">
                <thead>
                  <tr>
                    <th>Subject Code</th>
                    <th>Subject Name</th>
                    <th>Classes (P / Total)</th>
                    <th>Attendance %</th>
                    <th>Attendance Marks</th>
                    <th>Assessment</th>
                    <th>Total Internal Marks</th>
                  </tr>
                </thead>
                <tbody>
                  {overview.subject_wise_internal_marks.map((s) => (
                    <tr key={s.subject_code}>
                      <td className="fw-semibold">{s.subject_code}</td>
                      <td>{s.subject_name}</td>
                      <td>{s.present_days} / {s.total_classes}</td>
                      <td>
                        <span className={`status-pill ${s.attendance_percentage >= 75 ? 'pill-present' : 'pill-absent'}`}>
                          {s.attendance_percentage}%
                        </span>
                      </td>
                      <td>{s.attendance_marks}</td>
                      <td>{s.assessment_marks}</td>
                      <td className="fw-bold text-primary">{s.total_marks} / {s.max_marks}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </DashboardLayout>
  );
}
