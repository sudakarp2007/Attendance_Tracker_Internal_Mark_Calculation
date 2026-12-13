from django import forms
from .models import (
    ClassSection,
    Department,
    InternalMarkRule,
    Staff,
    Student,
    Subject,
    SubjectAllocation,
)


class StudentLoginForm(forms.Form):
    register_number = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 2023CSE001'}),
    )
    dob = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        label='Date of Birth',
    )


class StaffLoginForm(forms.Form):
    unique_id = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. STF-CSE-001'}),
        label='Staff Unique ID',
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Enter password'}),
    )


class AdminLoginForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'admin@gmail.com'}),
        label='Gmail ID',
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Enter password'}),
    )


class StudentForm(forms.ModelForm):
    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Student Full Name'}),
    )

    class Meta:
        model = Student
        fields = ['register_number', 'roll_number', 'dob', 'phone', 'email']
        widgets = {
            'register_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 2023CSE001'}),
            'roll_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 26CSE01'}),
            'dob': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone number'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'student@college.edu'}),
        }


class StaffForm(forms.ModelForm):
    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Dr. Sarah Jenkins'}),
    )
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'staff@college.edu'}),
    )
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Leave blank to keep existing'}),
        help_text='Required when creating a new staff account.',
    )
    incharge_class = forms.ModelChoiceField(
        queryset=ClassSection.objects.all(),
        required=False,
        empty_label='-- None (Not a Class Incharge) --',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    class Meta:
        model = Staff
        fields = ['unique_id', 'department', 'designation', 'phone', 'is_class_incharge_authorized']
        widgets = {
            'unique_id': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'STF-CSE-001'}),
            'department': forms.Select(attrs={'class': 'form-select'}),
            'designation': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'is_class_incharge_authorized': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ['code', 'name', 'description']
        widgets = {
            'code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. CSE'}),
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Computer Science & Engineering'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class ClassSectionForm(forms.ModelForm):
    class Meta:
        model = ClassSection
        fields = ['department', 'year', 'section', 'academic_year', 'class_incharge']
        widgets = {
            'department': forms.Select(attrs={'class': 'form-select'}),
            'year': forms.Select(attrs={'class': 'form-select'}),
            'section': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'A'}),
            'academic_year': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '2025-2026'}),
            'class_incharge': forms.Select(attrs={'class': 'form-select'}),
        }


class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = ['code', 'name', 'department', 'year', 'max_internal_marks']
        widgets = {
            'code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'CS3401'}),
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Algorithms'}),
            'department': forms.Select(attrs={'class': 'form-select'}),
            'year': forms.Select(attrs={'class': 'form-select'}),
            'max_internal_marks': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 100}),
        }


class SubjectAllocationForm(forms.ModelForm):
    class Meta:
        model = SubjectAllocation
        fields = ['staff', 'subject', 'class_section']
        widgets = {
            'staff': forms.Select(attrs={'class': 'form-select'}),
            'subject': forms.Select(attrs={'class': 'form-select'}),
            'class_section': forms.Select(attrs={'class': 'form-select'}),
        }


class InternalMarkRuleForm(forms.ModelForm):
    class Meta:
        model = InternalMarkRule
        fields = ['name', 'min_percentage', 'max_percentage', 'marks_awarded', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 90% - 100%'}),
            'min_percentage': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'max_percentage': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'marks_awarded': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class AdminCreateUserForm(forms.Form):
    ROLE_CHOICES = [
        ('STUDENT', 'Student'),
        ('STAFF', 'Staff'),
        ('ADMIN', 'College Admin'),
    ]
    role = forms.ChoiceField(
        choices=ROLE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_user_role'}),
    )
    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Full Name'}),
    )
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'user@college.edu / admin@gmail.com'}),
    )
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password (for Staff / Admin)'}),
    )

    # Student-specific fields
    register_number = forms.CharField(
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 2023CSE010'}),
    )
    roll_number = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 26CSE10'}),
    )
    dob = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        label='Date of Birth',
    )
    class_section = forms.ModelChoiceField(
        queryset=ClassSection.objects.select_related('department').all(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    # Staff-specific fields
    unique_id = forms.CharField(
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. STF-CSE-005'}),
    )
    department = forms.ModelChoiceField(
        queryset=Department.objects.all(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    designation = forms.CharField(
        max_length=100,
        required=False,
        initial='Assistant Professor',
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    is_class_incharge_authorized = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
    )


class PublicRegisterUserForm(forms.Form):
    ROLE_CHOICES = [
        ('STUDENT', 'Student'),
        ('STAFF', 'Staff'),
    ]
    role = forms.ChoiceField(
        choices=ROLE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_reg_role'}),
    )
    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Full Name'}),
    )
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'email@college.edu'}),
    )
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Create Password (for Staff)'}),
    )
    register_number = forms.CharField(
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 2023CSE050'}),
    )
    dob = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        label='Date of Birth',
    )
    class_section = forms.ModelChoiceField(
        queryset=ClassSection.objects.select_related('department').all(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    unique_id = forms.CharField(
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. STF-CSE-010'}),
    )
    department = forms.ModelChoiceField(
        queryset=Department.objects.all(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )


class ForgotPasswordForm(forms.Form):
    ROLE_CHOICES = [
        ('STAFF', 'Staff'),
        ('ADMIN', 'College Admin'),
        ('STUDENT', 'Student (Reset DOB)'),
    ]
    role = forms.ChoiceField(
        choices=ROLE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    identifier = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Staff Unique ID / Admin Gmail / Student Reg No'}),
        label='Account ID / Email',
    )
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Registered Email (optional verification)'}),
    )


class ResetPasswordForm(forms.Form):
    new_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Enter New Password'}),
        label='New Password',
    )
    confirm_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm New Password'}),
        label='Confirm Password',
    )
    new_dob = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        label='New Date of Birth (Students only)',
    )
