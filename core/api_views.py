import json
from datetime import date

from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .models import (
    Attendance,
    ClassSection,
    Department,
    InternalMark,
    InternalMarkRule,
    Staff,
    Student,
    Subject,
)
from .services import get_student_overview


@require_GET
def api_health(request):
    return JsonResponse({
        'status': 'ok',
        'database': 'college_attendance_demo',
        'counts': {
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


@require_GET
def api_staff_list(request):
    staff_qs = Staff.objects.select_related('user', 'department', 'incharge_class')
    data = [
        {
            'id': s.id,
            'unique_id': s.unique_id,
            'full_name': s.user.get_display_name(),
            'email': s.user.email,
            'department': s.department.code,
            'designation': s.designation,
            'incharge_class': s.incharge_class.display_name if getattr(s, 'incharge_class', None) else None,
        }
        for s in staff_qs
    ]
    return JsonResponse({'staff': data})


@require_GET
def api_students(request):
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
