from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from django.db.models import Count, Q
from .models import Attendance, InternalMark, InternalMarkRule, SubjectAllocation


def calculate_attendance_marks(percentage: Decimal, max_marks: int = 25) -> Decimal:
    """Compute attendance-based internal marks using active InternalMarkRule slabs."""
    rules = InternalMarkRule.objects.filter(is_active=True).order_by('-min_percentage')
    for rule in rules:
        if rule.min_percentage <= percentage <= rule.max_percentage:
            awarded = min(Decimal(rule.marks_awarded), Decimal(max_marks))
            return awarded.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    # Fallback proportional calculation if no slab matched
    if percentage <= 0:
        return Decimal('0.00')
    scaled = (percentage / Decimal('100.00')) * Decimal(max_marks)
    return min(scaled, Decimal(max_marks)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def get_student_subject_stats(student, subject):
    """Return dynamic attendance and internal marks stats for a student in a subject."""
    qs = Attendance.objects.filter(student=student, subject=subject)
    agg = qs.aggregate(
        total=Count('id'),
        present=Count('id', filter=Q(status=Attendance.Status.PRESENT)),
        absent=Count('id', filter=Q(status=Attendance.Status.ABSENT)),
    )
    total = agg['total'] or 0
    present = agg['present'] or 0
    absent = agg['absent'] or 0
    percentage = (
        (Decimal(present) * Decimal('100.00') / Decimal(total)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        if total > 0
        else Decimal('0.00')
    )
    computed_att_marks = calculate_attendance_marks(percentage, subject.max_internal_marks)
    saved_mark = InternalMark.objects.filter(student=student, subject=subject).first()
    assessment_marks = saved_mark.assessment_marks if saved_mark else Decimal('0.00')
    total_marks = min(
        computed_att_marks + assessment_marks,
        Decimal(subject.max_internal_marks),
    ).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    return {
        'subject': subject,
        'total_classes': total,
        'present_days': present,
        'absent_days': absent,
        'attendance_percentage': float(percentage),
        'attendance_marks': float(computed_att_marks),
        'assessment_marks': float(assessment_marks),
        'total_marks': float(total_marks),
        'max_marks': subject.max_internal_marks,
        'saved_mark': saved_mark,
    }


def get_student_overview(student):
    """Return overall attendance metrics, monthly chart data, and subject-wise marks for a student."""
    attendances = Attendance.objects.filter(student=student).select_related('subject').order_by('date')
    total = attendances.count()
    present = attendances.filter(status=Attendance.Status.PRESENT).count()
    absent = attendances.filter(status=Attendance.Status.ABSENT).count()
    overall_pct = round((present * 100.0 / total), 1) if total > 0 else 0.0

    # Month-wise breakdown for chart
    monthly = defaultdict(lambda: {'present': 0, 'absent': 0, 'total': 0})
    for att in attendances:
        month_key = att.date.strftime('%b %Y')
        monthly[month_key]['total'] += 1
        if att.status == Attendance.Status.PRESENT:
            monthly[month_key]['present'] += 1
        else:
            monthly[month_key]['absent'] += 1

    month_labels = list(monthly.keys())
    month_present = [monthly[m]['present'] for m in month_labels]
    month_absent = [monthly[m]['absent'] for m in month_labels]
    month_rows = [
        {
            'month': m,
            'total': monthly[m]['total'],
            'present': monthly[m]['present'],
            'absent': monthly[m]['absent'],
            'percentage': round(monthly[m]['present'] * 100.0 / monthly[m]['total'], 1) if monthly[m]['total'] else 0.0,
        }
        for m in month_labels
    ]

    # Subjects handled for student's class (allocated subjects or department+year subjects)
    allocations = SubjectAllocation.objects.filter(class_section=student.class_section).select_related('subject', 'staff__user')
    subjects = [alloc.subject for alloc in allocations]
    if not subjects:
        subjects = list(student.class_section.department.subjects.filter(year=student.class_section.year))

    subject_stats = [get_student_subject_stats(student, subj) for subj in subjects]

    return {
        'total_working_days': total,
        'total_present_days': present,
        'total_absent_days': absent,
        'overall_percentage': overall_pct,
        'month_labels': month_labels,
        'month_present': month_present,
        'month_absent': month_absent,
        'month_rows': month_rows,
        'subject_stats': subject_stats,
    }


def recalculate_class_internal_marks(class_section, updated_by=None):
    """Recalculate and persist InternalMark records for all students & subjects in a class."""
    allocations = SubjectAllocation.objects.filter(class_section=class_section).select_related('subject')
    subjects = [a.subject for a in allocations]
    if not subjects:
        subjects = list(class_section.department.subjects.filter(year=class_section.year))

    students = class_section.students.all()
    updated_count = 0
    for student in students:
        for subject in subjects:
            stats = get_student_subject_stats(student, subject)
            pct = Decimal(str(stats['attendance_percentage']))
            att_marks = Decimal(str(stats['attendance_marks']))
            obj, _ = InternalMark.objects.get_or_create(
                student=student,
                subject=subject,
            )
            obj.attendance_percentage = pct
            obj.attendance_marks = att_marks
            obj.total_marks = min(
                att_marks + obj.assessment_marks,
                Decimal(subject.max_internal_marks),
            )
            if updated_by is not None:
                obj.updated_by = updated_by
            obj.save()
            updated_count += 1
    return updated_count
