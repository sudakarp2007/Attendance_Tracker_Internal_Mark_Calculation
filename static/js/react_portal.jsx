const { useState, useEffect, useMemo } = React;

function ReactPortalApp() {
  const [activeTab, setActiveTab] = useState('students');
  const [health, setHealth] = useState(null);
  const [departments, setDepartments] = useState([]);
  const [selectedDept, setSelectedDept] = useState(null);
  const [students, setStudents] = useState([]);
  const [staff, setStaff] = useState([]);
  const [marks, setMarks] = useState([]);
  const [rules, setRules] = useState([]);
  const [search, setSearch] = useState('');
  const [toast, setToast] = useState(null);
  const [loading, setLoading] = useState(false);

  // Student form state
  const [stuForm, setStuForm] = useState({
    register_number: '',
    full_name: '',
    dob: '2005-06-15',
    class_id: 1,
    email: '',
    phone: '',
    editing: false,
  });

  // Staff form state
  const [stfForm, setStfForm] = useState({
    unique_id: '',
    full_name: '',
    department_id: 1,
    email: '',
    phone: '',
    designation: 'Assistant Professor',
    password: 'staff123',
    editing: false,
  });

  const notify = (msg, type = 'success') => {
    setToast({ msg, type });
    setTimeout(() => setToast(null), 3500);
  };

  const loadAll = async () => {
    setLoading(true);
    try {
      const [hRes, dRes, sRes, stfRes, mRes, rRes] = await Promise.all([
        fetch('/api/health/').then((r) => r.json()),
        fetch('/api/departments/').then((r) => r.json()),
        fetch('/api/students/').then((r) => r.json()),
        fetch('/api/staff/').then((r) => r.json()),
        fetch('/api/internal-marks/').then((r) => r.json()),
        fetch('/api/mark-rules/').then((r) => r.json()),
      ]);
      setHealth(hRes);
      setDepartments(dRes.departments || []);
      setStudents(sRes.students || []);
      setStaff(stfRes.staff || []);
      setMarks(mRes.internal_marks || []);
      setRules(rRes.rules || []);
    } catch (err) {
      notify('Failed to load API data', 'danger');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const filteredStudents = useMemo(() => {
    const q = search.toLowerCase();
    return students.filter(
      (s) =>
        s.register_number.toLowerCase().includes(q) ||
        s.full_name.toLowerCase().includes(q) ||
        (s.class || '').toLowerCase().includes(q)
    );
  }, [students, search]);

  const filteredStaff = useMemo(() => {
    const q = search.toLowerCase();
    return staff.filter(
      (s) =>
        s.unique_id.toLowerCase().includes(q) ||
        s.full_name.toLowerCase().includes(q) ||
        (s.department || '').toLowerCase().includes(q)
    );
  }, [staff, search]);

  const handleDeptClick = async (deptId) => {
    const res = await fetch(`/api/departments/${deptId}/`).then((r) => r.json());
    setSelectedDept(res);
  };

  const handleStudentSubmit = async (e) => {
    e.preventDefault();
    const url = stuForm.editing
      ? `/api/students/${encodeURIComponent(stuForm.register_number)}/`
      : '/api/students/';
    const method = stuForm.editing ? 'PUT' : 'POST';

    const res = await fetch(url, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(stuForm),
    });
    const data = await res.json();
    if (!res.ok) {
      notify(data.error || 'Error saving student', 'danger');
      return;
    }
    notify(data.message || 'Student saved to MySQL!');
    setStuForm({
      register_number: '',
      full_name: '',
      dob: '2005-06-15',
      class_id: 1,
      email: '',
      phone: '',
      editing: false,
    });
    loadAll();
  };

  const handleDeleteStudent = async (regNo) => {
    if (!confirm(`Delete student ${regNo}?`)) return;
    const res = await fetch(`/api/students/${encodeURIComponent(regNo)}/`, {
      method: 'DELETE',
    });
    const data = await res.json();
    if (res.ok) {
      notify(data.message);
      loadAll();
    } else {
      notify(data.error || 'Delete failed', 'danger');
    }
  };

  const handleStaffSubmit = async (e) => {
    e.preventDefault();
    const url = stfForm.editing
      ? `/api/staff/${encodeURIComponent(stfForm.unique_id)}/`
      : '/api/staff/';
    const method = stfForm.editing ? 'PUT' : 'POST';

    const res = await fetch(url, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(stfForm),
    });
    const data = await res.json();
    if (!res.ok) {
      notify(data.error || 'Error saving staff', 'danger');
      return;
    }
    notify(data.message || 'Staff saved to MySQL!');
    setStfForm({
      unique_id: '',
      full_name: '',
      department_id: 1,
      email: '',
      phone: '',
      designation: 'Assistant Professor',
      password: 'staff123',
      editing: false,
    });
    loadAll();
  };

  const handleDeleteStaff = async (uid) => {
    if (!confirm(`Delete staff ${uid}?`)) return;
    const res = await fetch(`/api/staff/${encodeURIComponent(uid)}/`, {
      method: 'DELETE',
    });
    const data = await res.json();
    if (res.ok) {
      notify(data.message);
      loadAll();
    } else {
      notify(data.error || 'Delete failed', 'danger');
    }
  };

  return (
    <div>
      {toast && (
        <div className={`alert alert-${toast.type} rounded-3 shadow-sm mb-3`}>
          {toast.msg}
        </div>
      )}

      {/* Live React KPI Strip */}
      {health && (
        <div className="row g-3 mb-4 row-cols-2 row-cols-md-5">
          {[
            ['Admins', health.counts.admins, '#eff6ff', '#2563eb'],
            ['Departments', health.counts.departments, '#fef3c7', '#b45309'],
            ['Staff', health.counts.staff, '#dcfce7', '#15803d'],
            ['Students', health.counts.students, '#eff6ff', '#2563eb'],
            ['Attendance', health.counts.attendance_records, '#fee2e2', '#b91c1c'],
          ].map(([label, val, bg, fg]) => (
            <div className="col" key={label}>
              <div className="saas-card kpi-card p-3">
                <div className="text-secondary small fw-medium">{label}</div>
                <div className="kpi-value mt-1" style={{ color: fg }}>{val}</div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tabs & Search */}
      <div className="saas-card p-3 mb-4 d-flex flex-wrap justify-content-between align-items-center gap-2">
        <div className="btn-group">
          {[
            ['students', 'Students (Live CRUD)'],
            ['staff', 'Staff (Live CRUD)'],
            ['departments', 'Departments'],
            ['marks', 'Internal Marks'],
          ].map(([key, label]) => (
            <button
              key={key}
              type="button"
              className={`btn btn-sm ${activeTab === key ? 'btn-primary' : 'btn-light border'}`}
              onClick={() => setActiveTab(key)}
            >
              {label}
            </button>
          ))}
        </div>
        <div className="d-flex gap-2 align-items-center">
          <input
            type="text"
            className="form-control form-control-sm"
            placeholder="Instant React filter..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <button className="btn btn-sm btn-light border" onClick={loadAll} disabled={loading}>
            <i className="bi bi-arrow-clockwise"></i>
          </button>
        </div>
      </div>

      {/* Students Tab */}
      {activeTab === 'students' && (
        <div className="row g-4">
          <div className="col-lg-8">
            <div className="saas-card overflow-hidden">
              <div className="p-3 px-4 border-bottom fw-bold">
                Students ({filteredStudents.length})
              </div>
              <div className="table-responsive">
                <table className="table table-saas mb-0">
                  <thead>
                    <tr>
                      <th>Reg No</th>
                      <th>Name</th>
                      <th>Class</th>
                      <th>Email</th>
                      <th className="text-end">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredStudents.map((s) => (
                      <tr key={s.register_number}>
                        <td className="fw-semibold">{s.register_number}</td>
                        <td>{s.full_name}</td>
                        <td><span className="badge bg-light text-dark border">{s.class}</span></td>
                        <td className="small text-secondary">{s.email || '-'}</td>
                        <td className="text-end">
                          <button
                            className="btn btn-sm btn-light border me-1"
                            onClick={() =>
                              setStuForm({
                                register_number: s.register_number,
                                full_name: s.full_name,
                                dob: s.dob,
                                class_id: 1,
                                email: s.email || '',
                                phone: s.phone || '',
                                editing: true,
                              })
                            }
                          >
                            <i className="bi bi-pencil"></i>
                          </button>
                          <button
                            className="btn btn-sm btn-outline-danger"
                            onClick={() => handleDeleteStudent(s.register_number)}
                          >
                            <i className="bi bi-trash"></i>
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
              <h6 className="fw-bold mb-3">
                {stuForm.editing ? `Edit ${stuForm.register_number}` : 'Add Student (React)'}
              </h6>
              <form onSubmit={handleStudentSubmit}>
                <div className="mb-2">
                  <label className="small fw-medium">Register Number</label>
                  <input
                    className="form-control form-control-sm"
                    value={stuForm.register_number}
                    disabled={stuForm.editing}
                    required
                    onChange={(e) => setStuForm({ ...stuForm, register_number: e.target.value })}
                  />
                </div>
                <div className="mb-2">
                  <label className="small fw-medium">Full Name</label>
                  <input
                    className="form-control form-control-sm"
                    value={stuForm.full_name}
                    required
                    onChange={(e) => setStuForm({ ...stuForm, full_name: e.target.value })}
                  />
                </div>
                <div className="mb-2">
                  <label className="small fw-medium">Date of Birth</label>
                  <input
                    type="date"
                    className="form-control form-control-sm"
                    value={stuForm.dob}
                    required
                    onChange={(e) => setStuForm({ ...stuForm, dob: e.target.value })}
                  />
                </div>
                <div className="mb-2">
                  <label className="small fw-medium">Email</label>
                  <input
                    type="email"
                    className="form-control form-control-sm"
                    value={stuForm.email}
                    onChange={(e) => setStuForm({ ...stuForm, email: e.target.value })}
                  />
                </div>
                <div className="mb-3">
                  <label className="small fw-medium">Phone</label>
                  <input
                    className="form-control form-control-sm"
                    value={stuForm.phone}
                    onChange={(e) => setStuForm({ ...stuForm, phone: e.target.value })}
                  />
                </div>
                <div className="d-flex gap-2">
                  <button type="submit" className="btn btn-primary btn-sm flex-grow-1">
                    {stuForm.editing ? 'Update in MySQL' : 'Create in MySQL'}
                  </button>
                  {stuForm.editing && (
                    <button
                      type="button"
                      className="btn btn-light border btn-sm"
                      onClick={() =>
                        setStuForm({
                          register_number: '',
                          full_name: '',
                          dob: '2005-06-15',
                          class_id: 1,
                          email: '',
                          phone: '',
                          editing: false,
                        })
                      }
                    >
                      Cancel
                    </button>
                  )}
                </div>
              </form>
            </div>
          </div>
        </div>
      )}

      {/* Staff Tab */}
      {activeTab === 'staff' && (
        <div className="row g-4">
          <div className="col-lg-8">
            <div className="saas-card overflow-hidden">
              <div className="p-3 px-4 border-bottom fw-bold">
                Staff ({filteredStaff.length})
              </div>
              <div className="table-responsive">
                <table className="table table-saas mb-0">
                  <thead>
                    <tr>
                      <th>Unique ID</th>
                      <th>Name</th>
                      <th>Dept</th>
                      <th>Designation</th>
                      <th className="text-end">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredStaff.map((s) => (
                      <tr key={s.unique_id}>
                        <td className="fw-semibold">{s.unique_id}</td>
                        <td>{s.full_name}</td>
                        <td><span className="badge bg-light text-dark border">{s.department}</span></td>
                        <td className="small text-secondary">{s.designation}</td>
                        <td className="text-end">
                          <button
                            className="btn btn-sm btn-light border me-1"
                            onClick={() =>
                              setStfForm({
                                unique_id: s.unique_id,
                                full_name: s.full_name,
                                department_id: s.department_id || 1,
                                email: s.email || '',
                                phone: s.phone || '',
                                designation: s.designation || 'Assistant Professor',
                                password: '',
                                editing: true,
                              })
                            }
                          >
                            <i className="bi bi-pencil"></i>
                          </button>
                          <button
                            className="btn btn-sm btn-outline-danger"
                            onClick={() => handleDeleteStaff(s.unique_id)}
                          >
                            <i className="bi bi-trash"></i>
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
              <h6 className="fw-bold mb-3">
                {stfForm.editing ? `Edit ${stfForm.unique_id}` : 'Add Staff (React)'}
              </h6>
              <form onSubmit={handleStaffSubmit}>
                <div className="mb-2">
                  <label className="small fw-medium">Unique ID</label>
                  <input
                    className="form-control form-control-sm"
                    value={stfForm.unique_id}
                    disabled={stfForm.editing}
                    required
                    onChange={(e) => setStfForm({ ...stfForm, unique_id: e.target.value })}
                  />
                </div>
                <div className="mb-2">
                  <label className="small fw-medium">Full Name</label>
                  <input
                    className="form-control form-control-sm"
                    value={stfForm.full_name}
                    required
                    onChange={(e) => setStfForm({ ...stfForm, full_name: e.target.value })}
                  />
                </div>
                <div className="mb-2">
                  <label className="small fw-medium">Department</label>
                  <select
                    className="form-select form-select-sm"
                    value={stfForm.department_id}
                    onChange={(e) => setStfForm({ ...stfForm, department_id: Number(e.target.value) })}
                  >
                    {departments.map((d) => (
                      <option key={d.id} value={d.id}>{d.code} - {d.name}</option>
                    ))}
                  </select>
                </div>
                <div className="mb-2">
                  <label className="small fw-medium">Designation</label>
                  <input
                    className="form-control form-control-sm"
                    value={stfForm.designation}
                    onChange={(e) => setStfForm({ ...stfForm, designation: e.target.value })}
                  />
                </div>
                <div className="mb-3">
                  <label className="small fw-medium">Email</label>
                  <input
                    type="email"
                    className="form-control form-control-sm"
                    value={stfForm.email}
                    onChange={(e) => setStfForm({ ...stfForm, email: e.target.value })}
                  />
                </div>
                <button type="submit" className="btn btn-success btn-sm w-100">
                  {stfForm.editing ? 'Update Staff in MySQL' : 'Create Staff in MySQL'}
                </button>
              </form>
            </div>
          </div>
        </div>
      )}

      {/* Departments Tab */}
      {activeTab === 'departments' && (
        <div className="row g-3">
          {departments.map((d) => (
            <div className="col-md-4" key={d.id}>
              <div
                className="saas-card kpi-card p-4"
                style={{ cursor: 'pointer' }}
                onClick={() => handleDeptClick(d.id)}
              >
                <span className="badge bg-primary-subtle text-primary mb-2">{d.code}</span>
                <h6 className="fw-bold">{d.name}</h6>
                <div className="small text-secondary">
                  {d.class_count} Classes · {d.staff_count} Staff · {d.student_count} Students
                </div>
              </div>
            </div>
          ))}
          {selectedDept && (
            <div className="col-12">
              <div className="saas-card p-4 mt-2">
                <h6 className="fw-bold mb-3">
                  {selectedDept.department.code} - Class Attendance &amp; Incharge Details
                </h6>
                <div className="table-responsive">
                  <table className="table table-saas mb-0">
                    <thead>
                      <tr>
                        <th>Class</th>
                        <th>Class Incharge</th>
                        <th>Students</th>
                        <th>Working Days</th>
                        <th>Present</th>
                        <th>Absent</th>
                        <th>Attendance %</th>
                      </tr>
                    </thead>
                    <tbody>
                      {selectedDept.classes.map((c) => (
                        <tr key={c.id}>
                          <td className="fw-bold">{c.name}</td>
                          <td>{c.class_incharge || 'Unassigned'}</td>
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
            </div>
          )}
        </div>
      )}

      {/* Internal Marks Tab */}
      {activeTab === 'marks' && (
        <div className="saas-card overflow-hidden">
          <div className="p-3 px-4 border-bottom d-flex justify-content-between align-items-center">
            <span className="fw-bold">Subject-wise Internal Marks ({marks.length})</span>
            <div className="d-flex gap-1 flex-wrap">
              {rules.map((r) => (
                <span key={r.id} className="badge bg-primary-subtle text-primary">
                  {r.min_percentage}-{r.max_percentage}%: {r.marks_awarded}m
                </span>
              ))}
            </div>
          </div>
          <div className="table-responsive">
            <table className="table table-saas mb-0">
              <thead>
                <tr>
                  <th>Reg No</th>
                  <th>Student</th>
                  <th>Subject</th>
                  <th>Attendance %</th>
                  <th>Total Marks</th>
                </tr>
              </thead>
              <tbody>
                {marks.map((m, i) => (
                  <tr key={i}>
                    <td className="fw-semibold">{m.register_number}</td>
                    <td>{m.student_name}</td>
                    <td>{m.subject_code} - {m.subject_name}</td>
                    <td>{m.attendance_percentage}%</td>
                    <td className="fw-bold text-primary">{m.total_marks} / {m.max_marks}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

ReactDOM.createRoot(document.getElementById('reactPortalRoot')).render(<ReactPortalApp />);
