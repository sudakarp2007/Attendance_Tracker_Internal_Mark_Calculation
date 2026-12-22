import { useEffect, useState } from 'react';
import { apiRequest } from '../api';
import DashboardLayout from '../components/DashboardLayout';
import { useAuth } from '../context/AuthContext';

export default function StaffDashboard() {
  const { auth } = useAuth();
  const uniqueId = auth?.user?.unique_id;

  const [tab, setTab] = useState('home'); // home | incharge | marks | reports | subjects | mark_att | records
  const [ws, setWs] = useState(null);
  const [notice, setNotice] = useState({ type: '', text: '' });
  const [search, setSearch] = useState('');

  // Class Incharge selection
  const [selectedClassId, setSelectedClassId] = useState('');

  // Student CRUD form
  const [stuForm, setStuForm] = useState({
    editing: false,
    register_number: '',
    roll_number: '',
    full_name: '',
    dob: '2005-06-15',
    phone: '',
    email: '',
  });
  const [stuDetail, setStuDetail] = useState(null);

  // Internal marks state
  const [selectedSubjId, setSelectedSubjId] = useState('');
  const [markRows, setMarkRows] = useState([]);
  const [rules, setRules] = useState([]);

  // Reports state
  const [reports, setReports] = useState([]);

  // Handling Subjects attendance state
  const [activeAlloc, setActiveAlloc] = useState(null);
  const [attDate, setAttDate] = useState(new Date().toISOString().slice(0, 10));
  const [attSheet, setAttSheet] = useState(null);
  const [attStatusMap, setAttStatusMap] = useState({});
  const [attRecords, setAttRecords] = useState([]);

  const showNotice = (text, type = 'success') => {
    setNotice({ text, type });
    setTimeout(() => setNotice({ text: '', type: '' }), 4000);
  };

  const loadWorkspace = async () => {
    if (!uniqueId) return;
    try {
      const data = await apiRequest(`/api/staff/${encodeURIComponent(uniqueId)}/workspace/`);
      setWs(data);
      if (data.incharge_class) {
        setSelectedClassId(String(data.incharge_class.id));
      }
      if (data.class_stats?.subjects?.length && !selectedSubjId) {
        setSelectedSubjId(String(data.class_stats.subjects[0].id));
      }
    } catch (err) {
      showNotice(err.message, 'danger');
    }
  };

  useEffect(() => {
    loadWorkspace();
    apiRequest('/api/mark-rules/').then((d) => setRules(d.rules || [])).catch(() => {});
  }, [uniqueId]);

  useEffect(() => {
    if (tab === 'marks' && selectedSubjId && uniqueId) {
      apiRequest(`/api/staff/${encodeURIComponent(uniqueId)}/internal-marks/?subject_id=${selectedSubjId}`)
        .then((d) => setMarkRows(d.rows || []))
        .catch(() => {});
    }
  }, [tab, selectedSubjId, uniqueId]);

  useEffect(() => {
    if (tab === 'reports' && uniqueId && ws?.incharge_class) {
      apiRequest(`/api/staff/${encodeURIComponent(uniqueId)}/reports/`)
        .then((d) => setReports(d.reports || []))
        .catch(() => {});
    }
  }, [tab, uniqueId, ws?.incharge_class]);

  const loadAllocationSheet = async (alloc, dateStr) => {
    setActiveAlloc(alloc);
    setAttDate(dateStr);
    const data = await apiRequest(`/api/allocations/${alloc.id}/attendance/?date=${dateStr}`);
    setAttSheet(data);
    const map = {};
    (data.students || []).forEach((s) => {
      map[s.register_number] = 'PRESENT';
    });
    setAttStatusMap(map);
  };

  const loadAllocationRecords = async (alloc) => {
    setActiveAlloc(alloc);
    const data = await apiRequest(`/api/attendance/?class_id=${alloc.class_id}&subject_id=${alloc.subject_id}`);
    setAttRecords(data.attendance || []);
    setTab('records');
  };

  const handleUpdateInchargeClass = async (e) => {
    e.preventDefault();
    if (!selectedClassId) return;
    try {
      const res = await apiRequest(`/api/staff/${encodeURIComponent(uniqueId)}/incharge-class/`, {
        method: 'POST',
        body: JSON.stringify({ class_section_id: selectedClassId }),
      });
      showNotice(res.message);
      loadWorkspace();
    } catch (err) {
      showNotice(err.message, 'danger');
    }
  };

  const handleStudentSave = async (e) => {
    e.preventDefault();
    try {
      if (stuForm.editing) {
        await apiRequest(`/api/students/${encodeURIComponent(stuForm.register_number)}/`, {
          method: 'PUT',
          body: JSON.stringify(stuForm),
        });
        showNotice('Student updated.');
      } else {
        await apiRequest('/api/students/', {
          method: 'POST',
          body: JSON.stringify({
            ...stuForm,
            class_id: ws.incharge_class.id,
          }),
        });
        showNotice('Student added.');
      }
      setStuForm({ editing: false, register_number: '', roll_number: '', full_name: '', dob: '2005-06-15', phone: '', email: '' });
      loadWorkspace();
    } catch (err) {
      showNotice(err.message, 'danger');
    }
  };

  const handleDeleteStudent = async (regNo) => {
    if (!confirm(`Delete student ${regNo}?`)) return;
    try {
      await apiRequest(`/api/students/${encodeURIComponent(regNo)}/`, { method: 'DELETE' });
      showNotice(`Student ${regNo} deleted.`);
      loadWorkspace();
    } catch (err) {
      showNotice(err.message, 'danger');
    }
  };

  const handleRecalculateAll = async () => {
    try {
      const res = await apiRequest(`/api/staff/${encodeURIComponent(uniqueId)}/internal-marks/`, {
        method: 'POST',
        body: JSON.stringify({ action: 'recalculate_all' }),
      });
      showNotice(res.message);
      if (selectedSubjId) {
        const d = await apiRequest(`/api/staff/${encodeURIComponent(uniqueId)}/internal-marks/?subject_id=${selectedSubjId}`);
        setMarkRows(d.rows || []);
      }
    } catch (err) {
      showNotice(err.message, 'danger');
    }
  };

  const handleSaveMarks = async (e) => {
    e.preventDefault();
    try {
      const res = await apiRequest(`/api/staff/${encodeURIComponent(uniqueId)}/internal-marks/`, {
        method: 'POST',
        body: JSON.stringify({
          action: 'save_subject',
          subject_id: selectedSubjId,
          marks: markRows.map((r) => ({ student_id: r.student_id, assessment_marks: r.assessment_marks })),
        }),
      });
      showNotice(res.message);
      const d = await apiRequest(`/api/staff/${encodeURIComponent(uniqueId)}/internal-marks/?subject_id=${selectedSubjId}`);
      setMarkRows(d.rows || []);
    } catch (err) {
      showNotice(err.message, 'danger');
    }
  };

  const handleSubmitAttendance = async (e) => {
    e.preventDefault();
    try {
      const records = Object.entries(attStatusMap).map(([register_number, status]) => ({
        register_number,
        status,
      }));
      const res = await apiRequest('/api/attendance/mark/', {
        method: 'POST',
        body: JSON.stringify({
          class_id: activeAlloc.class_id,
          subject_id: activeAlloc.subject_id,
          date: attDate,
          staff_unique_id: uniqueId,
          records,
        }),
      });
      showNotice(res.message);
      loadAllocationRecords(activeAlloc);
    } catch (err) {
      showNotice(err.message, 'danger');
    }
  };

  const exportCsv = () => {
    const header = 'Register No,Roll No,Name,Total,Present,Absent,Attendance %,Avg Internal\n';
    const body = reports
      .map((r) => `${r.register_number},${r.roll_number},"${r.full_name}",${r.total_days},${r.present_days},${r.absent_days},${r.percentage},${r.avg_internal}`)
      .join('\n');
    const blob = new Blob([header + body], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${ws?.incharge_class?.display_name || 'class'}_report.csv`;
    a.click();
  };

  const isInchargeAuth = ws?.staff?.is_class_incharge_authorized;
  const sidebarItems = [
    { key: 'home', label: 'Staff Dashboard', icon: 'bi-grid-1x2-fill' },
    ...(isInchargeAuth
      ? [
          { key: 'incharge', label: 'Class Incharge', icon: 'bi-people-fill' },
          { key: 'create_student', label: 'Create New User', icon: 'bi-person-plus-fill' },
          { key: 'marks', label: 'Internal Marks', icon: 'bi-calculator' },
          { key: 'reports', label: 'Class Reports', icon: 'bi-bar-chart-line' },
        ]
      : []),
    { key: 'subjects', label: 'Handling Subjects', icon: 'bi-journal-check' },
  ];

  const filteredStudents = (ws?.students || []).filter(
    (s) =>
      s.register_number.toLowerCase().includes(search.toLowerCase()) ||
      s.full_name.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <DashboardLayout
      breadcrumb="Staff Portal"
      heading={`Welcome, ${auth?.user?.full_name || 'Staff'}`}
      sidebarItems={sidebarItems}
      activeKey={tab}
      onSelectNav={(k) => {
        if (k === 'create_student') {
          setStuForm({ editing: false, register_number: '', roll_number: '', full_name: '', dob: '2005-06-15', phone: '', email: '' });
          setTab('incharge');
        } else {
          setTab(k);
        }
      }}
      topbarActions={
        <>
          {isInchargeAuth && (
            <button
              type="button"
              className="btn btn-light border btn-sm rounded-3"
              title="Create New Student User"
              onClick={() => {
                setStuForm({ editing: false, register_number: '', roll_number: '', full_name: '', dob: '2005-06-15', phone: '', email: '' });
                setTab('incharge');
              }}
            >
              <i className="bi bi-person-plus-fill text-primary me-1" /> Create User
            </button>
          )}
          <span className="badge bg-light text-dark border px-3 py-2 rounded-3">
            <i className="bi bi-person-badge me-1 text-primary" /> {uniqueId}
          </span>
          <span className="badge bg-primary-subtle text-primary border border-primary-subtle px-3 py-2 rounded-3">
            Dept: {auth?.user?.department}
          </span>
        </>
      }
    >
      {notice.text && (
        <div className={`alert alert-${notice.type} rounded-3 mb-3`}>{notice.text}</div>
      )}

      {/* HOME: Two Main Cards */}
      {tab === 'home' && ws && (
        <div className="row g-4 mt-1">
          <div className="col-md-6">
            <div className="saas-card p-4 h-100 d-flex flex-column">
              <div className="d-flex justify-content-between align-items-start mb-3">
                <div className="kpi-icon-pill" style={{ background: '#eff6ff', color: '#2563eb', width: 52, height: 52, fontSize: '1.5rem' }}>
                  <i className="bi bi-people-fill" />
                </div>
                <span className={`status-pill ${isInchargeAuth ? 'pill-present' : 'pill-warning'}`}>
                  {isInchargeAuth ? 'Authorized' : 'Not Assigned'}
                </span>
              </div>
              <h4 className="fw-bold mb-2">Class Incharge</h4>
              <p className="text-secondary small flex-grow-1">
                {ws.incharge_class
                  ? `Currently assigned to ${ws.incharge_class.display_name}. Manage students, view reports, and calculate internal marks.`
                  : isInchargeAuth
                  ? 'Select your class section to manage students, attendance reports, and internal marks.'
                  : 'Restricted to authorized Class Incharge staff.'}
              </p>
              {isInchargeAuth ? (
                <button className="btn btn-primary w-100 py-2 mt-2" onClick={() => setTab('incharge')}>
                  <i className="bi bi-arrow-right-circle me-1" /> Open Class Incharge Workspace
                </button>
              ) : (
                <button className="btn btn-light border w-100 py-2 mt-2" disabled>
                  Restricted to Class Incharges
                </button>
              )}
            </div>
          </div>

          <div className="col-md-6">
            <div className="saas-card p-4 h-100 d-flex flex-column">
              <div className="d-flex justify-content-between align-items-start mb-3">
                <div className="kpi-icon-pill" style={{ background: '#dcfce7', color: '#15803d', width: 52, height: 52, fontSize: '1.5rem' }}>
                  <i className="bi bi-journal-check" />
                </div>
                <span className="status-pill pill-info">{ws.allocations.length} Subjects</span>
              </div>
              <h4 className="fw-bold mb-2">Handling Subjects</h4>
              <p className="text-secondary small flex-grow-1">
                View all subjects and classes allocated to you, mark daily attendance (Present / Absent) without duplicates, and review records.
              </p>
              <button className="btn btn-success w-100 py-2 mt-2" style={{ borderRadius: 10 }} onClick={() => setTab('subjects')}>
                <i className="bi bi-calendar2-check me-1" /> Open Handling Subjects
              </button>
            </div>
          </div>
        </div>
      )}

      {/* CLASS INCHARGE WORKSPACE */}
      {tab === 'incharge' && ws && (
        <>
          <div className="saas-card p-3 px-4 mb-4">
            <form onSubmit={handleUpdateInchargeClass} className="row g-2 align-items-center">
              <div className="col-md-4">
                <div className="fw-semibold small">Class Incharge Assignment</div>
                <small className="text-secondary">Select or change the class you are responsible for</small>
              </div>
              <div className="col-md-5">
                <select className="form-select form-select-sm" value={selectedClassId} onChange={(e) => setSelectedClassId(e.target.value)}>
                  <option value="">-- Choose Class Section --</option>
                  {ws.available_classes.map((c) => (
                    <option key={c.id} value={c.id}>{c.display_name}</option>
                  ))}
                </select>
              </div>
              <div className="col-md-3">
                <button type="submit" className="btn btn-primary btn-sm w-100">Update Assignment</button>
              </div>
            </form>
          </div>

          {ws.incharge_class && (
            <>
              <div className="row g-3 mb-4">
                <div className="col-sm-6 col-xl-3">
                  <div className="saas-card kpi-card">
                    <div className="text-secondary small fw-medium mb-1">Total Students</div>
                    <div className="kpi-value">{ws.class_stats.total_students}</div>
                  </div>
                </div>
                <div className="col-sm-6 col-xl-3">
                  <div className="saas-card kpi-card">
                    <div className="text-secondary small fw-medium mb-1">Class Attendance %</div>
                    <div className="kpi-value">{ws.class_stats.avg_attendance}%</div>
                  </div>
                </div>
                <div className="col-sm-6 col-xl-3">
                  <div className="saas-card kpi-card">
                    <div className="text-secondary small fw-medium mb-1">Present Entries</div>
                    <div className="kpi-value text-success">{ws.class_stats.present}</div>
                  </div>
                </div>
                <div className="col-sm-6 col-xl-3">
                  <div className="saas-card kpi-card">
                    <div className="text-secondary small fw-medium mb-1">Absent Entries</div>
                    <div className="kpi-value text-danger">{ws.class_stats.absent}</div>
                  </div>
                </div>
              </div>

              <div className="row g-4">
                <div className="col-lg-8">
                  <div className="saas-card overflow-hidden">
                    <div className="p-3 px-4 border-bottom d-flex justify-content-between align-items-center gap-2">
                      <h6 className="fw-bold mb-0">Students in {ws.incharge_class.display_name}</h6>
                      <input
                        className="form-control form-control-sm w-auto"
                        placeholder="Search name, reg no..."
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                      />
                    </div>
                    <div className="table-responsive">
                      <table className="table table-saas mb-0">
                        <thead>
                          <tr>
                            <th>Reg No</th>
                            <th>Name</th>
                            <th>DOB</th>
                            <th className="text-end">Actions</th>
                          </tr>
                        </thead>
                        <tbody>
                          {filteredStudents.map((stu) => (
                            <tr key={stu.register_number}>
                              <td className="fw-semibold">{stu.register_number}</td>
                              <td>{stu.full_name}</td>
                              <td>{stu.dob}</td>
                              <td className="text-end">
                                <button
                                  className="btn btn-sm btn-light border me-1"
                                  title="View Performance"
                                  onClick={async () => {
                                    const ov = await apiRequest(`/api/students/${encodeURIComponent(stu.register_number)}/overview/`);
                                    setStuDetail(ov);
                                  }}
                                >
                                  <i className="bi bi-eye" />
                                </button>
                                <button
                                  className="btn btn-sm btn-light border me-1"
                                  onClick={() => setStuForm({ editing: true, ...stu })}
                                >
                                  <i className="bi bi-pencil" />
                                </button>
                                <button
                                  className="btn btn-sm btn-outline-danger"
                                  onClick={() => handleDeleteStudent(stu.register_number)}
                                >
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
                    <h6 className="fw-bold mb-3">{stuForm.editing ? `Edit ${stuForm.register_number}` : 'Add New Student'}</h6>
                    <form onSubmit={handleStudentSave}>
                      <div className="mb-2">
                        <label className="small fw-medium">Full Name</label>
                        <input className="form-control form-control-sm" value={stuForm.full_name} onChange={(e) => setStuForm({ ...stuForm, full_name: e.target.value })} required />
                      </div>
                      <div className="mb-2">
                        <label className="small fw-medium">Register Number</label>
                        <input className="form-control form-control-sm" value={stuForm.register_number} disabled={stuForm.editing} onChange={(e) => setStuForm({ ...stuForm, register_number: e.target.value })} required />
                      </div>
                      <div className="mb-2">
                        <label className="small fw-medium">Date of Birth</label>
                        <input type="date" className="form-control form-control-sm" value={stuForm.dob} onChange={(e) => setStuForm({ ...stuForm, dob: e.target.value })} required />
                      </div>
                      <div className="mb-2">
                        <label className="small fw-medium">Email</label>
                        <input type="email" className="form-control form-control-sm" value={stuForm.email} onChange={(e) => setStuForm({ ...stuForm, email: e.target.value })} />
                      </div>
                      <div className="mb-3">
                        <label className="small fw-medium">Phone</label>
                        <input className="form-control form-control-sm" value={stuForm.phone} onChange={(e) => setStuForm({ ...stuForm, phone: e.target.value })} />
                      </div>
                      <div className="d-flex gap-2">
                        <button type="submit" className="btn btn-primary btn-sm flex-grow-1">Save Student</button>
                        {stuForm.editing && (
                          <button type="button" className="btn btn-light border btn-sm" onClick={() => setStuForm({ editing: false, register_number: '', roll_number: '', full_name: '', dob: '2005-06-15', phone: '', email: '' })}>
                            Cancel
                          </button>
                        )}
                      </div>
                    </form>
                  </div>
                </div>
              </div>

              {stuDetail && (
                <div className="saas-card p-4 mt-4">
                  <div className="d-flex justify-content-between align-items-center mb-3">
                    <h6 className="fw-bold mb-0">
                      Performance Details: {stuDetail.student.full_name} ({stuDetail.student.register_number})
                    </h6>
                    <button className="btn btn-sm btn-light border" onClick={() => setStuDetail(null)}>Close</button>
                  </div>
                  <div className="small text-secondary mb-2">
                    Working: <strong>{stuDetail.total_working_days}</strong> · Present: <strong className="text-success">{stuDetail.total_present_days}</strong> · Absent: <strong className="text-danger">{stuDetail.total_absent_days}</strong> · Overall: <strong>{stuDetail.overall_percentage}%</strong>
                  </div>
                  <div className="table-responsive">
                    <table className="table table-saas mb-0">
                      <thead>
                        <tr><th>Subject</th><th>Present/Total</th><th>Attendance %</th><th>Total Marks</th></tr>
                      </thead>
                      <tbody>
                        {stuDetail.subject_wise_internal_marks.map((s) => (
                          <tr key={s.subject_code}>
                            <td className="fw-semibold">{s.subject_code} - {s.subject_name}</td>
                            <td>{s.present_days}/{s.total_classes}</td>
                            <td>{s.attendance_percentage}%</td>
                            <td className="fw-bold text-primary">{s.total_marks} / {s.max_marks}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </>
          )}
        </>
      )}

      {/* INTERNAL MARKS CALCULATOR */}
      {tab === 'marks' && ws && (
        <div className="saas-card overflow-hidden">
          <div className="p-3 px-4 border-bottom d-flex flex-wrap justify-content-between align-items-center gap-2">
            <div className="d-flex align-items-center gap-3">
              <h6 className="fw-bold mb-0">Internal Marks Calculator</h6>
              <select className="form-select form-select-sm w-auto" value={selectedSubjId} onChange={(e) => setSelectedSubjId(e.target.value)}>
                {(ws.class_stats?.subjects || []).map((s) => (
                  <option key={s.id} value={s.id}>{s.code} - {s.name} (Max {s.max_marks})</option>
                ))}
              </select>
            </div>
            <button className="btn btn-primary btn-sm" onClick={handleRecalculateAll}>
              <i className="bi bi-arrow-repeat me-1" /> Recalculate All from Attendance
            </button>
          </div>
          <div className="px-4 py-2 bg-light border-bottom d-flex gap-1 flex-wrap small">
            <span className="fw-semibold me-2">Slabs:</span>
            {rules.map((r) => (
              <span key={r.id} className="badge bg-primary-subtle text-primary">
                {r.min_percentage}-{r.max_percentage}%: {r.marks_awarded}m
              </span>
            ))}
          </div>
          <form onSubmit={handleSaveMarks}>
            <div className="table-responsive">
              <table className="table table-saas mb-0">
                <thead>
                  <tr>
                    <th>Reg No</th>
                    <th>Name</th>
                    <th>P / Total</th>
                    <th>Attendance %</th>
                    <th>Att. Marks</th>
                    <th style={{ width: 140 }}>Assessment</th>
                    <th>Total Internal</th>
                  </tr>
                </thead>
                <tbody>
                  {markRows.map((r, idx) => (
                    <tr key={r.student_id}>
                      <td className="fw-semibold">{r.register_number}</td>
                      <td>{r.full_name}</td>
                      <td>{r.present_days} / {r.total_classes}</td>
                      <td>{r.attendance_percentage}%</td>
                      <td className="fw-semibold">{r.attendance_marks}</td>
                      <td>
                        <input
                          type="number"
                          step="0.5"
                          min="0"
                          max={r.max_marks}
                          className="form-control form-control-sm"
                          value={r.assessment_marks}
                          onChange={(e) => {
                            const updated = [...markRows];
                            updated[idx] = { ...r, assessment_marks: e.target.value };
                            setMarkRows(updated);
                          }}
                        />
                      </td>
                      <td className="fw-bold text-primary">{r.total_marks} / {r.max_marks}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {markRows.length > 0 && (
              <div className="p-3 px-4 border-top bg-light text-end">
                <button type="submit" className="btn btn-primary px-4">Save Internal Marks</button>
              </div>
            )}
          </form>
        </div>
      )}

      {/* CLASS REPORTS */}
      {tab === 'reports' && (
        <div className="saas-card overflow-hidden">
          <div className="p-3 px-4 border-bottom d-flex justify-content-between align-items-center">
            <h6 className="fw-bold mb-0">Class Attendance &amp; Performance Report</h6>
            <button className="btn btn-outline-primary btn-sm" onClick={exportCsv}>
              <i className="bi bi-download me-1" /> Export CSV
            </button>
          </div>
          <div className="table-responsive">
            <table className="table table-saas mb-0">
              <thead>
                <tr>
                  <th>Reg No</th>
                  <th>Name</th>
                  <th>Total</th>
                  <th>Present</th>
                  <th>Absent</th>
                  <th>Attendance %</th>
                  <th>Avg Internal</th>
                </tr>
              </thead>
              <tbody>
                {reports.map((r) => (
                  <tr key={r.register_number}>
                    <td className="fw-semibold">{r.register_number}</td>
                    <td>{r.full_name}</td>
                    <td>{r.total_days}</td>
                    <td><span className="status-pill pill-present">{r.present_days}</span></td>
                    <td><span className="status-pill pill-absent">{r.absent_days}</span></td>
                    <td className="fw-bold">{r.percentage}%</td>
                    <td className="fw-bold text-primary">{r.avg_internal}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* HANDLING SUBJECTS */}
      {tab === 'subjects' && ws && (
        <div className="row g-3">
          {ws.allocations.map((alloc) => (
            <div className="col-md-6 col-xl-4" key={alloc.id}>
              <div className="saas-card p-4 h-100 d-flex flex-column">
                <div className="d-flex justify-content-between align-items-start mb-2">
                  <span className="badge bg-primary-subtle text-primary fw-semibold">{alloc.subject_code}</span>
                  <span className="badge bg-light text-dark border">{alloc.student_count} Students</span>
                </div>
                <h5 className="fw-bold mb-1">{alloc.subject_name}</h5>
                <p className="text-secondary small mb-3">
                  <i className="bi bi-building me-1" /> {alloc.class_name}
                </p>
                <div className="mt-auto d-flex gap-2">
                  <button
                    className="btn btn-primary btn-sm flex-grow-1"
                    onClick={() => {
                      loadAllocationSheet(alloc, attDate);
                      setTab('mark_att');
                    }}
                  >
                    <i className="bi bi-check2-square me-1" /> Mark Attendance
                  </button>
                  <button
                    className="btn btn-light border btn-sm"
                    onClick={() => loadAllocationRecords(alloc)}
                  >
                    <i className="bi bi-clock-history me-1" /> Records
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* MARK ATTENDANCE */}
      {tab === 'mark_att' && attSheet && (
        <>
          <div className="saas-card p-3 px-4 mb-4 d-flex flex-wrap justify-content-between align-items-center gap-2">
            <div>
              <div className="fw-bold">{attSheet.allocation.subject_code} - {attSheet.allocation.subject_name}</div>
              <small className="text-secondary">{attSheet.allocation.class_name}</small>
            </div>
            <div className="d-flex gap-2 align-items-center">
              <input
                type="date"
                className="form-control form-control-sm"
                value={attDate}
                onChange={(e) => loadAllocationSheet(activeAlloc, e.target.value)}
              />
              <button className="btn btn-sm btn-light border" onClick={() => setTab('subjects')}>Back</button>
            </div>
          </div>

          {attSheet.already_marked ? (
            <div className="saas-card overflow-hidden">
              <div className="alert alert-info m-3 rounded-3">
                Attendance for <strong>{attSheet.allocation.subject_code}</strong> on <strong>{attDate}</strong> is already recorded (duplicate prevented).
              </div>
              <div className="table-responsive">
                <table className="table table-saas mb-0">
                  <thead><tr><th>Reg No</th><th>Name</th><th>Status</th></tr></thead>
                  <tbody>
                    {attSheet.existing_records.map((r) => (
                      <tr key={r.id}>
                        <td className="fw-semibold">{r.register_number}</td>
                        <td>{r.full_name}</td>
                        <td><span className={`status-pill ${r.status === 'PRESENT' ? 'pill-present' : 'pill-absent'}`}>{r.status}</span></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ) : (
            <div className="saas-card overflow-hidden">
              <form onSubmit={handleSubmitAttendance}>
                <div className="p-3 px-4 border-bottom d-flex justify-content-between align-items-center">
                  <h6 className="fw-bold mb-0">Student Attendance Sheet ({attDate})</h6>
                  <div className="d-flex gap-2">
                    <button type="button" className="btn btn-sm btn-outline-success" onClick={() => {
                      const m = {};
                      attSheet.students.forEach((s) => (m[s.register_number] = 'PRESENT'));
                      setAttStatusMap(m);
                    }}>Mark All Present</button>
                    <button type="button" className="btn btn-sm btn-outline-danger" onClick={() => {
                      const m = {};
                      attSheet.students.forEach((s) => (m[s.register_number] = 'ABSENT'));
                      setAttStatusMap(m);
                    }}>Mark All Absent</button>
                  </div>
                </div>
                <div className="table-responsive">
                  <table className="table table-saas mb-0">
                    <thead><tr><th>Reg No</th><th>Name</th><th className="text-center">Status</th></tr></thead>
                    <tbody>
                      {attSheet.students.map((s) => (
                        <tr key={s.register_number}>
                          <td className="fw-semibold">{s.register_number}</td>
                          <td>{s.full_name}</td>
                          <td className="text-center">
                            <div className="btn-group btn-group-sm">
                              <button
                                type="button"
                                className={`btn ${attStatusMap[s.register_number] === 'PRESENT' ? 'btn-success' : 'btn-outline-success'}`}
                                onClick={() => setAttStatusMap({ ...attStatusMap, [s.register_number]: 'PRESENT' })}
                              >Present</button>
                              <button
                                type="button"
                                className={`btn ${attStatusMap[s.register_number] === 'ABSENT' ? 'btn-danger' : 'btn-outline-danger'}`}
                                onClick={() => setAttStatusMap({ ...attStatusMap, [s.register_number]: 'ABSENT' })}
                              >Absent</button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <div className="p-3 px-4 border-top bg-light text-end">
                  <button type="submit" className="btn btn-primary px-4">Submit Attendance</button>
                </div>
              </form>
            </div>
          )}
        </>
      )}

      {/* ATTENDANCE RECORDS */}
      {tab === 'records' && activeAlloc && (
        <div className="saas-card overflow-hidden">
          <div className="p-3 px-4 border-bottom d-flex justify-content-between align-items-center">
            <h6 className="fw-bold mb-0">{activeAlloc.subject_code} - {activeAlloc.class_name} Records</h6>
            <button className="btn btn-sm btn-light border" onClick={() => setTab('subjects')}>Back</button>
          </div>
          <div className="table-responsive">
            <table className="table table-saas mb-0">
              <thead><tr><th>Date</th><th>Reg No</th><th>Name</th><th>Status</th></tr></thead>
              <tbody>
                {attRecords.map((r) => (
                  <tr key={r.id}>
                    <td>{r.date}</td>
                    <td className="fw-semibold">{r.register_number}</td>
                    <td>{r.student_name}</td>
                    <td><span className={`status-pill ${r.status === 'PRESENT' ? 'pill-present' : 'pill-absent'}`}>{r.status}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}
