import json
import uuid
from datetime import date, timedelta
from decimal import Decimal

from django.db import IntegrityError, connection, transaction
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .models import (
    Attendance,
    ClassSection,
    CollegeAdmin,
    Department,
    InternalMark,
    InternalMarkRule,
    PasswordResetToken,
    Staff,
    Student,
    Subject,
    SubjectAllocation,
    User,
)
from .services import (
    get_student_overview,
    get_student_subject_stats,
    recalculate_class_internal_marks,
)


@require_GET
def api_health(request):
    return JsonResponse({
        'status': 'ok',
        'database': 'college_attendance_demo',
        'counts': {
            'admins': CollegeAdmin.objects.count(),
            'departments': Department.objects.count(),
            'classes': ClassSection.objects.count(),
            'staff': Staff.objects.count(),
            'students': Student.objects.count(),
            'attendance_records': Attendance.objects.count(),
        },
    })


@csrf_exempt
@require_http_methods(['GET', 'POST'])
def api_departments(request):
    if request.method == 'POST':
        try:
            payload = json.loads(request.body.decode('utf-8'))
        except Exception:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        code = (payload.get('code') or '').strip().upper()
        name = (payload.get('name') or '').strip()
        desc = (payload.get('description') or '').strip()
        if not code or not name:
            return JsonResponse({'error': 'code and name are required'}, status=400)
        if Department.objects.filter(code__iexact=code).exists():
            return JsonResponse({'error': f'Department {code} already exists'}, status=409)
        d = Department.objects.create(code=code, name=name, description=desc)
        return JsonResponse({'message': 'Department created', 'department': {'id': d.id, 'code': d.code, 'name': d.name}}, status=201)

    depts = Department.objects.annotate(
        class_count=Count('classes', distinct=True),
        staff_count=Count('staff_members', distinct=True),
        student_count=Count('classes__students', distinct=True),
    )
    data = [
        {
            'id': d.id,
            'code': d.code,
            'name': d.name,
            'class_count': d.class_count,
            'staff_count': d.staff_count,
            'student_count': d.student_count,
        }
        for d in depts
    ]
    return JsonResponse({'departments': data})


@require_GET
def api_department_detail(request, dept_id):
    dept = get_object_or_404(Department, id=dept_id)
    classes = dept.classes.select_related('class_incharge__user').annotate(
        student_count=Count('students', distinct=True),
        working_days=Count('attendances__date', distinct=True),
        present_count=Count('attendances', filter=Q(attendances__status=Attendance.Status.PRESENT), distinct=True),
        absent_count=Count('attendances', filter=Q(attendances__status=Attendance.Status.ABSENT), distinct=True),
    )
    class_list = []
    for c in classes:
        tot = c.present_count + c.absent_count
        pct = round(c.present_count * 100.0 / tot, 1) if tot else 0.0
        class_list.append({
            'id': c.id,
            'name': c.display_name,
            'academic_year': c.academic_year,
            'class_incharge': c.class_incharge.user.get_display_name() if c.class_incharge else None,
            'student_count': c.student_count,
            'working_days': c.working_days,
            'present_count': c.present_count,
            'absent_count': c.absent_count,
            'attendance_percentage': pct,
        })
    return JsonResponse({
        'department': {'id': dept.id, 'code': dept.code, 'name': dept.name},
        'classes': class_list,
    })


@csrf_exempt
@require_http_methods(['GET', 'POST'])
def api_staff_list(request):
    if request.method == 'POST':
        try:
            payload = json.loads(request.body.decode('utf-8'))
        except Exception:
            return JsonResponse({'error': 'Invalid JSON payload'}, status=400)

        uid = (payload.get('unique_id') or '').strip()
        full_name = (payload.get('full_name') or '').strip()
        dept_id = payload.get('department_id')
        password = payload.get('password') or 'staff123'
        email = (payload.get('email') or '').strip()
        designation = (payload.get('designation') or 'Assistant Professor').strip()
        phone = (payload.get('phone') or '').strip()
        is_incharge = bool(payload.get('is_class_incharge_authorized', False))

        if not uid or not full_name or not dept_id:
            return JsonResponse({'error': 'unique_id, full_name, and department_id are required'}, status=400)
        if Staff.objects.filter(unique_id__iexact=uid).exists() or User.objects.filter(username__iexact=uid).exists():
            return JsonResponse({'error': f'Staff {uid} already exists'}, status=409)

        dept = get_object_or_404(Department, id=dept_id)
        with transaction.atomic():
            user = User.objects.create_user(
                username=uid,
                email=email,
                full_name=full_name,
                role=User.Role.STAFF,
                password=password,
            )
            stf = Staff.objects.create(
                user=user,
                unique_id=uid,
                department=dept,
                designation=designation,
                phone=phone,
                is_class_incharge_authorized=is_incharge,
            )
        return JsonResponse({
            'message': 'Staff created',
            'staff': {
                'id': stf.id,
                'unique_id': stf.unique_id,
                'full_name': stf.user.get_display_name(),
                'email': stf.user.email,
                'department': stf.department.code,
                'designation': stf.designation,
            },
        }, status=201)

    staff_qs = Staff.objects.select_related('user', 'department', 'incharge_class')
    data = [
        {
            'id': s.id,
            'unique_id': s.unique_id,
            'full_name': s.user.get_display_name(),
            'email': s.user.email,
            'phone': s.phone,
            'department_id': s.department_id,
            'department': s.department.code,
            'designation': s.designation,
            'is_class_incharge_authorized': s.is_class_incharge_authorized,
            'incharge_class': s.incharge_class.display_name if getattr(s, 'incharge_class', None) else None,
        }
        for s in staff_qs
    ]
    return JsonResponse({'count': len(data), 'staff': data})


@csrf_exempt
@require_http_methods(['GET', 'PUT', 'DELETE'])
def api_staff_detail(request, unique_id):
    stf = get_object_or_404(
        Staff.objects.select_related('user', 'department', 'incharge_class'),
        unique_id__iexact=unique_id,
    )
    if request.method == 'GET':
        return JsonResponse({
            'id': stf.id,
            'unique_id': stf.unique_id,
            'full_name': stf.user.get_display_name(),
            'email': stf.user.email,
            'phone': stf.phone,
            'department_id': stf.department_id,
            'department': stf.department.code,
            'designation': stf.designation,
            'is_class_incharge_authorized': stf.is_class_incharge_authorized,
        })

    if request.method == 'PUT':
        try:
            payload = json.loads(request.body.decode('utf-8'))
        except Exception:
            return JsonResponse({'error': 'Invalid JSON payload'}, status=400)
        with transaction.atomic():
            if 'full_name' in payload:
                stf.user.full_name = payload['full_name'].strip()
            if 'email' in payload:
                stf.user.email = payload['email'].strip()
            if 'password' in payload and payload['password']:
                stf.user.set_password(payload['password'])
            if 'phone' in payload:
                stf.phone = payload['phone'].strip()
            if 'designation' in payload:
                stf.designation = payload['designation'].strip()
            if 'department_id' in payload:
                stf.department = get_object_or_404(Department, id=payload['department_id'])
            if 'is_class_incharge_authorized' in payload:
                stf.is_class_incharge_authorized = bool(payload['is_class_incharge_authorized'])
            stf.user.save()
            stf.save()
        return JsonResponse({
            'message': 'Staff updated',
            'staff': {
                'unique_id': stf.unique_id,
                'full_name': stf.user.get_display_name(),
                'email': stf.user.email,
                'phone': stf.phone,
                'designation': stf.designation,
                'department': stf.department.code,
            },
        })

    uid = stf.unique_id
    stf.user.delete()  # cascades to Staff
    return JsonResponse({'message': f'Staff {uid} deleted'})


@csrf_exempt
@require_http_methods(['GET', 'POST'])
def api_admins(request):
    if request.method == 'POST':
        try:
            payload = json.loads(request.body.decode('utf-8'))
        except Exception:
            return JsonResponse({'error': 'Invalid JSON payload'}, status=400)

        email = (payload.get('email') or '').strip()
        full_name = (payload.get('full_name') or '').strip()
        password = payload.get('password') or ''
        if not email or not full_name or not password:
            return JsonResponse({'error': 'email, full_name, and password are required'}, status=400)
        if User.objects.filter(email__iexact=email).exists() or User.objects.filter(username__iexact=email).exists():
            return JsonResponse({'error': f'Admin with email {email} already exists'}, status=409)

        with transaction.atomic():
            admin_user = User.objects.create_user(
                username=email,
                email=email,
                full_name=full_name,
                role=User.Role.ADMIN,
                password=password,
                is_staff=True,
                is_superuser=True,
            )
            CollegeAdmin.objects.create(
                user=admin_user,
                email=email,
                full_name=full_name,
                designation=(payload.get('designation') or 'College Administrator').strip(),
            )
        return JsonResponse({
            'message': 'Admin created',
            'admin': {
                'id': admin_user.id,
                'full_name': admin_user.get_display_name(),
                'email': admin_user.email,
                'role': admin_user.role,
            },
        }, status=201)

    admins = User.objects.filter(role=User.Role.ADMIN).order_by('id')
    data = [
        {
            'id': a.id,
            'username': a.username,
            'full_name': a.get_display_name(),
            'email': a.email,
            'is_active': a.is_active,
        }
        for a in admins
    ]
    return JsonResponse({'count': len(data), 'admins': data})


@csrf_exempt
@require_http_methods(['GET', 'PUT', 'DELETE'])
def api_admin_detail(request, admin_id):
    admin_user = get_object_or_404(User, id=admin_id, role=User.Role.ADMIN)
    if request.method == 'GET':
        return JsonResponse({
            'id': admin_user.id,
            'username': admin_user.username,
            'full_name': admin_user.get_display_name(),
            'email': admin_user.email,
            'is_active': admin_user.is_active,
        })

    if request.method == 'PUT':
        try:
            payload = json.loads(request.body.decode('utf-8'))
        except Exception:
            return JsonResponse({'error': 'Invalid JSON payload'}, status=400)
        if 'full_name' in payload:
            admin_user.full_name = payload['full_name'].strip()
        if 'email' in payload:
            new_email = payload['email'].strip()
            admin_user.email = new_email
            admin_user.username = new_email
        if 'password' in payload and payload['password']:
            admin_user.set_password(payload['password'])
        if 'is_active' in payload:
            admin_user.is_active = bool(payload['is_active'])
        admin_user.save()
        adm_profile, _ = CollegeAdmin.objects.get_or_create(
            user=admin_user,
            defaults={'email': admin_user.email, 'full_name': admin_user.get_display_name()},
        )
        adm_profile.email = admin_user.email
        adm_profile.full_name = admin_user.get_display_name()
        if 'designation' in payload:
            adm_profile.designation = payload['designation'].strip()
        adm_profile.save()
        return JsonResponse({
            'message': 'Admin updated',
            'admin': {
                'id': admin_user.id,
                'full_name': admin_user.get_display_name(),
                'email': admin_user.email,
                'is_active': admin_user.is_active,
            },
        })

    email = admin_user.email
    admin_user.delete()
    return JsonResponse({'message': f'Admin {email} deleted'})


@csrf_exempt
@require_http_methods(['GET', 'POST'])
def api_students(request):
    if request.method == 'POST':
        try:
            payload = json.loads(request.body.decode('utf-8'))
        except Exception:
            return JsonResponse({'error': 'Invalid JSON payload'}, status=400)

        reg_no = (payload.get('register_number') or '').strip()
        full_name = (payload.get('full_name') or '').strip()
        dob_str = payload.get('dob')
        class_id = payload.get('class_id')
        email = (payload.get('email') or '').strip()
        roll_no = (payload.get('roll_number') or reg_no).strip()
        phone = (payload.get('phone') or '').strip()

        if not reg_no or not full_name or not dob_str or not class_id:
            return JsonResponse({'error': 'register_number, full_name, dob, and class_id are required'}, status=400)
        try:
            dob_val = date.fromisoformat(dob_str)
        except ValueError:
            return JsonResponse({'error': 'Invalid dob format (expected YYYY-MM-DD)'}, status=400)
        if Student.objects.filter(register_number__iexact=reg_no).exists() or User.objects.filter(username__iexact=reg_no).exists():
            return JsonResponse({'error': f'Student {reg_no} already exists'}, status=409)

        cls = get_object_or_404(ClassSection, id=class_id)
        with transaction.atomic():
            user = User.objects.create_user(
                username=reg_no,
                email=email,
                full_name=full_name,
                role=User.Role.STUDENT,
                password=dob_val.strftime('%Y-%m-%d'),
            )
            st = Student.objects.create(
                user=user,
                register_number=reg_no,
                roll_number=roll_no,
                dob=dob_val,
                class_section=cls,
                phone=phone,
                email=email,
            )
            try:
                with connection.cursor() as cur:
                    cur.execute(
                        'INSERT INTO students (register_number, full_name, date_of_birth, department_id, class_id, email) '
                        'VALUES (%s, %s, %s, %s, %s, %s)',
                        [reg_no, full_name, dob_val, cls.department_id, cls.id, email],
                    )
            except Exception:
                pass
        return JsonResponse({
            'message': 'Student created',
            'student': {
                'id': st.id,
                'register_number': st.register_number,
                'full_name': st.user.get_display_name(),
                'email': st.email,
                'dob': st.dob.isoformat(),
                'class': st.class_section.display_name,
            },
        }, status=201)

    qs = Student.objects.select_related('user', 'class_section__department')
    class_id = request.GET.get('class_id')
    reg_no = request.GET.get('register_number')
    if class_id:
        qs = qs.filter(class_section_id=class_id)
    if reg_no:
        qs = qs.filter(register_number__iexact=reg_no)
    data = [
        {
            'id': st.id,
            'register_number': st.register_number,
            'roll_number': st.roll_number,
            'full_name': st.user.get_display_name(),
            'email': st.email,
            'dob': st.dob.isoformat(),
            'class': st.class_section.display_name,
            'department': st.class_section.department.code,
        }
        for st in qs[:250]
    ]
    return JsonResponse({'count': len(data), 'students': data})


@csrf_exempt
@require_http_methods(['GET', 'PUT', 'DELETE'])
def api_student_detail(request, register_number):
    st = get_object_or_404(
        Student.objects.select_related('user', 'class_section__department'),
        register_number__iexact=register_number,
    )
    if request.method == 'GET':
        return JsonResponse({
            'id': st.id,
            'register_number': st.register_number,
            'roll_number': st.roll_number,
            'full_name': st.user.get_display_name(),
            'email': st.email,
            'phone': st.phone,
            'dob': st.dob.isoformat(),
            'class_id': st.class_section_id,
            'class': st.class_section.display_name,
        })

    if request.method == 'PUT':
        try:
            payload = json.loads(request.body.decode('utf-8'))
        except Exception:
            return JsonResponse({'error': 'Invalid JSON payload'}, status=400)
        with transaction.atomic():
            if 'full_name' in payload:
                st.user.full_name = payload['full_name'].strip()
            if 'email' in payload:
                st.email = payload['email'].strip()
                st.user.email = st.email
            if 'phone' in payload:
                st.phone = payload['phone'].strip()
            if 'roll_number' in payload:
                st.roll_number = payload['roll_number'].strip()
            if 'dob' in payload:
                try:
                    st.dob = date.fromisoformat(payload['dob'])
                    st.user.set_password(st.dob.strftime('%Y-%m-%d'))
                except ValueError:
                    return JsonResponse({'error': 'Invalid dob format (YYYY-MM-DD)'}, status=400)
            if 'class_id' in payload:
                st.class_section = get_object_or_404(ClassSection, id=payload['class_id'])
            st.user.save()
            st.save()
            try:
                with connection.cursor() as cur:
                    cur.execute(
                        'UPDATE students SET full_name=%s, date_of_birth=%s, email=%s WHERE register_number=%s',
                        [st.user.full_name, st.dob, st.email, st.register_number],
                    )
            except Exception:
                pass
        return JsonResponse({
            'message': 'Student updated',
            'student': {
                'register_number': st.register_number,
                'full_name': st.user.get_display_name(),
                'email': st.email,
                'phone': st.phone,
                'class': st.class_section.display_name,
            },
        })

    # DELETE
    reg = st.register_number
    st.user.delete()  # cascades to Student
    try:
        with connection.cursor() as cur:
            cur.execute('DELETE FROM students WHERE register_number=%s', [reg])
    except Exception:
        pass
    return JsonResponse({'message': f'Student {reg} deleted'})


@require_GET
def api_student_overview(request, register_number):
    student = get_object_or_404(
        Student.objects.select_related('user', 'class_section__department'),
        register_number__iexact=register_number,
    )
    ov = get_student_overview(student)
    subjects_data = [
        {
            'subject_code': s['subject'].code,
            'subject_name': s['subject'].name,
            'total_classes': s['total_classes'],
            'present_days': s['present_days'],
            'absent_days': s['absent_days'],
            'attendance_percentage': s['attendance_percentage'],
            'attendance_marks': s['attendance_marks'],
            'assessment_marks': s['assessment_marks'],
            'total_marks': s['total_marks'],
            'max_marks': s['max_marks'],
        }
        for s in ov['subject_stats']
    ]
    return JsonResponse({
        'student': {
            'register_number': student.register_number,
            'full_name': student.user.get_display_name(),
            'class': student.class_section.display_name,
        },
        'total_working_days': ov['total_working_days'],
        'total_present_days': ov['total_present_days'],
        'total_absent_days': ov['total_absent_days'],
        'overall_percentage': ov['overall_percentage'],
        'monthly_stats': ov['month_rows'],
        'subject_wise_internal_marks': subjects_data,
    })


@require_GET
def api_attendance_list(request):
    qs = Attendance.objects.select_related('student__user', 'subject', 'class_section')
    if request.GET.get('class_id'):
        qs = qs.filter(class_section_id=request.GET['class_id'])
    if request.GET.get('subject_id'):
        qs = qs.filter(subject_id=request.GET['subject_id'])
    if request.GET.get('date'):
        qs = qs.filter(date=request.GET['date'])
    data = [
        {
            'id': a.id,
            'date': a.date.isoformat(),
            'register_number': a.student.register_number,
            'student_name': a.student.user.get_display_name(),
            'subject_code': a.subject.code,
            'class': a.class_section.display_name,
            'status': a.status,
        }
        for a in qs[:200]
    ]
    return JsonResponse({'count': len(data), 'attendance': data})


@csrf_exempt
@require_POST
def api_mark_attendance(request):
    """
    POST JSON body:
    {
      "class_id": 1,
      "subject_id": 1,
      "date": "2026-12-12",
      "staff_unique_id": "STF001",
      "records": [
        {"register_number": "2023CSE001", "status": "PRESENT"}
      ]
    }
    """
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except Exception:
        return JsonResponse({'error': 'Invalid JSON payload'}, status=400)

    cls = get_object_or_404(ClassSection, id=payload.get('class_id'))
    subj = get_object_or_404(Subject, id=payload.get('subject_id'))
    att_date_str = payload.get('date') or date.today().isoformat()
    try:
        att_date = date.fromisoformat(att_date_str)
    except ValueError:
        return JsonResponse({'error': 'Invalid date format (expected YYYY-MM-DD)'}, status=400)

    staff = None
    if payload.get('staff_unique_id'):
        staff = Staff.objects.filter(unique_id__iexact=payload['staff_unique_id']).first()

    records = payload.get('records', [])
    if not records:
        return JsonResponse({'error': 'records list is required'}, status=400)

    created = 0
    try:
        with transaction.atomic():
            for rec in records:
                stu = get_object_or_404(Student, register_number__iexact=rec.get('register_number', ''))
                status_val = rec.get('status', 'PRESENT').upper()
                if status_val not in (Attendance.Status.PRESENT, Attendance.Status.ABSENT):
                    return JsonResponse({'error': f'Invalid status {status_val}'}, status=400)
                Attendance.objects.create(
                    student=stu,
                    subject=subj,
                    class_section=cls,
                    date=att_date,
                    status=status_val,
                    marked_by=staff,
                )
                created += 1
    except IntegrityError:
        return JsonResponse(
            {'error': 'Duplicate attendance entry prevented for the same student, subject, and date.'},
            status=409,
        )

    return JsonResponse({'message': f'Recorded {created} attendance entries.', 'date': att_date.isoformat()}, status=201)


@csrf_exempt
@require_http_methods(['GET', 'PUT', 'DELETE'])
def api_attendance_detail(request, att_id):
    att = get_object_or_404(Attendance.objects.select_related('student__user', 'subject', 'class_section'), id=att_id)
    if request.method == 'GET':
        return JsonResponse({
            'id': att.id,
            'date': att.date.isoformat(),
            'register_number': att.student.register_number,
            'student_name': att.student.user.get_display_name(),
            'subject_code': att.subject.code,
            'status': att.status,
        })
    if request.method == 'PUT':
        try:
            payload = json.loads(request.body.decode('utf-8'))
        except Exception:
            return JsonResponse({'error': 'Invalid JSON payload'}, status=400)
        new_status = (payload.get('status') or '').upper()
        if new_status not in (Attendance.Status.PRESENT, Attendance.Status.ABSENT):
            return JsonResponse({'error': 'status must be PRESENT or ABSENT'}, status=400)
        att.status = new_status
        att.save(update_fields=['status'])
        return JsonResponse({'message': 'Attendance updated', 'id': att.id, 'status': att.status})

    att.delete()
    return JsonResponse({'message': f'Attendance {att_id} deleted'})


@require_GET
def api_internal_marks(request):
    qs = InternalMark.objects.select_related('student__user', 'subject')
    if request.GET.get('register_number'):
        qs = qs.filter(student__register_number__iexact=request.GET['register_number'])
    if request.GET.get('subject_id'):
        qs = qs.filter(subject_id=request.GET['subject_id'])
    data = [
        {
            'register_number': m.student.register_number,
            'student_name': m.student.user.get_display_name(),
            'subject_code': m.subject.code,
            'subject_name': m.subject.name,
            'attendance_percentage': float(m.attendance_percentage),
            'attendance_marks': float(m.attendance_marks),
            'assessment_marks': float(m.assessment_marks),
            'total_marks': float(m.total_marks),
            'max_marks': m.subject.max_internal_marks,
        }
        for m in qs[:200]
    ]
    return JsonResponse({'count': len(data), 'internal_marks': data})


@csrf_exempt
@require_http_methods(['GET', 'POST'])
def api_mark_rules(request):
    if request.method == 'POST':
        try:
            payload = json.loads(request.body.decode('utf-8'))
        except Exception:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        name = (payload.get('name') or '').strip()
        if not name:
            return JsonResponse({'error': 'name is required'}, status=400)
        r = InternalMarkRule.objects.create(
            name=name,
            min_percentage=Decimal(str(payload.get('min_percentage', 0))),
            max_percentage=Decimal(str(payload.get('max_percentage', 100))),
            marks_awarded=Decimal(str(payload.get('marks_awarded', 0))),
            is_active=True,
        )
        return JsonResponse({'message': 'Rule created', 'id': r.id}, status=201)

    rules = InternalMarkRule.objects.filter(is_active=True)
    data = [
        {
            'id': r.id,
            'name': r.name,
            'min_percentage': float(r.min_percentage),
            'max_percentage': float(r.max_percentage),
            'marks_awarded': float(r.marks_awarded),
        }
        for r in rules
    ]
    return JsonResponse({'rules': data})


@csrf_exempt
@require_http_methods(['DELETE'])
def api_mark_rule_delete(request, rule_id):
    rule = get_object_or_404(InternalMarkRule, id=rule_id)
    rule.delete()
    return JsonResponse({'message': 'Rule deleted'})


# ---------------------------------------------------------------------------
# React SPA Auth & Workspace APIs
# ---------------------------------------------------------------------------

@csrf_exempt
@require_POST
def api_auth_login(request):
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except Exception:
        return JsonResponse({'error': 'Invalid JSON payload'}, status=400)

    role = (payload.get('role') or '').upper()
    identifier = (payload.get('identifier') or '').strip()
    secret = payload.get('secret') or ''

    if role == 'STUDENT':
        try:
            dob_val = date.fromisoformat(secret)
        except ValueError:
            return JsonResponse({'error': 'Invalid Date of Birth format (YYYY-MM-DD)'}, status=400)
        stu = Student.objects.select_related('user', 'class_section__department').filter(
            register_number__iexact=identifier,
            dob=dob_val,
            user__is_active=True,
        ).first()
        if not stu:
            return JsonResponse({'error': 'Invalid Register Number or Date of Birth.'}, status=401)
        return JsonResponse({
            'role': 'STUDENT',
            'user': {
                'full_name': stu.user.get_display_name(),
                'register_number': stu.register_number,
                'class_name': stu.class_section.display_name,
                'department': stu.class_section.department.code,
            },
        })

    if role == 'STAFF':
        stf = Staff.objects.select_related('user', 'department').filter(
            unique_id__iexact=identifier,
            user__role=User.Role.STAFF,
            user__is_active=True,
        ).first()
        if not stf or not stf.user.check_password(secret):
            return JsonResponse({'error': 'Invalid Staff Unique ID or Password.'}, status=401)
        incharge_cls = getattr(stf, 'incharge_class', None)
        return JsonResponse({
            'role': 'STAFF',
            'user': {
                'unique_id': stf.unique_id,
                'full_name': stf.user.get_display_name(),
                'department': stf.department.code,
                'department_id': stf.department_id,
                'designation': stf.designation,
                'is_class_incharge_authorized': stf.is_class_incharge_authorized,
                'incharge_class_id': incharge_cls.id if incharge_cls else None,
                'incharge_class_name': incharge_cls.display_name if incharge_cls else None,
            },
        })

    if role == 'ADMIN':
        admin_u = User.objects.filter(
            email__iexact=identifier,
            role=User.Role.ADMIN,
            is_active=True,
        ).first()
        if not admin_u or not admin_u.check_password(secret):
            return JsonResponse({'error': 'Invalid Gmail ID or Password for College Admin.'}, status=401)
        return JsonResponse({
            'role': 'ADMIN',
            'user': {
                'id': admin_u.id,
                'full_name': admin_u.get_display_name(),
                'email': admin_u.email,
            },
        })

    return JsonResponse({'error': 'Unsupported role'}, status=400)


@csrf_exempt
@require_POST
def api_auth_register(request):
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except Exception:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)

    role = (payload.get('role') or 'STUDENT').upper()
    full_name = (payload.get('full_name') or '').strip()
    email = (payload.get('email') or '').strip()
    password = payload.get('password') or ''

    if role == 'STUDENT':
        reg_no = (payload.get('register_number') or '').strip()
        dob_str = payload.get('dob') or ''
        class_id = payload.get('class_id')
        if not full_name or not reg_no or not dob_str or not class_id:
            return JsonResponse({'error': 'Full name, register number, DOB, and class are required.'}, status=400)
        try:
            dob_val = date.fromisoformat(dob_str)
        except ValueError:
            return JsonResponse({'error': 'Invalid DOB format (YYYY-MM-DD).'}, status=400)
        if Student.objects.filter(register_number__iexact=reg_no).exists() or User.objects.filter(username__iexact=reg_no).exists():
            return JsonResponse({'error': f'Student {reg_no} already exists.'}, status=409)
        cls = get_object_or_404(ClassSection, id=class_id)
        with transaction.atomic():
            u = User.objects.create_user(
                username=reg_no, email=email, full_name=full_name,
                role=User.Role.STUDENT, password=dob_val.strftime('%Y-%m-%d'),
            )
            Student.objects.create(
                user=u, register_number=reg_no, roll_number=reg_no,
                dob=dob_val, class_section=cls, email=email,
            )
        return JsonResponse({'message': f'Student account created! Sign in with {reg_no}.'}, status=201)

    if role == 'STAFF':
        uid = (payload.get('unique_id') or '').strip()
        dept_id = payload.get('department_id')
        if not full_name or not uid or not dept_id or not password:
            return JsonResponse({'error': 'Full name, Unique ID, Department, and Password are required.'}, status=400)
        if Staff.objects.filter(unique_id__iexact=uid).exists() or User.objects.filter(username__iexact=uid).exists():
            return JsonResponse({'error': f'Staff {uid} already exists.'}, status=409)
        dept = get_object_or_404(Department, id=dept_id)
        with transaction.atomic():
            u = User.objects.create_user(
                username=uid, email=email, full_name=full_name,
                role=User.Role.STAFF, password=password,
            )
            Staff.objects.create(user=u, unique_id=uid, department=dept, designation='Assistant Professor')
        return JsonResponse({'message': f'Staff account created! Sign in with {uid}.'}, status=201)

    return JsonResponse({'error': 'Invalid role'}, status=400)


@csrf_exempt
@require_POST
def api_auth_forgot_password(request):
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except Exception:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)

    role = (payload.get('role') or 'STAFF').upper()
    identifier = (payload.get('identifier') or '').strip()
    email = (payload.get('email') or '').strip()

    target_user = None
    if role == 'STAFF':
        stf = Staff.objects.select_related('user').filter(unique_id__iexact=identifier).first()
        target_user = stf.user if stf else None
    elif role == 'ADMIN':
        target_user = User.objects.filter(email__iexact=identifier, role=User.Role.ADMIN).first()
    elif role == 'STUDENT':
        stu = Student.objects.select_related('user').filter(register_number__iexact=identifier).first()
        target_user = stu.user if stu else None

    if target_user and email and target_user.email and target_user.email.lower() != email.lower():
        target_user = None
    if not target_user:
        return JsonResponse({'error': 'No matching account found.'}, status=404)

    token_str = uuid.uuid4().hex[:16]
    PasswordResetToken.objects.create(
        user=target_user,
        token=token_str,
        expires_at=timezone.now() + timedelta(minutes=30),
    )
    return JsonResponse({'token': token_str, 'role': target_user.role, 'full_name': target_user.get_display_name()})


@csrf_exempt
@require_POST
def api_auth_reset_password(request, token):
    reset_obj = get_object_or_404(PasswordResetToken.objects.select_related('user'), token=token)
    if reset_obj.is_used or reset_obj.expires_at < timezone.now():
        return JsonResponse({'error': 'Reset token expired or already used.'}, status=400)

    try:
        payload = json.loads(request.body.decode('utf-8'))
    except Exception:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)

    user = reset_obj.user
    if user.role == User.Role.STUDENT:
        dob_str = payload.get('new_dob') or ''
        try:
            new_dob = date.fromisoformat(dob_str)
        except ValueError:
            return JsonResponse({'error': 'Valid Date of Birth (YYYY-MM-DD) is required.'}, status=400)
        with transaction.atomic():
            stu = user.student_profile
            stu.dob = new_dob
            stu.save(update_fields=['dob'])
            user.set_password(new_dob.strftime('%Y-%m-%d'))
            user.save(update_fields=['password'])
            reset_obj.is_used = True
            reset_obj.save(update_fields=['is_used'])
        return JsonResponse({'message': 'Student DOB updated! You can now sign in.'})

    pw = payload.get('new_password') or ''
    if not pw:
        return JsonResponse({'error': 'New password is required.'}, status=400)
    with transaction.atomic():
        user.set_password(pw)
        user.save(update_fields=['password'])
        reset_obj.is_used = True
        reset_obj.save(update_fields=['is_used'])
    return JsonResponse({'message': 'Password updated in database! Please sign in.'})


@require_GET
def api_admin_overview(request):
    departments = Department.objects.annotate(
        class_count=Count('classes', distinct=True),
        staff_count=Count('staff_members', distinct=True),
        student_count=Count('classes__students', distinct=True),
    )
    att_agg = Attendance.objects.aggregate(
        present=Count('id', filter=Q(status=Attendance.Status.PRESENT)),
        absent=Count('id', filter=Q(status=Attendance.Status.ABSENT)),
    )
    classes = ClassSection.objects.select_related('department').all()
    return JsonResponse({
        'kpis': {
            'total_departments': departments.count(),
            'total_staff': Staff.objects.count(),
            'total_students': Student.objects.count(),
            'total_classes': classes.count(),
            'total_incharges': ClassSection.objects.filter(class_incharge__isnull=False).count(),
            'present_total': att_agg['present'] or 0,
            'absent_total': att_agg['absent'] or 0,
        },
        'departments': [
            {
                'id': d.id, 'code': d.code, 'name': d.name,
                'class_count': d.class_count, 'staff_count': d.staff_count, 'student_count': d.student_count,
            }
            for d in departments
        ],
        'classes': [
            {'id': c.id, 'display_name': c.display_name, 'department_id': c.department_id}
            for c in classes
        ],
    })


@csrf_exempt
@require_POST
def api_department_classes(request, dept_id):
    dept = get_object_or_404(Department, id=dept_id)
    payload = json.loads(request.body.decode('utf-8'))
    incharge = Staff.objects.filter(id=payload.get('class_incharge_id')).first() if payload.get('class_incharge_id') else None
    cls = ClassSection.objects.create(
        department=dept,
        year=int(payload.get('year', 1)),
        section=(payload.get('section') or 'A').strip().upper(),
        academic_year=payload.get('academic_year') or '2025-2026',
        class_incharge=incharge,
    )
    return JsonResponse({'message': f'Class {cls.display_name} added', 'id': cls.id}, status=201)


@csrf_exempt
@require_POST
def api_department_subjects(request, dept_id):
    dept = get_object_or_404(Department, id=dept_id)
    payload = json.loads(request.body.decode('utf-8'))
    subj = Subject.objects.create(
        department=dept,
        code=(payload.get('code') or '').strip().upper(),
        name=(payload.get('name') or '').strip(),
        year=int(payload.get('year', 1)),
        max_internal_marks=int(payload.get('max_internal_marks', 25)),
    )
    return JsonResponse({'message': f'Subject {subj.code} added', 'id': subj.id}, status=201)


@csrf_exempt
@require_POST
def api_department_allocations(request, dept_id):
    payload = json.loads(request.body.decode('utf-8'))
    staff = get_object_or_404(Staff, id=payload.get('staff_id'))
    subject = get_object_or_404(Subject, id=payload.get('subject_id'), department_id=dept_id)
    cls = get_object_or_404(ClassSection, id=payload.get('class_section_id'), department_id=dept_id)
    alloc, _ = SubjectAllocation.objects.update_or_create(
        subject=subject, class_section=cls, defaults={'staff': staff}
    )
    return JsonResponse({'message': 'Subject allocation saved', 'id': alloc.id}, status=201)


@require_GET
def api_staff_workspace(request, unique_id):
    staff = get_object_or_404(Staff.objects.select_related('user', 'department'), unique_id__iexact=unique_id)
    incharge_class = getattr(staff, 'incharge_class', None)
    available_classes = ClassSection.objects.filter(
        Q(class_incharge__isnull=True) | Q(class_incharge=staff)
    ).select_related('department')
    allocations = staff.subject_allocations.select_related('subject', 'class_section__department').annotate(
        student_count=Count('class_section__students')
    )

    students_data = []
    class_stats = {'total_students': 0, 'avg_attendance': 0.0, 'present': 0, 'absent': 0, 'subjects': []}
    if incharge_class:
        students_data = [
            {
                'id': st.id, 'register_number': st.register_number, 'roll_number': st.roll_number,
                'full_name': st.user.get_display_name(), 'dob': st.dob.isoformat(),
                'phone': st.phone, 'email': st.email,
            }
            for st in incharge_class.students.select_related('user').order_by('register_number')
        ]
        att_agg = Attendance.objects.filter(class_section=incharge_class).aggregate(
            total=Count('id'),
            present=Count('id', filter=Q(status=Attendance.Status.PRESENT)),
            absent=Count('id', filter=Q(status=Attendance.Status.ABSENT)),
        )
        tot = att_agg['total'] or 0
        pres = att_agg['present'] or 0
        abs_cnt = att_agg['absent'] or 0
        class_stats = {
            'total_students': len(students_data),
            'avg_attendance': round(pres * 100.0 / tot, 1) if tot else 0.0,
            'present': pres,
            'absent': abs_cnt,
            'subjects': [
                {'id': a.subject.id, 'code': a.subject.code, 'name': a.subject.name, 'max_marks': a.subject.max_internal_marks}
                for a in SubjectAllocation.objects.filter(class_section=incharge_class).select_related('subject')
            ],
        }
        if not class_stats['subjects']:
            class_stats['subjects'] = [
                {'id': s.id, 'code': s.code, 'name': s.name, 'max_marks': s.max_internal_marks}
                for s in incharge_class.department.subjects.filter(year=incharge_class.year)
            ]

    return JsonResponse({
        'staff': {
            'unique_id': staff.unique_id,
            'full_name': staff.user.get_display_name(),
            'department': staff.department.code,
            'is_class_incharge_authorized': staff.is_class_incharge_authorized,
        },
        'incharge_class': {
            'id': incharge_class.id, 'display_name': incharge_class.display_name
        } if incharge_class else None,
        'available_classes': [{'id': c.id, 'display_name': c.display_name} for c in available_classes],
        'students': students_data,
        'class_stats': class_stats,
        'allocations': [
            {
                'id': a.id, 'subject_id': a.subject.id, 'subject_code': a.subject.code,
                'subject_name': a.subject.name, 'class_id': a.class_section.id,
                'class_name': a.class_section.display_name, 'student_count': a.student_count,
            }
            for a in allocations
        ],
    })


@csrf_exempt
@require_POST
def api_staff_incharge_class(request, unique_id):
    staff = get_object_or_404(Staff, unique_id__iexact=unique_id)
    if not staff.is_class_incharge_authorized:
        return JsonResponse({'error': 'Not authorized as Class Incharge'}, status=403)
    payload = json.loads(request.body.decode('utf-8'))
    target = get_object_or_404(ClassSection, id=payload.get('class_section_id'))
    if target.class_incharge and target.class_incharge != staff:
        return JsonResponse({'error': 'Class already assigned to another Class Incharge'}, status=409)
    with transaction.atomic():
        old = getattr(staff, 'incharge_class', None)
        if old and old != target:
            old.class_incharge = None
            old.save()
        target.class_incharge = staff
        target.save()
    return JsonResponse({'message': f'Assigned to {target.display_name}', 'class_name': target.display_name})


@csrf_exempt
@require_http_methods(['GET', 'POST'])
def api_staff_internal_marks(request, unique_id):
    staff = get_object_or_404(Staff, unique_id__iexact=unique_id)
    incharge_class = getattr(staff, 'incharge_class', None)
    if not staff.is_class_incharge_authorized or not incharge_class:
        return JsonResponse({'error': 'Class Incharge assignment required'}, status=403)

    if request.method == 'POST':
        payload = json.loads(request.body.decode('utf-8'))
        action = payload.get('action')
        if action == 'recalculate_all':
            cnt = recalculate_class_internal_marks(incharge_class, updated_by=staff)
            return JsonResponse({'message': f'Recalculated {cnt} internal mark records.'})
        if action == 'save_subject':
            subj = get_object_or_404(Subject, id=payload.get('subject_id'))
            for item in payload.get('marks', []):
                stu = get_object_or_404(Student, id=item.get('student_id'), class_section=incharge_class)
                stats = get_student_subject_stats(stu, subj)
                assess = Decimal(str(item.get('assessment_marks', 0) or 0))
                att_m = Decimal(str(stats['attendance_marks']))
                pct = Decimal(str(stats['attendance_percentage']))
                obj, _ = InternalMark.objects.get_or_create(student=stu, subject=subj)
                obj.attendance_percentage = pct
                obj.attendance_marks = att_m
                obj.assessment_marks = assess
                obj.total_marks = min(att_m + assess, Decimal(subj.max_internal_marks))
                obj.updated_by = staff
                obj.save()
            return JsonResponse({'message': f'Saved marks for {subj.name}.'})
        return JsonResponse({'error': 'Unknown action'}, status=400)

    subj_id = request.GET.get('subject_id')
    if not subj_id:
        return JsonResponse({'rows': []})
    subj = get_object_or_404(Subject, id=subj_id)
    rows = []
    for stu in incharge_class.students.select_related('user').order_by('register_number'):
        st = get_student_subject_stats(stu, subj)
        rows.append({
            'student_id': stu.id,
            'register_number': stu.register_number,
            'full_name': stu.user.get_display_name(),
            'present_days': st['present_days'],
            'total_classes': st['total_classes'],
            'attendance_percentage': st['attendance_percentage'],
            'attendance_marks': st['attendance_marks'],
            'assessment_marks': st['assessment_marks'],
            'total_marks': st['total_marks'],
            'max_marks': st['max_marks'],
        })
    return JsonResponse({'rows': rows})


@require_GET
def api_staff_reports(request, unique_id):
    staff = get_object_or_404(Staff, unique_id__iexact=unique_id)
    incharge_class = getattr(staff, 'incharge_class', None)
    if not staff.is_class_incharge_authorized or not incharge_class:
        return JsonResponse({'error': 'Class Incharge assignment required'}, status=403)
    report_rows = []
    for stu in incharge_class.students.select_related('user').order_by('register_number'):
        ov = get_student_overview(stu)
        avg_m = round(sum(s['total_marks'] for s in ov['subject_stats']) / len(ov['subject_stats']), 1) if ov['subject_stats'] else 0.0
        report_rows.append({
            'register_number': stu.register_number,
            'roll_number': stu.roll_number,
            'full_name': stu.user.get_display_name(),
            'total_days': ov['total_working_days'],
            'present_days': ov['total_present_days'],
            'absent_days': ov['total_absent_days'],
            'percentage': ov['overall_percentage'],
            'avg_internal': avg_m,
        })
    return JsonResponse({'class_name': incharge_class.display_name, 'reports': report_rows})


@require_GET
def api_allocation_attendance(request, alloc_id):
    alloc = get_object_or_404(SubjectAllocation.objects.select_related('subject', 'class_section', 'staff'), id=alloc_id)
    sel_date_str = request.GET.get('date') or date.today().isoformat()
    try:
        sel_date = date.fromisoformat(sel_date_str)
    except ValueError:
        sel_date = date.today()
    existing = Attendance.objects.filter(
        class_section=alloc.class_section, subject=alloc.subject, date=sel_date
    ).select_related('student__user')
    students = alloc.class_section.students.select_related('user').order_by('register_number')
    return JsonResponse({
        'allocation': {
            'id': alloc.id,
            'subject_id': alloc.subject.id,
            'subject_code': alloc.subject.code,
            'subject_name': alloc.subject.name,
            'class_id': alloc.class_section.id,
            'class_name': alloc.class_section.display_name,
            'staff_unique_id': alloc.staff.unique_id,
        },
        'date': sel_date.isoformat(),
        'already_marked': existing.exists(),
        'existing_records': [
            {'id': r.id, 'register_number': r.student.register_number, 'full_name': r.student.user.get_display_name(), 'status': r.status}
            for r in existing
        ],
        'students': [
            {'id': s.id, 'register_number': s.register_number, 'roll_number': s.roll_number, 'full_name': s.user.get_display_name()}
            for s in students
        ],
    })
