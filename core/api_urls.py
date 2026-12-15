from django.urls import path
from . import api_views

urlpatterns = [
    path('health/', api_views.api_health, name='api_health'),
    path('departments/', api_views.api_departments, name='api_departments'),
    path('departments/<int:dept_id>/', api_views.api_department_detail, name='api_department_detail'),
    path('staff/', api_views.api_staff_list, name='api_staff_list'),
    path('staff/<str:unique_id>/', api_views.api_staff_detail, name='api_staff_detail'),
    path('admins/', api_views.api_admins, name='api_admins'),
    path('admins/<int:admin_id>/', api_views.api_admin_detail, name='api_admin_detail'),
    path('students/', api_views.api_students, name='api_students'),
    path('students/<str:register_number>/overview/', api_views.api_student_overview, name='api_student_overview'),
    path('students/<str:register_number>/', api_views.api_student_detail, name='api_student_detail'),
    path('attendance/', api_views.api_attendance_list, name='api_attendance_list'),
    path('attendance/mark/', api_views.api_mark_attendance, name='api_mark_attendance'),
    path('attendance/<int:att_id>/', api_views.api_attendance_detail, name='api_attendance_detail'),
    path('internal-marks/', api_views.api_internal_marks, name='api_internal_marks'),
    path('mark-rules/', api_views.api_mark_rules, name='api_mark_rules'),
]
