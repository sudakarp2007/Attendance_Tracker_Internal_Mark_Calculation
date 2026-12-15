from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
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


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'full_name', 'email', 'role', 'is_active')
    list_filter = ('role', 'is_active')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Role Info', {'fields': ('role', 'full_name')}),
    )


admin.site.register(Department)
admin.site.register(CollegeAdmin)
admin.site.register(Staff)
admin.site.register(ClassSection)
admin.site.register(Subject)
admin.site.register(SubjectAllocation)
admin.site.register(Student)
admin.site.register(Attendance)
admin.site.register(InternalMarkRule)
admin.site.register(InternalMark)
admin.site.register(PasswordResetToken)
