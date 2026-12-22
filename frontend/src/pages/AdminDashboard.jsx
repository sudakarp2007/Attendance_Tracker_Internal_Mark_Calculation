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
import PasswordInput from '../components/PasswordInput';

ChartJS.register(CategoryScale, LinearScale, BarElement, ArcElement, Tooltip, Legend);

export default function AdminDashboard() {
  const [tab, setTab] = useState('dashboard'); // dashboard | departments | dept_detail | staff | create_user | rules
  const [overview, setOverview] = useState(null);
  const [deptDetail, setDeptDetail] = useState(null);
  const [staffList, setStaffList] = useState([]);
  const [rules, setRules] = useState([]);
  const [notice, setNotice] = useState({ type: '', text: '' });

  // Forms
  const [deptForm, setDeptForm] = useState({ code: '', name: '', description: '' });
  const [staffForm, setStaffForm] = useState({
    editing: false,
    unique_id: '',
    full_name: '',
    department_id: 1,
    designation: 'Assistant Professor',
    email: '',
    phone: '',
    password: '',
    is_class_incharge_authorized: false,
  });
  const [ruleForm, setRuleForm] = useState({ name: '', min_percentage: '', max_percentage: '', marks_awarded: '' });
  const [userForm, setUserForm] = useState({
    role: 'STUDENT',
    full_name: '',
    email: '',
    password: '',
    register_number: '',
    dob: '2005-06-15',
    class_id: '',
    unique_id: '',
    department_id: '',
  });

  const showNotice = (text, type = 'success') => {
    setNotice({ text, type });
    setTimeout(() => setNotice({ text: '', type: '' }), 4000);
  };

  const loadAll = async () => {
    const [ov, stf, rl] = await Promise.all([
      apiRequest('/api/admin/overview/'),
      apiRequest('/api/staff/'),
      apiRequest('/api/mark-rules/'),
    ]);
    setOverview(ov);
    setStaffList(stf.staff || []);
    setRules(rl.rules || []);
    if (ov.classes?.length && !userForm.class_id) {
      setUserForm((u) => ({ ...u, class_id: String(ov.classes[0].id) }));
    }
    if (ov.departments?.length && !userForm.department_id) {
      setUserForm((u) => ({ ...u, department_id: String(ov.departments[0].id) }));
      setStaffForm((s) => ({ ...s, department_id: ov.departments[0].id }));
    }
  };

  useEffect(() => {
    loadAll().catch((e) => showNotice(e.message, 'danger'));
  }, []);

  const openDepartment = async (deptId) => {
    const d = await apiRequest(`/api/departments/${deptId}/`);
    setDeptDetail(d);
    setTab('dept_detail');
  };

  const handleAddDepartment = async (e) => {
    e.preventDefault();
    try {
      await apiRequest('/api/departments/', { method: 'POST', body: JSON.stringify(deptForm) });
      setDeptForm({ code: '', name: '', description: '' });
      showNotice('Department created.');
      loadAll();
    } catch (err) {
      showNotice(err.message, 'danger');
    }
  };

  const handleSaveStaff = async (e) => {
    e.preventDefault();
    try {
      if (staffForm.editing) {
        await apiRequest(`/api/staff/${encodeURIComponent(staffForm.unique_id)}/`, {
          method: 'PUT',
          body: JSON.stringify(staffForm),
        });
        showNotice('Staff updated.');
      } else {
        await apiRequest('/api/staff/', { method: 'POST', body: JSON.stringify(staffForm) });
        showNotice('Staff created.');
      }
      setStaffForm({
        editing: false, unique_id: '', full_name: '', department_id: overview?.departments?.[0]?.id || 1,
        designation: 'Assistant Professor', email: '', phone: '', password: '', is_class_incharge_authorized: false,
      });
      loadAll();
    } catch (err) {
      showNotice(err.message, 'danger');
    }
  };

  const handleDeleteStaff = async (uid) => {
    if (!confirm(`Delete staff ${uid}?`)) return;
    try {
      await apiRequest(`/api/staff/${encodeURIComponent(uid)}/`, { method: 'DELETE' });
      showNotice(`Staff ${uid} deleted.`);
      loadAll();
    } catch (err) {
      showNotice(err.message, 'danger');
    }
  };

  const handleCreateUser = async (e) => {
    e.preventDefault();
    try {
      if (userForm.role === 'ADMIN') {
        await apiRequest('/api/admins/', {
          method: 'POST',
          body: JSON.stringify({ full_name: userForm.full_name, email: userForm.email, password: userForm.password }),
        });
        showNotice('College Admin user created.');
      } else if (userForm.role === 'STAFF') {
        await apiRequest('/api/staff/', {
          method: 'POST',
          body: JSON.stringify({
            unique_id: userForm.unique_id,
            full_name: userForm.full_name,
            department_id: userForm.department_id,
            email: userForm.email,
            password: userForm.password,
          }),
        });
        showNotice('Staff user created.');
      } else {
        await apiRequest('/api/students/', {
          method: 'POST',
          body: JSON.stringify({
            register_number: userForm.register_number,
            full_name: userForm.full_name,
            dob: userForm.dob,
            class_id: userForm.class_id,
            email: userForm.email,
          }),
        });
        showNotice('Student user created.');
      }
      setUserForm((u) => ({ ...u, full_name: '', email: '', password: '', register_number: '', unique_id: '' }));
      loadAll();
    } catch (err) {
      showNotice(err.message, 'danger');
    }
  };

  const handleAddRule = async (e) => {
    e.preventDefault();
    try {
      await apiRequest('/api/mark-rules/', { method: 'POST', body: JSON.stringify(ruleForm) });
      setRuleForm({ name: '', min_percentage: '', max_percentage: '', marks_awarded: '' });
      showNotice('Internal mark rule added.');
      loadAll();
    } catch (err) {
      showNotice(err.message, 'danger');
    }
  };

  const handleDeleteRule = async (id) => {
    await apiRequest(`/api/mark-rules/${id}/`, { method: 'DELETE' });
    showNotice('Rule deleted.');
    loadAll();
  };

  const sidebarItems = [
    { key: 'dashboard', label: 'Dashboard', icon: 'bi-grid-1x2-fill' },
    { key: 'departments', label: 'Departments', icon: 'bi-building' },
    { key: 'staff', label: 'Staff Management', icon: 'bi-person-badge' },
    { key: 'create_user', label: 'Create New User', icon: 'bi-person-plus-fill' },
    { key: 'rules', label: 'Internal Mark Rules', icon: 'bi-sliders' },
  ];

  const kpis = overview?.kpis || {};
  const depts = overview?.departments || [];

  return (
    <DashboardLayout
      breadcrumb="College Admin / Overview"
      heading="College Administration Dashboard"
      sidebarItems={sidebarItems}
      activeKey={tab === 'dept_detail' ? 'departments' : tab}
      onSelectNav={setTab}
      topbarActions={
        <>
          <button type="button" className="btn btn-light border btn-sm rounded-3" onClick={() => setTab('create_user')}>
            <i className="bi bi-person-plus-fill text-primary me-1" /> Create User
          </button>
          <button type="button" className="btn btn-primary btn-sm rounded-3" onClick={() => setTab('staff')}>
            <i className="bi bi-plus-lg me-1" /> Add Staff
          </button>
        </>
      }
    >
      {notice.text && <div className={`alert alert-${notice.type} rounded-3 mb-3`}>{notice.text}</div>}

      {/* DASHBOARD */}
      {tab === 'dashboard' && overview && (
        <>
          <div className="row g-3 mb-4 row-cols-1 row-cols-sm-2 row-cols-xl-5">
            {[
              ['Departments', kpis.total_departments, 'bi-building', '#eff6ff', '#2563eb'],
              ['Total Staff', kpis.total_staff, 'bi-person-badge', '#dcfce7', '#15803d'],
              ['Total Students', kpis.total_students, 'bi-mortarboard', '#eff6ff', '#2563eb'],
              ['Classes / Sections', kpis.total_classes, 'bi-grid', '#fef3c7', '#b45309'],
              ['Class Incharges', kpis.total_incharges, 'bi-person-check', '#dcfce7', '#15803d'],
            ].map(([label, val, icon, bg, fg]) => (
              <div className="col" key={label}>
                <div className="saas-card kpi-card">
                  <div className="d-flex justify-content-between align-items-start mb-2">
                    <span className="text-secondary small fw-medium">{label}</span>
                    <div className="kpi-icon-pill" style={{ background: bg, color: fg }}>
                      <i className={`bi ${icon}`} />
                    </div>
                  </div>
                  <div className="kpi-value">{val}</div>
                </div>
              </div>
            ))}
          </div>

          <div className="row g-3 mb-4">
            <div className="col-lg-8">
              <div className="saas-card p-4 h-100">
                <h6 className="fw-bold mb-1">Students by Department</h6>
                <small className="text-secondary d-block mb-3">Distribution across academic departments</small>
                <div style={{ height: 250 }}>
                  <Bar
                    data={{
                      labels: depts.map((d) => d.code),
                      datasets: [{ label: 'Students', data: depts.map((d) => d.student_count), backgroundColor: '#2563eb', borderRadius: 6, barThickness: 36 }],
                    }}
                    options={{ responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } }, plugins: { legend: { display: false } } }}
                  />
                </div>
              </div>
            </div>
            <div className="col-lg-4">
              <div className="saas-card p-4 h-100 d-flex flex-column">
                <h6 className="fw-bold mb-1">College Attendance Split</h6>
                <small className="text-secondary mb-3">Overall recorded attendance</small>
                <div className="position-relative mx-auto my-auto" style={{ width: 175, height: 175 }}>
                  <Doughnut
                    data={{
                      labels: ['Present', 'Absent'],
                      datasets: [{ data: [kpis.present_total, kpis.absent_total], backgroundColor: ['#10b981', '#ef4444'], borderWidth: 0 }],
                    }}
                    options={{ cutout: '70%', plugins: { legend: { display: false } } }}
                  />
                </div>
                <div className="d-flex justify-content-around mt-3 pt-2 border-top small">
                  <span className="status-pill pill-present">Present: {kpis.present_total}</span>
                  <span className="status-pill pill-absent">Absent: {kpis.absent_total}</span>
                </div>
              </div>
            </div>
          </div>

          <h5 className="fw-bold mb-3">Departments</h5>
          <div className="row g-3">
            {depts.map((d) => (
              <div className="col-md-6 col-xl-4" key={d.id}>
                <div className="saas-card kpi-card p-4" style={{ cursor: 'pointer' }} onClick={() => openDepartment(d.id)}>
                  <div className="d-flex justify-content-between align-items-center mb-2">
                    <span className="badge bg-primary-subtle text-primary fs-6 px-3 py-1">{d.code}</span>
                    <i className="bi bi-arrow-right text-secondary" />
                  </div>
                  <h6 className="fw-bold mb-2">{d.name}</h6>
                  <div className="d-flex gap-3 text-secondary small">
                    <span><i className="bi bi-grid me-1" />{d.class_count} Classes</span>
                    <span><i className="bi bi-person-badge me-1" />{d.staff_count} Staff</span>
                    <span><i className="bi bi-people me-1" />{d.student_count} Students</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </>
      )}

      {/* DEPARTMENTS LIST */}
      {tab === 'departments' && (
        <div className="row g-4">
          <div className="col-lg-8">
            <div className="row g-3">
              {depts.map((d) => (
                <div className="col-md-6" key={d.id}>
                  <div className="saas-card kpi-card p-4" style={{ cursor: 'pointer' }} onClick={() => openDepartment(d.id)}>
                    <div className="d-flex justify-content-between align-items-center mb-2">
                      <span className="badge bg-primary-subtle text-primary fs-6">{d.code}</span>
                      <span className="small text-primary fw-medium">View Details <i className="bi bi-chevron-right" /></span>
                    </div>
                    <h5 className="fw-bold mb-2">{d.name}</h5>
                    <div className="d-flex gap-3 text-secondary small border-top pt-2">
                      <span><strong>{d.class_count}</strong> Classes</span>
                      <span><strong>{d.staff_count}</strong> Staff</span>
                      <span><strong>{d.student_count}</strong> Students</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
          <div className="col-lg-4">
            <div className="saas-card p-4">
              <h6 className="fw-bold mb-3">Add New Department</h6>
              <form onSubmit={handleAddDepartment}>
                <div className="mb-2">
                  <label className="small fw-medium">Code</label>
                  <input className="form-control form-control-sm" value={deptForm.code} onChange={(e) => setDeptForm({ ...deptForm, code: e.target.value })} required />
                </div>
                <div className="mb-2">
                  <label className="small fw-medium">Name</label>
                  <input className="form-control form-control-sm" value={deptForm.name} onChange={(e) => setDeptForm({ ...deptForm, name: e.target.value })} required />
                </div>
                <div className="mb-3">
                  <label className="small fw-medium">Description</label>
                  <textarea className="form-control form-control-sm" rows="2" value={deptForm.description} onChange={(e) => setDeptForm({ ...deptForm, description: e.target.value })} />
                </div>
                <button type="submit" className="btn btn-primary w-100 btn-sm">Create Department</button>
              </form>
            </div>
          </div>
        </div>
      )}

      {/* DEPARTMENT DETAIL (Graphical Attendance + Working Days + Present/Absent + Incharge) */}
      {tab === 'dept_detail' && deptDetail && (
        <>
          <div className="d-flex justify-content-between align-items-center mb-3">
            <h5 className="fw-bold mb-0">{deptDetail.department.code} - {deptDetail.department.name}</h5>
            <button className="btn btn-sm btn-light border" onClick={() => setTab('departments')}>Back to Departments</button>
          </div>

          <div className="row g-3 mb-4">
            {(() => {
              const totWork = deptDetail.classes.reduce((acc, c) => Math.max(acc, c.working_days), 0);
              const totPres = deptDetail.classes.reduce((acc, c) => acc + c.present_count, 0);
              const totAbs = deptDetail.classes.reduce((acc, c) => acc + c.absent_count, 0);
              const pct = totPres + totAbs > 0 ? ((totPres * 100) / (totPres + totAbs)).toFixed(1) : 0;
              return (
                <>
                  <div className="col-sm-6 col-xl-3"><div className="saas-card kpi-card"><div className="text-secondary small">Working Days</div><div className="kpi-value">{totWork}</div></div></div>
                  <div className="col-sm-6 col-xl-3"><div className="saas-card kpi-card"><div className="text-secondary small">Present</div><div className="kpi-value text-success">{totPres}</div></div></div>
                  <div className="col-sm-6 col-xl-3"><div className="saas-card kpi-card"><div className="text-secondary small">Absent</div><div className="kpi-value text-danger">{totAbs}</div></div></div>
                  <div className="col-sm-6 col-xl-3"><div className="saas-card kpi-card"><div className="text-secondary small">Department Attendance %</div><div className="kpi-value">{pct}%</div></div></div>
                </>
              );
            })()}
          </div>

          <div className="row g-3 mb-4">
            <div className="col-lg-8">
              <div className="saas-card p-4">
                <h6 className="fw-bold mb-3">{deptDetail.department.code} Class-wise Attendance</h6>
                <div style={{ height: 240 }}>
                  <Bar
                    data={{
                      labels: deptDetail.classes.map((c) => c.name),
                      datasets: [
                        { label: 'Present', data: deptDetail.classes.map((c) => c.present_count), backgroundColor: '#2563eb', borderRadius: 6 },
                        { label: 'Absent', data: deptDetail.classes.map((c) => c.absent_count), backgroundColor: '#ef4444', borderRadius: 6 },
                      ],
                    }}
                    options={{ responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true } } }}
                  />
                </div>
              </div>
            </div>
            <div className="col-lg-4">
              <div className="saas-card p-4 d-flex flex-column align-items-center justify-content-center h-100">
                <h6 className="fw-bold mb-3">Attendance Split</h6>
                <div style={{ width: 170, height: 170 }}>
                  <Doughnut
                    data={{
                      labels: ['Present', 'Absent'],
                      datasets: [{
                        data: [
                          deptDetail.classes.reduce((a, c) => a + c.present_count, 0),
                          deptDetail.classes.reduce((a, c) => a + c.absent_count, 0),
                        ],
                        backgroundColor: ['#10b981', '#ef4444'],
                        borderWidth: 0,
                      }],
                    }}
                    options={{ cutout: '70%', plugins: { legend: { position: 'bottom' } } }}
                  />
                </div>
              </div>
            </div>
          </div>

          <div className="saas-card overflow-hidden">
            <div className="table-responsive">
              <table className="table table-saas mb-0">
                <thead>
                  <tr><th>Class</th><th>Class Incharge</th><th>Students</th><th>Working Days</th><th>Present</th><th>Absent</th><th>Attendance %</th></tr>
                </thead>
                <tbody>
                  {deptDetail.classes.map((c) => (
                    <tr key={c.id}>
                      <td className="fw-bold">{c.name}</td>
                      <td>{c.class_incharge ? <span className="status-pill pill-present">{c.class_incharge}</span> : <span className="status-pill pill-warning">Unassigned</span>}</td>
                      <td>{c.student_count}</td>
                      <td>{c.working_days}</td>
                      <td><span className="status-pill pill-present">{c.present_count}</span></td>
                      <td><span className="status-pill pill-absent">{c.absent_count}</span></td>
                      <td className="fw-bold">{c.attendance_percentage}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}

      {/* STAFF MANAGEMENT */}
      {tab === 'staff' && (
        <div className="row g-4">
          <div className="col-lg-8">
            <div className="saas-card overflow-hidden">
              <div className="p-3 px-4 border-bottom fw-bold">Staff Management ({staffList.length})</div>
              <div className="table-responsive">
                <table className="table table-saas mb-0">
                  <thead>
                    <tr><th>Unique ID</th><th>Name</th><th>Dept</th><th>Class Incharge</th><th className="text-end">Actions</th></tr>
                  </thead>
                  <tbody>
                    {staffList.map((s) => (
                      <tr key={s.unique_id}>
                        <td className="fw-semibold">{s.unique_id}</td>
                        <td><div>{s.full_name}</div><small className="text-secondary">{s.designation}</small></td>
                        <td><span className="badge bg-light text-dark border">{s.department}</span></td>
                        <td>{s.incharge_class || (s.is_class_incharge_authorized ? 'Authorized' : 'No')}</td>
                        <td className="text-end">
                          <button className="btn btn-sm btn-light border me-1" onClick={() => setStaffForm({ editing: true, ...s, password: '' })}>
                            <i className="bi bi-pencil" />
                          </button>
                          <button className="btn btn-sm btn-outline-danger" onClick={() => handleDeleteStaff(s.unique_id)}>
                            <i className="bi bi-trash" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          <div className="col-lg-4">
            <div className="saas-card p-4">
              <h6 className="fw-bold mb-3">{staffForm.editing ? `Edit ${staffForm.unique_id}` : 'Add New Staff'}</h6>
              <form onSubmit={handleSaveStaff}>
                <div className="mb-2"><label className="small fw-medium">Full Name</label><input className="form-control form-control-sm" value={staffForm.full_name} onChange={(e) => setStaffForm({ ...staffForm, full_name: e.target.value })} required /></div>
                <div className="mb-2"><label className="small fw-medium">Unique ID</label><input className="form-control form-control-sm" value={staffForm.unique_id} disabled={staffForm.editing} onChange={(e) => setStaffForm({ ...staffForm, unique_id: e.target.value })} required /></div>
                <div className="mb-2">
                  <label className="small fw-medium">Department</label>
                  <select className="form-select form-select-sm" value={staffForm.department_id} onChange={(e) => setStaffForm({ ...staffForm, department_id: Number(e.target.value) })}>
                    {depts.map((d) => <option key={d.id} value={d.id}>{d.code} - {d.name}</option>)}
                  </select>
                </div>
                <div className="mb-2"><label className="small fw-medium">Designation</label><input className="form-control form-control-sm" value={staffForm.designation} onChange={(e) => setStaffForm({ ...staffForm, designation: e.target.value })} /></div>
                <div className="mb-2"><label className="small fw-medium">Email</label><input type="email" className="form-control form-control-sm" value={staffForm.email} onChange={(e) => setStaffForm({ ...staffForm, email: e.target.value })} /></div>
                <div className="mb-2">
                  <label className="small fw-medium">Password</label>
                  <PasswordInput value={staffForm.password} onChange={(e) => setStaffForm({ ...staffForm, password: e.target.value })} required={!staffForm.editing} />
                </div>
                <div className="form-check mb-3">
                  <input type="checkbox" className="form-check-input" checked={staffForm.is_class_incharge_authorized} onChange={(e) => setStaffForm({ ...staffForm, is_class_incharge_authorized: e.target.checked })} />
                  <label className="form-check-label small">Authorize as Class Incharge</label>
                </div>
                <button type="submit" className="btn btn-primary btn-sm w-100">Save Staff</button>
              </form>
            </div>
          </div>
        </div>
      )}

      {/* CREATE NEW USER */}
      {tab === 'create_user' && (
        <div className="saas-card p-4" style={{ maxWidth: 680 }}>
          <h6 className="fw-bold mb-3"><i className="bi bi-person-plus-fill text-primary me-2" />Create New User</h6>
          <form onSubmit={handleCreateUser}>
            <div className="row g-3">
              <div className="col-md-6">
                <label className="small fw-medium">Role</label>
                <select className="form-select" value={userForm.role} onChange={(e) => setUserForm({ ...userForm, role: e.target.value })}>
                  <option value="STUDENT">Student</option>
                  <option value="STAFF">Staff</option>
                  <option value="ADMIN">College Admin</option>
                </select>
              </div>
              <div className="col-md-6"><label className="small fw-medium">Full Name</label><input className="form-control" value={userForm.full_name} onChange={(e) => setUserForm({ ...userForm, full_name: e.target.value })} required /></div>
              <div className="col-md-6"><label className="small fw-medium">Email</label><input type="email" className="form-control" value={userForm.email} onChange={(e) => setUserForm({ ...userForm, email: e.target.value })} /></div>
              {userForm.role !== 'STUDENT' && (
                <div className="col-md-6"><label className="small fw-medium">Password</label><PasswordInput value={userForm.password} onChange={(e) => setUserForm({ ...userForm, password: e.target.value })} /></div>
              )}
              {userForm.role === 'STUDENT' && (
                <>
                  <div className="col-md-4"><label className="small fw-medium">Register No</label><input className="form-control" value={userForm.register_number} onChange={(e) => setUserForm({ ...userForm, register_number: e.target.value })} required /></div>
                  <div className="col-md-4"><label className="small fw-medium">DOB</label><input type="date" className="form-control" value={userForm.dob} onChange={(e) => setUserForm({ ...userForm, dob: e.target.value })} required /></div>
                  <div className="col-md-4">
                    <label className="small fw-medium">Class</label>
                    <select className="form-select" value={userForm.class_id} onChange={(e) => setUserForm({ ...userForm, class_id: e.target.value })}>
                      {(overview?.classes || []).map((c) => <option key={c.id} value={c.id}>{c.display_name}</option>)}
                    </select>
                  </div>
                </>
              )}
              {userForm.role === 'STAFF' && (
                <>
                  <div className="col-md-6"><label className="small fw-medium">Staff Unique ID</label><input className="form-control" value={userForm.unique_id} onChange={(e) => setUserForm({ ...userForm, unique_id: e.target.value })} required /></div>
                  <div className="col-md-6">
                    <label className="small fw-medium">Department</label>
                    <select className="form-select" value={userForm.department_id} onChange={(e) => setUserForm({ ...userForm, department_id: e.target.value })}>
                      {depts.map((d) => <option key={d.id} value={d.id}>{d.code} - {d.name}</option>)}
                    </select>
                  </div>
                </>
              )}
            </div>
            <button type="submit" className="btn btn-primary mt-4 px-4">Create User</button>
          </form>
        </div>
      )}

      {/* INTERNAL MARK RULES */}
      {tab === 'rules' && (
        <div className="row g-4">
          <div className="col-lg-8">
            <div className="saas-card overflow-hidden">
              <div className="p-3 px-4 border-bottom fw-bold">Active Attendance-to-Marks Slabs</div>
              <div className="table-responsive">
                <table className="table table-saas mb-0">
                  <thead><tr><th>Rule</th><th>Min %</th><th>Max %</th><th>Marks</th><th className="text-end">Action</th></tr></thead>
                  <tbody>
                    {rules.map((r) => (
                      <tr key={r.id}>
                        <td className="fw-semibold">{r.name}</td>
                        <td>{r.min_percentage}%</td>
                        <td>{r.max_percentage}%</td>
                        <td className="fw-bold text-primary">{r.marks_awarded}</td>
                        <td className="text-end">
                          <button className="btn btn-sm btn-outline-danger" onClick={() => handleDeleteRule(r.id)}><i className="bi bi-trash" /></button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
          <div className="col-lg-4">
            <div className="saas-card p-4">
              <h6 className="fw-bold mb-3">Add Rule</h6>
              <form onSubmit={handleAddRule}>
                <div className="mb-2"><label className="small fw-medium">Name</label><input className="form-control form-control-sm" value={ruleForm.name} onChange={(e) => setRuleForm({ ...ruleForm, name: e.target.value })} required /></div>
                <div className="row g-2 mb-2">
                  <div className="col-6"><label className="small fw-medium">Min %</label><input type="number" step="0.01" className="form-control form-control-sm" value={ruleForm.min_percentage} onChange={(e) => setRuleForm({ ...ruleForm, min_percentage: e.target.value })} required /></div>
                  <div className="col-6"><label className="small fw-medium">Max %</label><input type="number" step="0.01" className="form-control form-control-sm" value={ruleForm.max_percentage} onChange={(e) => setRuleForm({ ...ruleForm, max_percentage: e.target.value })} required /></div>
                </div>
                <div className="mb-3"><label className="small fw-medium">Marks Awarded</label><input type="number" step="0.01" className="form-control form-control-sm" value={ruleForm.marks_awarded} onChange={(e) => setRuleForm({ ...ruleForm, marks_awarded: e.target.value })} required /></div>
                <button type="submit" className="btn btn-primary btn-sm w-100">Add Rule</button>
              </form>
            </div>
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}
