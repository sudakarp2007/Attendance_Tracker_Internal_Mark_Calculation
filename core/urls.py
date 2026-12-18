from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing, name='landing'),
    path('dashboard/', views.dashboard_redirect, name='dashboard_redirect'),
    path('logout/', views.logout_view, name='logout'),

    # Role-specific logins
    path('login/student/', views.student_login, name='student_login'),
    path('login/staff/', views.staff_login, name='staff_login'),
    path('login/admin/', views.admin_login, name='admin_login'),
    path('register/', views.register_user, name='register_user'),
    path('forgot-password/', views.forgot_password, name='forgot_password'),
    path('reset-password/<str:token>/', views.reset_password, name='reset_password'),

    # Student
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),

    # Staff
    path('staff/dashboard/', views.staff_dashboard, name='staff_dashboard'),
    path('staff/class-incharge/', views.class_incharge_home, name='class_incharge_home'),
    path('staff/class-incharge/students/add/', views.class_incharge_student_add, name='class_incharge_student_add'),
    path('staff/class-incharge/students/<int:student_id>/', views.class_incharge_student_detail, name='class_incharge_student_detail'),
    path('staff/class-incharge/students/<int:student_id>/edit/', views.class_incharge_student_edit, name='class_incharge_student_edit'),
    path('staff/class-incharge/students/<int:student_id>/delete/', views.class_incharge_student_delete, name='class_incharge_student_delete'),
    path('staff/class-incharge/internal-marks/', views.class_incharge_marks, name='class_incharge_marks'),
    path('staff/class-incharge/reports/', views.class_incharge_reports, name='class_incharge_reports'),

    path('staff/subjects/', views.handling_subjects_home, name='handling_subjects_home'),
    path('staff/subjects/<int:allocation_id>/mark/', views.mark_attendance, name='mark_attendance'),
    path('staff/subjects/<int:allocation_id>/records/', views.attendance_records, name='attendance_records'),

    # College Admin
    path('college-admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('college-admin/departments/', views.department_list, name='department_list'),
    path('college-admin/departments/<int:dept_id>/', views.department_detail, name='department_detail'),
    path('college-admin/staff/', views.staff_list, name='staff_list'),
    path('college-admin/staff/add/', views.staff_create, name='staff_create'),
    path('college-admin/staff/<int:staff_id>/edit/', views.staff_edit, name='staff_edit'),
    path('college-admin/staff/<int:staff_id>/delete/', views.staff_delete, name='staff_delete'),
    path('college-admin/users/create/', views.admin_user_create, name='admin_user_create'),
    path('college-admin/mark-rules/', views.mark_rules, name='mark_rules'),
    path('react-app/', views.react_portal, name='react_portal'),
]
