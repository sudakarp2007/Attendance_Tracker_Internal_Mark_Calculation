import csv
import json
import uuid
from datetime import date, timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .decorators import class_incharge_required, role_required
from .forms import (
    AdminCreateUserForm,
    AdminLoginForm,
    ClassSectionForm,
    DepartmentForm,
    ForgotPasswordForm,
    InternalMarkRuleForm,
    PublicRegisterUserForm,
    ResetPasswordForm,
    StaffForm,
    StaffLoginForm,
    StudentForm,
    StudentLoginForm,
    SubjectAllocationForm,
    SubjectForm,
)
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


# ---------------------------------------------------------------------------
# Authentication & Landing
# ---------------------------------------------------------------------------

def landing(request):
    """First page showing ONLY the three login options (redirects if already logged in)."""
    if request.user.is_authenticated:
        return redirect('dashboard_redirect')
    return render(request, 'core/landing.html')


@login_required
def dashboard_redirect(request):
    """Redirect authenticated user to their role-specific dashboard."""
    role = request.user.role
    if role == User.Role.ADMIN:
        return redirect('admin_dashboard')
    if role == User.Role.STAFF:
        return redirect('staff_dashboard')
    if role == User.Role.STUDENT:
        return redirect('student_dashboard')
    return redirect('landing')


def student_login(request):
    if request.user.is_authenticated:
        return redirect('dashboard_redirect')
    form = StudentLoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        reg_no = form.cleaned_data['register_number'].strip()
        dob = form.cleaned_data['dob']
        student = Student.objects.select_related('user').filter(
            register_number__iexact=reg_no,
            dob=dob,
            user__role=User.Role.STUDENT,
            user__is_active=True,
        ).first()
        if student:
            login(request, student.user)
            return redirect('student_dashboard')
        messages.error(request, 'Invalid Register Number or Date of Birth.')
    return render(request, 'core/auth/student_login.html', {'form': form})


def staff_login(request):
    if request.user.is_authenticated:
        return redirect('dashboard_redirect')
    form = StaffLoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        uid = form.cleaned_data['unique_id'].strip()
        password = form.cleaned_data['password']
        staff = Staff.objects.select_related('user').filter(
            unique_id__iexact=uid,
            user__role=User.Role.STAFF,
            user__is_active=True,
        ).first()
        if staff and staff.user.check_password(password):
            login(request, staff.user)
            return redirect('staff_dashboard')
        messages.error(request, 'Invalid Staff Unique ID or Password.')
    return render(request, 'core/auth/staff_login.html', {'form': form})


def admin_login(request):
    if request.user.is_authenticated:
        return redirect('dashboard_redirect')
    form = AdminLoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        email = form.cleaned_data['email'].strip()
        password = form.cleaned_data['password']
        user = User.objects.filter(
            email__iexact=email,
            role=User.Role.ADMIN,
            is_active=True,
        ).first()
        if user and user.check_password(password):
            login(request, user)
            return redirect('admin_dashboard')
        messages.error(request, 'Invalid Gmail ID or Password for College Admin.')
    return render(request, 'core/auth/admin_login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('landing')


def csrf_failure(request, reason=''):
    """Gracefully recover from stale CSRF tokens (e.g. multiple tabs or back button)."""
    messages.warning(request, 'Your session was refreshed. Please try submitting again.')
    return redirect(request.path or 'landing')


def register_user(request):
    if request.user.is_authenticated:
        return redirect('dashboard_redirect')
    initial_role = request.GET.get('role', 'STUDENT').upper()
    if initial_role not in ('STUDENT', 'STAFF'):
        initial_role = 'STUDENT'
    form = PublicRegisterUserForm(request.POST or None, initial={'role': initial_role})
    if request.method == 'POST' and form.is_valid():
        role = form.cleaned_data['role']
        full_name = form.cleaned_data['full_name'].strip()
        email = (form.cleaned_data.get('email') or '').strip()
        password = form.cleaned_data.get('password') or ''

        if role == 'STUDENT':
            reg_no = (form.cleaned_data.get('register_number') or '').strip()
            dob = form.cleaned_data.get('dob')
            cls = form.cleaned_data.get('class_section')
            if not reg_no or not dob or not cls:
                messages.error(request, 'Register Number, Date of Birth, and Class Section are required.')
            elif User.objects.filter(username__iexact=reg_no).exists() or Student.objects.filter(register_number__iexact=reg_no).exists():
                messages.error(request, f'Student with Register Number {reg_no} already exists.')
            else:
                with transaction.atomic():
                    user = User.objects.create_user(
                        username=reg_no,
                        email=email,
                        full_name=full_name,
                        role=User.Role.STUDENT,
                        password=dob.strftime('%Y-%m-%d'),
                    )
                    Student.objects.create(
                        user=user,
                        register_number=reg_no,
                        roll_number=reg_no,
                        dob=dob,
                        class_section=cls,
                        email=email,
                    )
                messages.success(request, f'Student account created! Sign in with Register No {reg_no} and your DOB.')
                return redirect('student_login')

        elif role == 'STAFF':
            uid = (form.cleaned_data.get('unique_id') or '').strip()
            dept = form.cleaned_data.get('department')
            if not uid or not dept or not password:
                messages.error(request, 'Staff Unique ID, Department, and Password are required.')
            elif User.objects.filter(username__iexact=uid).exists() or Staff.objects.filter(unique_id__iexact=uid).exists():
                messages.error(request, f'Staff with Unique ID {uid} already exists.')
            else:
                with transaction.atomic():
                    user = User.objects.create_user(
                        username=uid,
                        email=email,
                        full_name=full_name,
                        role=User.Role.STAFF,
                        password=password,
                    )
                    Staff.objects.create(
                        user=user,
                        unique_id=uid,
                        department=dept,
                        designation='Assistant Professor',
                    )
                messages.success(request, f'Staff account created! Sign in with Unique ID {uid}.')
                return redirect('staff_login')

    return render(request, 'core/auth/register.html', {'form': form})


def forgot_password(request):
    if request.user.is_authenticated:
        return redirect('dashboard_redirect')
    initial_role = request.GET.get('role', 'STAFF').upper()
    if initial_role not in ('STAFF', 'ADMIN', 'STUDENT'):
        initial_role = 'STAFF'
    form = ForgotPasswordForm(request.POST or None, initial={'role': initial_role})
    if request.method == 'POST' and form.is_valid():
        role = form.cleaned_data['role']
        identifier = form.cleaned_data['identifier'].strip()
        email = (form.cleaned_data.get('email') or '').strip()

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
            messages.error(request, 'No matching account found for the provided details.')
        else:
            token_str = uuid.uuid4().hex[:16]
            PasswordResetToken.objects.create(
                user=target_user,
                token=token_str,
                expires_at=timezone.now() + timedelta(minutes=30),
            )
            messages.success(request, 'Reset token generated in database. Set your new credentials below.')
            return redirect('reset_password', token=token_str)

    return render(request, 'core/auth/forgot_password.html', {'form': form})


def reset_password(request, token):
    reset_obj = get_object_or_404(PasswordResetToken.objects.select_related('user'), token=token)
    if reset_obj.is_used or reset_obj.expires_at < timezone.now():
        messages.error(request, 'This password reset token has expired or already been used.')
        return redirect('forgot_password')

    user = reset_obj.user
    form = ResetPasswordForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        if user.role == User.Role.STUDENT:
            new_dob = form.cleaned_data.get('new_dob')
            if not new_dob:
                messages.error(request, 'Please select your new Date of Birth.')
            else:
                with transaction.atomic():
                    stu = user.student_profile
                    stu.dob = new_dob
                    stu.save(update_fields=['dob'])
                    user.set_password(new_dob.strftime('%Y-%m-%d'))
                    user.save(update_fields=['password'])
                    reset_obj.is_used = True
                    reset_obj.save(update_fields=['is_used'])
                messages.success(request, 'Student Date of Birth updated! You can now log in.')
                return redirect('student_login')
        else:
            pw1 = form.cleaned_data.get('new_password') or ''
            pw2 = form.cleaned_data.get('confirm_password') or ''
            if not pw1 or pw1 != pw2:
                messages.error(request, 'Passwords do not match or are empty.')
            else:
                with transaction.atomic():
                    user.set_password(pw1)
                    user.save(update_fields=['password'])
                    reset_obj.is_used = True
                    reset_obj.save(update_fields=['is_used'])
                messages.success(request, 'Password updated in database! Please sign in.')
                return redirect('admin_login' if user.role == User.Role.ADMIN else 'staff_login')

    return render(request, 'core/auth/reset_password.html', {
        'form': form,
        'reset_obj': reset_obj,
        'target_user': user,
    })


# ---------------------------------------------------------------------------
# Student Dashboard (Read-Only)
# ---------------------------------------------------------------------------

@role_required(User.Role.STUDENT)
def student_dashboard(request):
    student = get_object_or_404(
        Student.objects.select_related('user', 'class_section__department'),
        user=request.user,
    )
    overview = get_student_overview(student)
    context = {
        'student': student,
        'overview': overview,
        'month_labels_json': json.dumps(overview['month_labels']),
        'month_present_json': json.dumps(overview['month_present']),
        'month_absent_json': json.dumps(overview['month_absent']),
    }
    return render(request, 'core/student/dashboard.html', context)


# ---------------------------------------------------------------------------
# Staff Dashboard & Workspaces
# ---------------------------------------------------------------------------

@role_required(User.Role.STAFF)
def staff_dashboard(request):
    staff = get_object_or_404(
        Staff.objects.select_related('user', 'department'),
        user=request.user,
    )
    incharge_class = getattr(staff, 'incharge_class', None)
    allocations = staff.subject_allocations.select_related('subject', 'class_section__department')
    return render(request, 'core/staff/dashboard.html', {
        'staff': staff,
        'incharge_class': incharge_class,
        'allocations_count': allocations.count(),
        'allocations': allocations,
    })


# --- A. Class Incharge Views ---

@class_incharge_required
def class_incharge_home(request):
    staff = request.user.staff_profile
    incharge_class = getattr(staff, 'incharge_class', None)

    # Allow Class Incharge to select/update their assigned class
    available_classes = ClassSection.objects.filter(
        Q(class_incharge__isnull=True) | Q(class_incharge=staff)
    ).select_related('department')

    if request.method == 'POST' and 'update_incharge_class' in request.POST:
        selected_id = request.POST.get('class_section_id')
        if selected_id:
            target_class = get_object_or_404(ClassSection, id=selected_id)
            if target_class.class_incharge and target_class.class_incharge != staff:
                messages.error(request, 'This class already has another Class Incharge.')
            else:
                with transaction.atomic():
                    if incharge_class and incharge_class != target_class:
                        incharge_class.class_incharge = None
                        incharge_class.save()
                    target_class.class_incharge = staff
                    target_class.save()
                messages.success(request, f'Class Incharge assignment updated to {target_class.display_name}.')
                return redirect('class_incharge_home')

    students = []
    total_students = 0
    avg_attendance = 0.0
    total_present_records = 0
    total_absent_records = 0
    subject_labels = []
    subject_pcts = []
    search_query = request.GET.get('q', '').strip()

    if incharge_class:
        student_qs = incharge_class.students.select_related('user').order_by('register_number')
        if search_query:
            student_qs = student_qs.filter(
                Q(register_number__icontains=search_query)
                | Q(roll_number__icontains=search_query)
                | Q(user__full_name__icontains=search_query)
            )
        students = list(student_qs)
        total_students = incharge_class.students.count()

        att_agg = Attendance.objects.filter(class_section=incharge_class).aggregate(
            total=Count('id'),
            present=Count('id', filter=Q(status=Attendance.Status.PRESENT)),
            absent=Count('id', filter=Q(status=Attendance.Status.ABSENT)),
        )
        total_records = att_agg['total'] or 0
        total_present_records = att_agg['present'] or 0
        total_absent_records = att_agg['absent'] or 0
        avg_attendance = round(total_present_records * 100.0 / total_records, 1) if total_records else 0.0

        # Subject-wise attendance summary for chart
        allocations = SubjectAllocation.objects.filter(class_section=incharge_class).select_related('subject')
        for alloc in allocations:
            s_agg = Attendance.objects.filter(
                class_section=incharge_class,
                subject=alloc.subject,
            ).aggregate(
                total=Count('id'),
                present=Count('id', filter=Q(status=Attendance.Status.PRESENT)),
            )
            s_tot = s_agg['total'] or 0
            s_pres = s_agg['present'] or 0
            subject_labels.append(alloc.subject.code)
            subject_pcts.append(round(s_pres * 100.0 / s_tot, 1) if s_tot else 0.0)

    return render(request, 'core/staff/class_incharge_home.html', {
        'staff': staff,
        'incharge_class': incharge_class,
        'available_classes': available_classes,
        'students': students,
        'search_query': search_query,
        'total_students': total_students,
        'avg_attendance': avg_attendance,
        'total_present_records': total_present_records,
        'total_absent_records': total_absent_records,
        'subject_labels_json': json.dumps(subject_labels),
        'subject_pcts_json': json.dumps(subject_pcts),
    })


def _require_assigned_incharge_class(request):
    staff = request.user.staff_profile
    incharge_class = getattr(staff, 'incharge_class', None)
    if not incharge_class:
        messages.warning(request, 'Please select your assigned Class Incharge section first.')
        return None
    return incharge_class


@class_incharge_required
def class_incharge_student_add(request):
    incharge_class = _require_assigned_incharge_class(request)
    if not incharge_class:
        return redirect('class_incharge_home')

    form = StudentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        reg_no = form.cleaned_data['register_number'].strip()
        if User.objects.filter(username__iexact=reg_no).exists() or Student.objects.filter(register_number__iexact=reg_no).exists():
            messages.error(request, f'A student with Register Number {reg_no} already exists.')
        else:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=reg_no,
                    email=form.cleaned_data.get('email', ''),
                    full_name=form.cleaned_data['full_name'].strip(),
                    role=User.Role.STUDENT,
                    password=form.cleaned_data['dob'].strftime('%Y-%m-%d'),
                )
                student = form.save(commit=False)
                student.user = user
                student.class_section = incharge_class
                student.save()
            messages.success(request, f'Student {student.user.get_display_name()} added successfully.')
            return redirect('class_incharge_home')

    return render(request, 'core/staff/student_form.html', {
        'form': form,
        'incharge_class': incharge_class,
        'action_title': 'Add New Student',
    })


@class_incharge_required
def class_incharge_student_detail(request, student_id):
    incharge_class = _require_assigned_incharge_class(request)
    if not incharge_class:
        return redirect('class_incharge_home')
    student = get_object_or_404(Student, id=student_id, class_section=incharge_class)
    overview = get_student_overview(student)
    return render(request, 'core/staff/student_detail.html', {
        'student': student,
        'incharge_class': incharge_class,
        'overview': overview,
        'month_labels_json': json.dumps(overview['month_labels']),
        'month_present_json': json.dumps(overview['month_present']),
        'month_absent_json': json.dumps(overview['month_absent']),
    })


@class_incharge_required
def class_incharge_student_edit(request, student_id):
    incharge_class = _require_assigned_incharge_class(request)
    if not incharge_class:
        return redirect('class_incharge_home')
    student = get_object_or_404(Student, id=student_id, class_section=incharge_class)
    form = StudentForm(
        request.POST or None,
        instance=student,
        initial={'full_name': student.user.get_display_name()},
    )
    if request.method == 'POST' and form.is_valid():
        reg_no = form.cleaned_data['register_number'].strip()
        if Student.objects.filter(register_number__iexact=reg_no).exclude(id=student.id).exists():
            messages.error(request, f'Another student already uses Register Number {reg_no}.')
        else:
            with transaction.atomic():
                student = form.save()
                student.user.username = reg_no
                student.user.full_name = form.cleaned_data['full_name'].strip()
                student.user.email = form.cleaned_data.get('email', '')
                student.user.save()
            messages.success(request, 'Student details updated successfully.')
            return redirect('class_incharge_home')

    return render(request, 'core/staff/student_form.html', {
        'form': form,
        'incharge_class': incharge_class,
        'student': student,
        'action_title': 'Edit Student Details',
    })


@class_incharge_required
def class_incharge_student_delete(request, student_id):
    incharge_class = _require_assigned_incharge_class(request)
    if not incharge_class:
        return redirect('class_incharge_home')
    student = get_object_or_404(Student, id=student_id, class_section=incharge_class)
    if request.method == 'POST':
        name = student.user.get_display_name()
        student.user.delete()  # cascades to Student
        messages.success(request, f'Student {name} deleted.')
    return redirect('class_incharge_home')


@class_incharge_required
def class_incharge_marks(request):
    incharge_class = _require_assigned_incharge_class(request)
    if not incharge_class:
        return redirect('class_incharge_home')

    staff = request.user.staff_profile
    allocations = SubjectAllocation.objects.filter(class_section=incharge_class).select_related('subject')
    subjects = [a.subject for a in allocations]
    if not subjects:
        subjects = list(incharge_class.department.subjects.filter(year=incharge_class.year))

    selected_subject = None
    subject_id = request.GET.get('subject') or request.POST.get('subject_id')
    if subject_id:
        selected_subject = get_object_or_404(Subject, id=subject_id)
    elif subjects:
        selected_subject = subjects[0]

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'recalculate_all':
            count = recalculate_class_internal_marks(incharge_class, updated_by=staff)
            messages.success(request, f'Recalculated internal marks for {count} student-subject entries using attendance rules.')
            return redirect(f"{request.path}?subject={selected_subject.id}" if selected_subject else request.path)
        elif action == 'save_subject_marks' and selected_subject:
            students = incharge_class.students.all()
            with transaction.atomic():
                for student in students:
                    stats = get_student_subject_stats(student, selected_subject)
                    raw_assess = request.POST.get(f'assessment_{student.id}', '0') or '0'
                    try:
                        assess = Decimal(raw_assess)
                    except Exception:
                        assess = Decimal('0.00')
                    att_marks = Decimal(str(stats['attendance_marks']))
                    pct = Decimal(str(stats['attendance_percentage']))
                    total = min(att_marks + assess, Decimal(selected_subject.max_internal_marks))
                    mark_obj, _ = InternalMark.objects.get_or_create(student=student, subject=selected_subject)
                    mark_obj.attendance_percentage = pct
                    mark_obj.attendance_marks = att_marks
                    mark_obj.assessment_marks = assess
                    mark_obj.total_marks = total
                    mark_obj.updated_by = staff
                    mark_obj.save()
            messages.success(request, f'Saved internal marks for {selected_subject.name}.')
            return redirect(f"{request.path}?subject={selected_subject.id}")

    rows = []
    if selected_subject:
        for student in incharge_class.students.select_related('user').order_by('register_number'):
            stats = get_student_subject_stats(student, selected_subject)
            rows.append({'student': student, 'stats': stats})

    rules = InternalMarkRule.objects.filter(is_active=True)
    return render(request, 'core/staff/class_incharge_marks.html', {
        'incharge_class': incharge_class,
        'subjects': subjects,
        'selected_subject': selected_subject,
        'rows': rows,
        'rules': rules,
    })


@class_incharge_required
def class_incharge_reports(request):
    incharge_class = _require_assigned_incharge_class(request)
    if not incharge_class:
        return redirect('class_incharge_home')

    students = incharge_class.students.select_related('user').order_by('register_number')
    report_rows = []
    for student in students:
        ov = get_student_overview(student)
        avg_marks = (
            round(sum(s['total_marks'] for s in ov['subject_stats']) / len(ov['subject_stats']), 1)
            if ov['subject_stats']
            else 0.0
        )
        report_rows.append({
            'student': student,
            'total_days': ov['total_working_days'],
            'present_days': ov['total_present_days'],
            'absent_days': ov['total_absent_days'],
            'percentage': ov['overall_percentage'],
            'avg_internal': avg_marks,
        })

    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{incharge_class.display_name}_report.csv"'
        writer = csv.writer(response)
        writer.writerow(['Register No', 'Roll No', 'Student Name', 'Total Sessions', 'Present', 'Absent', 'Attendance %', 'Avg Internal Marks'])
        for r in report_rows:
            writer.writerow([
                r['student'].register_number,
                r['student'].roll_number,
                r['student'].user.get_display_name(),
                r['total_days'],
                r['present_days'],
                r['absent_days'],
                r['percentage'],
                r['avg_internal'],
            ])
        return response

    return render(request, 'core/staff/class_incharge_reports.html', {
        'incharge_class': incharge_class,
        'report_rows': report_rows,
    })


# --- B. Handling Subjects Views (Attendance Only) ---

@role_required(User.Role.STAFF)
def handling_subjects_home(request):
    staff = request.user.staff_profile
    allocations = staff.subject_allocations.select_related(
        'subject',
        'class_section__department',
    ).annotate(student_count=Count('class_section__students'))
    return render(request, 'core/staff/handling_subjects.html', {
        'staff': staff,
        'allocations': allocations,
    })


@role_required(User.Role.STAFF)
def mark_attendance(request, allocation_id):
    staff = request.user.staff_profile
    allocation = get_object_or_404(
        SubjectAllocation.objects.select_related('subject', 'class_section__department'),
        id=allocation_id,
        staff=staff,
    )
    selected_date_str = request.GET.get('date') or request.POST.get('date') or date.today().isoformat()
    try:
        selected_date = date.fromisoformat(selected_date_str)
    except ValueError:
        selected_date = date.today()

    students = allocation.class_section.students.select_related('user').order_by('register_number')
    existing_records = Attendance.objects.filter(
        class_section=allocation.class_section,
        subject=allocation.subject,
        date=selected_date,
    ).select_related('student__user')
    already_marked = existing_records.exists()

    if request.method == 'POST':
        if already_marked:
            messages.error(
                request,
                f'Duplicate entry blocked: Attendance for {allocation.subject.code} on {selected_date} is already recorded.',
            )
            return redirect(f"{request.path}?date={selected_date.isoformat()}")

        with transaction.atomic():
            created_count = 0
            for student in students:
                status_val = request.POST.get(f'status_{student.id}', Attendance.Status.PRESENT)
                if status_val not in (Attendance.Status.PRESENT, Attendance.Status.ABSENT):
                    status_val = Attendance.Status.PRESENT
                try:
                    Attendance.objects.create(
                        student=student,
                        subject=allocation.subject,
                        class_section=allocation.class_section,
                        date=selected_date,
                        status=status_val,
                        marked_by=staff,
                    )
                    created_count += 1
                except IntegrityError:
                    messages.error(request, 'Duplicate attendance entry detected and prevented.')
                    return redirect(f"{request.path}?date={selected_date.isoformat()}")

        messages.success(request, f'Attendance recorded for {created_count} students on {selected_date}.')
        return redirect('attendance_records', allocation_id=allocation.id)

    return render(request, 'core/staff/mark_attendance.html', {
        'allocation': allocation,
        'students': students,
        'selected_date': selected_date.isoformat(),
        'already_marked': already_marked,
        'existing_records': existing_records,
    })


@role_required(User.Role.STAFF)
def attendance_records(request, allocation_id):
    staff = request.user.staff_profile
    allocation = get_object_or_404(
        SubjectAllocation.objects.select_related('subject', 'class_section__department'),
        id=allocation_id,
        staff=staff,
    )
    filter_date = request.GET.get('date', '').strip()
    records = Attendance.objects.filter(
        class_section=allocation.class_section,
        subject=allocation.subject,
    ).select_related('student__user')
    if filter_date:
        records = records.filter(date=filter_date)

    dates = Attendance.objects.filter(
        class_section=allocation.class_section,
        subject=allocation.subject,
    ).values_list('date', flat=True).distinct().order_by('-date')

    return render(request, 'core/staff/attendance_records.html', {
        'allocation': allocation,
        'records': records[:200],
        'filter_date': filter_date,
        'available_dates': dates,
    })


# ---------------------------------------------------------------------------
# College Admin Dashboard & Management
# ---------------------------------------------------------------------------

@role_required(User.Role.ADMIN)
def admin_dashboard(request):
    departments = Department.objects.annotate(
        class_count=Count('classes', distinct=True),
        staff_count=Count('staff_members', distinct=True),
        student_count=Count('classes__students', distinct=True),
    )
    total_departments = departments.count()
    total_staff = Staff.objects.count()
    total_students = Student.objects.count()
    total_classes = ClassSection.objects.count()
    total_incharges = ClassSection.objects.filter(class_incharge__isnull=False).count()

    att_agg = Attendance.objects.aggregate(
        total=Count('id'),
        present=Count('id', filter=Q(status=Attendance.Status.PRESENT)),
        absent=Count('id', filter=Q(status=Attendance.Status.ABSENT)),
    )
    dept_labels = [d.code for d in departments]
    dept_student_counts = [d.student_count for d in departments]

    return render(request, 'core/admin/dashboard.html', {
        'total_departments': total_departments,
        'total_staff': total_staff,
        'total_students': total_students,
        'total_classes': total_classes,
        'total_incharges': total_incharges,
        'departments': departments,
        'present_total': att_agg['present'] or 0,
        'absent_total': att_agg['absent'] or 0,
        'dept_labels_json': json.dumps(dept_labels),
        'dept_student_counts_json': json.dumps(dept_student_counts),
    })


@role_required(User.Role.ADMIN)
def department_list(request):
    form = DepartmentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Department added successfully.')
        return redirect('department_list')

    departments = Department.objects.annotate(
        class_count=Count('classes', distinct=True),
        staff_count=Count('staff_members', distinct=True),
        student_count=Count('classes__students', distinct=True),
    )
    return render(request, 'core/admin/department_list.html', {
        'departments': departments,
        'form': form,
    })


@role_required(User.Role.ADMIN)
def department_detail(request, dept_id):
    department = get_object_or_404(Department, id=dept_id)
    class_form = ClassSectionForm(initial={'department': department})
    subject_form = SubjectForm(initial={'department': department})
    alloc_form = SubjectAllocationForm()
    alloc_form.fields['subject'].queryset = Subject.objects.filter(department=department)
    alloc_form.fields['class_section'].queryset = ClassSection.objects.filter(department=department)

    if request.method == 'POST':
        form_type = request.POST.get('form_type')
        if form_type == 'add_class':
            class_form = ClassSectionForm(request.POST)
            if class_form.is_valid():
                class_form.save()
                messages.success(request, 'Class section added.')
                return redirect('department_detail', dept_id=department.id)
        elif form_type == 'add_subject':
            subject_form = SubjectForm(request.POST)
            if subject_form.is_valid():
                subject_form.save()
                messages.success(request, 'Subject added.')
                return redirect('department_detail', dept_id=department.id)
        elif form_type == 'add_allocation':
            alloc_form = SubjectAllocationForm(request.POST)
            if alloc_form.is_valid():
                alloc_form.save()
                messages.success(request, 'Subject allocation saved.')
                return redirect('department_detail', dept_id=department.id)

    classes = department.classes.select_related('class_incharge__user').annotate(
        student_count=Count('students', distinct=True),
        working_days=Count('attendances__date', distinct=True),
        present_count=Count('attendances', filter=Q(attendances__status=Attendance.Status.PRESENT), distinct=True),
        absent_count=Count('attendances', filter=Q(attendances__status=Attendance.Status.ABSENT), distinct=True),
    ).prefetch_related('subject_allocations__subject', 'subject_allocations__staff__user')

    dept_att = Attendance.objects.filter(class_section__department=department).aggregate(
        working_days=Count('date', distinct=True),
        total=Count('id'),
        present=Count('id', filter=Q(status=Attendance.Status.PRESENT)),
        absent=Count('id', filter=Q(status=Attendance.Status.ABSENT)),
    )
    dept_working_days = dept_att['working_days'] or 0
    dept_present = dept_att['present'] or 0
    dept_absent = dept_att['absent'] or 0
    dept_total = dept_att['total'] or 0
    dept_attendance_pct = round(dept_present * 100.0 / dept_total, 1) if dept_total else 0.0

    class_rows = []
    class_labels = []
    class_present_data = []
    class_absent_data = []
    for cls in classes:
        tot_cls = cls.present_count + cls.absent_count
        pct = round(cls.present_count * 100.0 / tot_cls, 1) if tot_cls else 0.0
        class_rows.append({
            'cls': cls,
            'attendance_pct': pct,
        })
        class_labels.append(cls.display_name)
        class_present_data.append(cls.present_count)
        class_absent_data.append(cls.absent_count)

    subjects = department.subjects.all()

    return render(request, 'core/admin/department_detail.html', {
        'department': department,
        'class_rows': class_rows,
        'dept_working_days': dept_working_days,
        'dept_present': dept_present,
        'dept_absent': dept_absent,
        'dept_attendance_pct': dept_attendance_pct,
        'class_labels_json': json.dumps(class_labels),
        'class_present_json': json.dumps(class_present_data),
        'class_absent_json': json.dumps(class_absent_data),
        'subjects': subjects,
        'class_form': class_form,
        'subject_form': subject_form,
        'alloc_form': alloc_form,
    })


@role_required(User.Role.ADMIN)
def staff_list(request):
    staff_members = Staff.objects.select_related(
        'user',
        'department',
        'incharge_class',
    ).prefetch_related('subject_allocations__subject', 'subject_allocations__class_section')
    return render(request, 'core/admin/staff_list.html', {'staff_members': staff_members})


@role_required(User.Role.ADMIN)
def staff_create(request):
    form = StaffForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        uid = form.cleaned_data['unique_id'].strip()
        password = form.cleaned_data['password']
        if not password:
            messages.error(request, 'Password is required when creating a new staff member.')
        elif User.objects.filter(username__iexact=uid).exists() or Staff.objects.filter(unique_id__iexact=uid).exists():
            messages.error(request, f'Staff Unique ID {uid} already exists.')
        else:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=uid,
                    email=form.cleaned_data.get('email', ''),
                    full_name=form.cleaned_data['full_name'].strip(),
                    role=User.Role.STAFF,
                    password=password,
                )
                staff = form.save(commit=False)
                staff.user = user
                staff.save()
                incharge_class = form.cleaned_data.get('incharge_class')
                if incharge_class:
                    incharge_class.class_incharge = staff
                    incharge_class.save()
            messages.success(request, f'Staff {staff.user.get_display_name()} created.')
            return redirect('staff_list')

    return render(request, 'core/admin/staff_form.html', {
        'form': form,
        'action_title': 'Add New Staff',
    })


@role_required(User.Role.ADMIN)
def staff_edit(request, staff_id):
    staff = get_object_or_404(Staff, id=staff_id)
    current_incharge = getattr(staff, 'incharge_class', None)
    form = StaffForm(
        request.POST or None,
        instance=staff,
        initial={
            'full_name': staff.user.get_display_name(),
            'email': staff.user.email,
            'incharge_class': current_incharge,
        },
    )
    if request.method == 'POST' and form.is_valid():
        uid = form.cleaned_data['unique_id'].strip()
        if Staff.objects.filter(unique_id__iexact=uid).exclude(id=staff.id).exists():
            messages.error(request, f'Another staff member already uses Unique ID {uid}.')
        else:
            with transaction.atomic():
                staff = form.save()
                staff.user.username = uid
                staff.user.full_name = form.cleaned_data['full_name'].strip()
                staff.user.email = form.cleaned_data.get('email', '')
                new_pw = form.cleaned_data.get('password')
                if new_pw:
                    staff.user.set_password(new_pw)
                staff.user.save()

                new_incharge = form.cleaned_data.get('incharge_class')
                if current_incharge and current_incharge != new_incharge:
                    current_incharge.class_incharge = None
                    current_incharge.save()
                if new_incharge and new_incharge != current_incharge:
                    new_incharge.class_incharge = staff
                    new_incharge.save()
            messages.success(request, 'Staff details updated.')
            return redirect('staff_list')

    return render(request, 'core/admin/staff_form.html', {
        'form': form,
        'staff_obj': staff,
        'action_title': 'Edit Staff Details',
    })


@role_required(User.Role.ADMIN)
def staff_delete(request, staff_id):
    staff = get_object_or_404(Staff, id=staff_id)
    if request.method == 'POST':
        name = staff.user.get_display_name()
        staff.user.delete()  # cascades to Staff
        messages.success(request, f'Staff {name} deleted.')
    return redirect('staff_list')


@role_required(User.Role.ADMIN)
def mark_rules(request):
    form = InternalMarkRuleForm(request.POST or None)
    if request.method == 'POST':
        if 'delete_rule_id' in request.POST:
            rule = get_object_or_404(InternalMarkRule, id=request.POST['delete_rule_id'])
            rule.delete()
            messages.success(request, 'Rule deleted.')
            return redirect('mark_rules')
        elif form.is_valid():
            form.save()
            messages.success(request, 'Internal mark rule added.')
            return redirect('mark_rules')

    rules = InternalMarkRule.objects.all()
    return render(request, 'core/admin/mark_rules.html', {
        'rules': rules,
        'form': form,
    })


@role_required(User.Role.ADMIN)
def admin_user_create(request):
    form = AdminCreateUserForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        role = form.cleaned_data['role']
        full_name = form.cleaned_data['full_name'].strip()
        email = (form.cleaned_data.get('email') or '').strip()
        password = form.cleaned_data.get('password') or ''

        if role == User.Role.STUDENT:
            reg_no = (form.cleaned_data.get('register_number') or '').strip()
            dob = form.cleaned_data.get('dob')
            cls = form.cleaned_data.get('class_section')
            if not reg_no or not dob or not cls:
                messages.error(request, 'Register Number, Date of Birth, and Class Section are required for a Student.')
            elif User.objects.filter(username__iexact=reg_no).exists() or Student.objects.filter(register_number__iexact=reg_no).exists():
                messages.error(request, f'Student with Register Number {reg_no} already exists.')
            else:
                with transaction.atomic():
                    user = User.objects.create_user(
                        username=reg_no,
                        email=email,
                        full_name=full_name,
                        role=User.Role.STUDENT,
                        password=dob.strftime('%Y-%m-%d'),
                    )
                    Student.objects.create(
                        user=user,
                        register_number=reg_no,
                        roll_number=(form.cleaned_data.get('roll_number') or '').strip(),
                        dob=dob,
                        class_section=cls,
                        email=email,
                    )
                messages.success(request, f'Student user {full_name} ({reg_no}) created.')
                return redirect('admin_dashboard')

        elif role == User.Role.STAFF:
            uid = (form.cleaned_data.get('unique_id') or '').strip()
            dept = form.cleaned_data.get('department')
            if not uid or not dept or not password:
                messages.error(request, 'Unique ID, Department, and Password are required for Staff.')
            elif User.objects.filter(username__iexact=uid).exists() or Staff.objects.filter(unique_id__iexact=uid).exists():
                messages.error(request, f'Staff with Unique ID {uid} already exists.')
            else:
                with transaction.atomic():
                    user = User.objects.create_user(
                        username=uid,
                        email=email,
                        full_name=full_name,
                        role=User.Role.STAFF,
                        password=password,
                    )
                    Staff.objects.create(
                        user=user,
                        unique_id=uid,
                        department=dept,
                        designation=(form.cleaned_data.get('designation') or 'Assistant Professor').strip(),
                        is_class_incharge_authorized=bool(form.cleaned_data.get('is_class_incharge_authorized')),
                    )
                messages.success(request, f'Staff user {full_name} ({uid}) created.')
                return redirect('staff_list')

        elif role == User.Role.ADMIN:
            if not email or not password:
                messages.error(request, 'Gmail ID and Password are required for College Admin.')
            elif User.objects.filter(email__iexact=email).exists() or User.objects.filter(username__iexact=email).exists():
                messages.error(request, f'An account with email {email} already exists.')
            else:
                with transaction.atomic():
                    admin_u = User.objects.create_user(
                        username=email,
                        email=email,
                        full_name=full_name,
                        role=User.Role.ADMIN,
                        password=password,
                        is_staff=True,
                        is_superuser=True,
                    )
                    CollegeAdmin.objects.create(
                        user=admin_u,
                        email=email,
                        full_name=full_name,
                    )
                messages.success(request, f'College Admin user {full_name} ({email}) created.')
                return redirect('admin_dashboard')

    return render(request, 'core/admin/user_create.html', {'form': form})


@role_required(User.Role.ADMIN, User.Role.STAFF)
def react_portal(request):
    return render(request, 'core/react_portal.html')
