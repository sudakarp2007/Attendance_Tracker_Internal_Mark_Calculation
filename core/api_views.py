import json
from datetime import date

from django.db import IntegrityError, connection, transaction
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .models import (
    Attendance,
    ClassSection,
    CollegeAdmin,
    Department,
    InternalMark,
    InternalMarkRule,
    Staff,
    Student,
    Subject,
    User,
)
from .services import get_student_overview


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


@require_GET
def api_departments(request):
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


@require_GET
def api_mark_rules(request):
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
