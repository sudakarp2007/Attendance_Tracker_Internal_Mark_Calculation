from decimal import Decimal
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models


class User(AbstractUser):
    """Custom user model supporting role-based access control."""

    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'College Admin'
        STAFF = 'STAFF', 'Staff'
        STUDENT = 'STUDENT', 'Student'

    role = models.CharField(
        max_length=15,
        choices=Role.choices,
        default=Role.STUDENT,
    )
    full_name = models.CharField(max_length=150, blank=True)

    def get_display_name(self):
        return self.full_name or self.get_full_name() or self.username

    def __str__(self):
        return f"{self.get_display_name()} ({self.role})"


class Department(models.Model):
    """Academic department (e.g., CSE, ECE, IT)."""

    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['code']

    def __str__(self):
        return f"{self.code} - {self.name}"


class Staff(models.Model):
    """Staff profile linked to a User with role=STAFF."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='staff_profile',
    )
    unique_id = models.CharField(max_length=30, unique=True)
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name='staff_members',
    )
    designation = models.CharField(max_length=100, default='Assistant Professor')
    phone = models.CharField(max_length=20, blank=True)
    is_class_incharge_authorized = models.BooleanField(
        default=False,
        help_text='Whether this staff member is authorized to act as a Class Incharge.',
    )

    class Meta:
        ordering = ['unique_id']
        verbose_name_plural = 'Staff'

    def __str__(self):
        return f"{self.user.get_display_name()} ({self.unique_id})"


class CollegeAdmin(models.Model):
    """College Admin profile linked to a User with role=ADMIN."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='admin_profile',
    )
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=150)
    designation = models.CharField(max_length=100, default='College Administrator')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'core_admin'
        ordering = ['id']
        verbose_name = 'College Admin'
        verbose_name_plural = 'College Admins'

    def __str__(self):
        return f"{self.full_name} ({self.email})"


class ClassSection(models.Model):
    """A specific class and section under a department (e.g., III Year CSE - Sec A)."""

    YEAR_CHOICES = [
        (1, 'I Year'),
        (2, 'II Year'),
        (3, 'III Year'),
        (4, 'IV Year'),
    ]

    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='classes',
    )
    year = models.PositiveSmallIntegerField(choices=YEAR_CHOICES, default=1)
    section = models.CharField(max_length=10, default='A')
    academic_year = models.CharField(max_length=20, default='2025-2026')
    class_incharge = models.OneToOneField(
        Staff,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='incharge_class',
    )

    class Meta:
        ordering = ['department__code', 'year', 'section']
        unique_together = ('department', 'year', 'section')

    @property
    def display_name(self):
        return f"{self.get_year_display()} {self.department.code} - Sec {self.section}"

    def __str__(self):
        return self.display_name


class Subject(models.Model):
    """Academic subject belonging to a department and year."""

    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=150)
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='subjects',
    )
    year = models.PositiveSmallIntegerField(choices=ClassSection.YEAR_CHOICES, default=1)
    max_internal_marks = models.PositiveIntegerField(default=25)

    class Meta:
        ordering = ['department__code', 'year', 'code']

    def __str__(self):
        return f"{self.code} - {self.name}"


class SubjectAllocation(models.Model):
    """Maps a staff member to a subject for a specific class section."""

    staff = models.ForeignKey(
        Staff,
        on_delete=models.CASCADE,
        related_name='subject_allocations',
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name='allocations',
    )
    class_section = models.ForeignKey(
        ClassSection,
        on_delete=models.CASCADE,
        related_name='subject_allocations',
    )

    class Meta:
        ordering = ['class_section', 'subject__code']
        unique_together = ('subject', 'class_section')

    def __str__(self):
        return f"{self.subject.code} -> {self.class_section.display_name} ({self.staff.user.get_display_name()})"


class Student(models.Model):
    """Student profile linked to a User with role=STUDENT."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='student_profile',
    )
    register_number = models.CharField(max_length=30, unique=True)
    roll_number = models.CharField(max_length=20, blank=True)
    dob = models.DateField(verbose_name='Date of Birth')
    class_section = models.ForeignKey(
        ClassSection,
        on_delete=models.PROTECT,
        related_name='students',
    )
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)

    class Meta:
        ordering = ['register_number']

    def __str__(self):
        return f"{self.user.get_display_name()} ({self.register_number})"


class Attendance(models.Model):
    """Daily subject-wise attendance record for a student."""

    class Status(models.TextChoices):
        PRESENT = 'PRESENT', 'Present'
        ABSENT = 'ABSENT', 'Absent'

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='attendances',
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name='attendances',
    )
    class_section = models.ForeignKey(
        ClassSection,
        on_delete=models.CASCADE,
        related_name='attendances',
    )
    date = models.DateField()
    status = models.CharField(max_length=10, choices=Status.choices)
    marked_by = models.ForeignKey(
        Staff,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='marked_attendances',
    )
    marked_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', 'student__register_number']
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'subject', 'date'],
                name='unique_student_subject_date_attendance',
            )
        ]

    def __str__(self):
        return f"{self.student.register_number} | {self.subject.code} | {self.date} | {self.status}"


class InternalMarkRule(models.Model):
    """Configurable attendance-to-internal-marks slab."""

    name = models.CharField(max_length=100)
    min_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    max_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    marks_awarded = models.DecimalField(max_digits=5, decimal_places=2)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-min_percentage']

    def clean(self):
        if self.min_percentage > self.max_percentage:
            raise ValidationError('Minimum percentage cannot exceed maximum percentage.')

    def __str__(self):
        return f"{self.name} ({self.min_percentage}% - {self.max_percentage}% -> {self.marks_awarded} marks)"


class InternalMark(models.Model):
    """Stored subject-wise internal mark calculation for a student."""

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='internal_marks',
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name='internal_marks',
    )
    attendance_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    attendance_marks = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    assessment_marks = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    total_marks = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    updated_by = models.ForeignKey(
        Staff,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='updated_internal_marks',
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['student__register_number', 'subject__code']
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'subject'],
                name='unique_student_subject_internal_mark',
            )
        ]

    def __str__(self):
        return f"{self.student.register_number} | {self.subject.code} | {self.total_marks}"


class PasswordResetToken(models.Model):
    """Database-backed password reset token for Staff, Admin, and Student accounts."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='reset_tokens',
    )
    token = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} | used={self.is_used}"
