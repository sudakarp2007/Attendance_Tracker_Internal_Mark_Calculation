from datetime import date
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from .models import Attendance, ClassSection, PasswordResetToken, Staff, Student, SubjectAllocation, User


class CollegePortalTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_data')

    def setUp(self):
        self.client = Client()

    def test_landing_page_has_three_login_options(self):
        res = self.client.get(reverse('landing'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Student Login')
        self.assertContains(res, 'Staff Login')
        self.assertContains(res, 'College Admin Login')

    def test_student_login_and_rbac(self):
        res = self.client.post(reverse('student_login'), {
            'register_number': '2023CSE001',
            'dob': '2005-05-14',
        })
        self.assertRedirects(res, reverse('student_dashboard'))

        dash = self.client.get(reverse('student_dashboard'))
        self.assertEqual(dash.status_code, 200)
        self.assertContains(dash, 'Karthik S.')
        self.assertContains(dash, 'CS3401')

        # Student cannot access Staff or Admin dashboards
        self.assertRedirects(self.client.get(reverse('staff_dashboard'), follow=True), reverse('student_dashboard'))
        self.assertRedirects(self.client.get(reverse('admin_dashboard'), follow=True), reverse('student_dashboard'))

    def test_class_incharge_student_crud_and_marks(self):
        self.client.post(reverse('staff_login'), {
            'unique_id': 'STF-CSE-001',
            'password': 'staff123',
        })
        res = self.client.get(reverse('class_incharge_home'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'III Year CSE - Sec A')

        # Add student
        add_res = self.client.post(reverse('class_incharge_student_add'), {
            'full_name': 'Vikram Raj',
            'register_number': '2023CSE099',
            'roll_number': '26CSE99',
            'dob': '2005-09-15',
            'phone': '9876543210',
            'email': 'vikram@college.edu',
        })
        self.assertRedirects(add_res, reverse('class_incharge_home'))
        self.assertTrue(Student.objects.filter(register_number='2023CSE099').exists())

        # Recalculate internal marks
        marks_res = self.client.post(reverse('class_incharge_marks'), {
            'action': 'recalculate_all',
        })
        self.assertEqual(marks_res.status_code, 302)

    def test_handling_subject_staff_restrictions_and_duplicate_attendance(self):
        # STF-CSE-002 is NOT a Class Incharge
        self.client.post(reverse('staff_login'), {
            'unique_id': 'STF-CSE-002',
            'password': 'staff123',
        })
        # Blocked from Class Incharge & Admin
        self.assertRedirects(self.client.get(reverse('class_incharge_home')), reverse('staff_dashboard'))
        self.assertRedirects(self.client.get(reverse('staff_list'), follow=True), reverse('staff_dashboard'))

        # Mark attendance for allocated subject
        staff2 = Staff.objects.get(unique_id='STF-CSE-002')
        alloc = SubjectAllocation.objects.filter(staff=staff2).first()
        students = alloc.class_section.students.all()
        post_data = {'date': '2026-12-12'}
        for stu in students:
            post_data[f'status_{stu.id}'] = 'PRESENT'

        res = self.client.post(reverse('mark_attendance', args=[alloc.id]), post_data)
        self.assertRedirects(res, reverse('attendance_records', args=[alloc.id]))
        self.assertEqual(
            Attendance.objects.filter(subject=alloc.subject, date=date(2026, 12, 12)).count(),
            students.count(),
        )

        # Duplicate attendance on same date must be prevented
        dup_res = self.client.post(reverse('mark_attendance', args=[alloc.id]), post_data)
        self.assertEqual(dup_res.status_code, 302)
        self.assertEqual(
            Attendance.objects.filter(subject=alloc.subject, date=date(2026, 12, 12)).count(),
            students.count(),
        )

    def test_admin_login_and_staff_crud(self):
        res = self.client.post(reverse('admin_login'), {
            'email': 'admin@gmail.com',
            'password': 'admin123',
        })
        self.assertRedirects(res, reverse('admin_dashboard'))
        dash = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(dash.status_code, 200)
        self.assertContains(dash, 'CSE')

        dept_id = ClassSection.objects.first().department_id
        self.assertEqual(self.client.get(reverse('department_detail', args=[dept_id])).status_code, 200)
        self.assertEqual(self.client.get(reverse('staff_list')).status_code, 200)
        self.assertEqual(self.client.get(reverse('mark_rules')).status_code, 200)
        self.assertEqual(self.client.get(reverse('react_portal')).status_code, 200)
        self.assertEqual(self.client.get(reverse('admin_user_create')).status_code, 200)
        create_res = self.client.post(reverse('admin_user_create'), {
            'role': 'STUDENT',
            'full_name': 'Arjun K.',
            'email': 'arjun@college.edu',
            'register_number': '2023CSE088',
            'roll_number': '26CSE88',
            'dob': '2005-06-15',
            'class_section': ClassSection.objects.first().id,
        })
        self.assertRedirects(create_res, reverse('admin_dashboard'))
        self.assertTrue(Student.objects.filter(register_number='2023CSE088').exists())

    def test_json_api_endpoints_for_postman(self):
        self.assertEqual(self.client.get('/api/health/').status_code, 200)
        self.assertEqual(self.client.get('/api/departments/').status_code, 200)
        self.assertEqual(self.client.get('/api/staff/').status_code, 200)
        self.assertEqual(self.client.get('/api/students/').status_code, 200)
        self.assertEqual(self.client.get('/api/students/2023CSE001/overview/').status_code, 200)
        self.assertEqual(self.client.get('/api/internal-marks/').status_code, 200)
        self.assertEqual(self.client.get('/api/mark-rules/').status_code, 200)

        # POST, GET, PUT, DELETE on /api/students/
        cls_id = ClassSection.objects.first().id
        post_res = self.client.post(
            '/api/students/',
            data={'register_number': '2023CSE777', 'full_name': 'Postman Test', 'dob': '2005-01-15', 'class_id': cls_id, 'email': 'pm@college.edu'},
            content_type='application/json',
        )
        self.assertEqual(post_res.status_code, 201)
        self.assertEqual(self.client.get('/api/students/2023CSE777/').status_code, 200)
        put_res = self.client.put(
            '/api/students/2023CSE777/',
            data={'full_name': 'Postman Updated', 'phone': '9999999999'},
            content_type='application/json',
        )
        self.assertEqual(put_res.status_code, 200)
        del_res = self.client.delete('/api/students/2023CSE777/')
        self.assertEqual(del_res.status_code, 200)
        self.assertFalse(Student.objects.filter(register_number='2023CSE777').exists())

        # POST, GET, PUT, DELETE on /api/staff/
        dept_id = ClassSection.objects.first().department_id
        stf_post = self.client.post(
            '/api/staff/',
            data={'unique_id': 'STF-PM-01', 'full_name': 'Postman Staff', 'department_id': dept_id, 'email': 'pmstaff@college.edu', 'password': 'pass123'},
            content_type='application/json',
        )
        self.assertEqual(stf_post.status_code, 201)
        self.assertEqual(self.client.get('/api/staff/STF-PM-01/').status_code, 200)
        self.assertEqual(
            self.client.put('/api/staff/STF-PM-01/', data={'designation': 'Professor', 'phone': '9111222333'}, content_type='application/json').status_code,
            200,
        )
        self.assertEqual(self.client.delete('/api/staff/STF-PM-01/').status_code, 200)
        self.assertFalse(Staff.objects.filter(unique_id='STF-PM-01').exists())

        # POST, GET, PUT, DELETE on /api/admins/
        adm_post = self.client.post(
            '/api/admins/',
            data={'email': 'pmadmin@gmail.com', 'full_name': 'Postman Admin', 'password': 'admin123'},
            content_type='application/json',
        )
        self.assertEqual(adm_post.status_code, 201)
        adm_id = adm_post.json()['admin']['id']
        self.assertEqual(self.client.get(f'/api/admins/{adm_id}/').status_code, 200)
        self.assertEqual(
            self.client.put(f'/api/admins/{adm_id}/', data={'full_name': 'Postman Admin Updated'}, content_type='application/json').status_code,
            200,
        )
        self.assertEqual(self.client.delete(f'/api/admins/{adm_id}/').status_code, 200)
        self.assertFalse(User.objects.filter(id=adm_id).exists())

    def test_public_register_and_forgot_password_flow(self):
        # Register new staff user
        reg_res = self.client.post(reverse('register_user'), {
            'role': 'STAFF',
            'full_name': 'Meena R.',
            'email': 'meena@college.edu',
            'unique_id': 'STF-CSE-099',
            'department': ClassSection.objects.first().department_id,
            'password': 'oldpass123',
        })
        self.assertRedirects(reg_res, reverse('staff_login'))
        self.assertTrue(Staff.objects.filter(unique_id='STF-CSE-099').exists())

        # Forgot password -> creates PasswordResetToken in DB
        fp_res = self.client.post(reverse('forgot_password'), {
            'role': 'STAFF',
            'identifier': 'STF-CSE-099',
            'email': 'meena@college.edu',
        })
        token_obj = PasswordResetToken.objects.filter(user__username='STF-CSE-099').first()
        self.assertIsNotNone(token_obj)
        self.assertRedirects(fp_res, reverse('reset_password', args=[token_obj.token]))

        # Reset password -> marks token used and updates password
        rp_res = self.client.post(reverse('reset_password', args=[token_obj.token]), {
            'new_password': 'newpass456',
            'confirm_password': 'newpass456',
        })
        self.assertRedirects(rp_res, reverse('staff_login'))
        token_obj.refresh_from_db()
        self.assertTrue(token_obj.is_used)

        # Login with new password
        login_res = self.client.post(reverse('staff_login'), {
            'unique_id': 'STF-CSE-099',
            'password': 'newpass456',
        })
        self.assertRedirects(login_res, reverse('staff_dashboard'))
