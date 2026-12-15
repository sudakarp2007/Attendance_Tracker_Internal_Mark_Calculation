from datetime import date, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from core.models import (
    Attendance,
    ClassSection,
    CollegeAdmin,
    Department,
    InternalMarkRule,
    Staff,
    Student,
    Subject,
    SubjectAllocation,
    User,
)
from core.services import recalculate_class_internal_marks


class Command(BaseCommand):
    help = 'Seed sample college data (Admin, Departments, Staff, Students, Subjects, Attendance, Rules).'

    def handle(self, *args, **options):
        # 1. College Admin
        admin_user, created = User.objects.get_or_create(
            email='admin@gmail.com',
            defaults={
                'username': 'admin@gmail.com',
                'full_name': 'College Principal / Admin',
                'role': User.Role.ADMIN,
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()
        CollegeAdmin.objects.get_or_create(
            user=admin_user,
            defaults={'email': admin_user.email, 'full_name': admin_user.full_name},
        )

        # 2. Departments
        cse, _ = Department.objects.get_or_create(
            code='CSE',
            defaults={'name': 'Computer Science & Engineering', 'description': 'Department of CSE'},
        )
        ece, _ = Department.objects.get_or_create(
            code='ECE',
            defaults={'name': 'Electronics & Communication Engineering', 'description': 'Department of ECE'},
        )
        it_dept, _ = Department.objects.get_or_create(
            code='IT',
            defaults={'name': 'Information Technology', 'description': 'Department of IT'},
        )

        # 3. Staff
        staff1_user, s1_new = User.objects.get_or_create(
            username='STF-CSE-001',
            defaults={'full_name': 'Dr. Sarah Jenkins', 'email': 'sarah@college.edu', 'role': User.Role.STAFF},
        )
        if s1_new:
            staff1_user.set_password('staff123')
            staff1_user.save()
        staff1, _ = Staff.objects.get_or_create(
            unique_id='STF-CSE-001',
            defaults={
                'user': staff1_user,
                'department': cse,
                'designation': 'Associate Professor',
                'is_class_incharge_authorized': True,
            },
        )

        staff2_user, s2_new = User.objects.get_or_create(
            username='STF-CSE-002',
            defaults={'full_name': 'Prof. Rajesh Kumar', 'email': 'rajesh@college.edu', 'role': User.Role.STAFF},
        )
        if s2_new:
            staff2_user.set_password('staff123')
            staff2_user.save()
        staff2, _ = Staff.objects.get_or_create(
            unique_id='STF-CSE-002',
            defaults={
                'user': staff2_user,
                'department': cse,
                'designation': 'Assistant Professor',
                'is_class_incharge_authorized': False,
            },
        )

        # 4. Classes
        cse_3a, _ = ClassSection.objects.get_or_create(
            department=cse,
            year=3,
            section='A',
            defaults={'academic_year': '2025-2026', 'class_incharge': staff1},
        )
        ClassSection.objects.get_or_create(
            department=ece,
            year=2,
            section='A',
            defaults={'academic_year': '2025-2026'},
        )
        ClassSection.objects.get_or_create(
            department=it_dept,
            year=3,
            section='A',
            defaults={'academic_year': '2025-2026'},
        )

        # 5. Subjects & Allocations
        s_algo, _ = Subject.objects.get_or_create(
            code='CS3401',
            defaults={'name': 'Algorithms', 'department': cse, 'year': 3, 'max_internal_marks': 25},
        )
        s_dbms, _ = Subject.objects.get_or_create(
            code='CS3492',
            defaults={'name': 'Database Management Systems', 'department': cse, 'year': 3, 'max_internal_marks': 25},
        )
        s_os, _ = Subject.objects.get_or_create(
            code='CS3451',
            defaults={'name': 'Operating Systems', 'department': cse, 'year': 3, 'max_internal_marks': 25},
        )

        SubjectAllocation.objects.get_or_create(subject=s_algo, class_section=cse_3a, defaults={'staff': staff1})
        SubjectAllocation.objects.get_or_create(subject=s_dbms, class_section=cse_3a, defaults={'staff': staff2})
        SubjectAllocation.objects.get_or_create(subject=s_os, class_section=cse_3a, defaults={'staff': staff2})

        # 6. Students
        sample_students = [
            ('2023CSE001', '26CSE01', 'Karthik S.', date(2005, 5, 14), 'karthik.2023cse001@college.edu', '9876543201'),
            ('2023CSE002', '26CSE02', 'Priya Nair', date(2005, 8, 22), 'priya.2023cse002@college.edu', '9876543202'),
            ('2023CSE003', '26CSE03', 'Rahul Sharma', date(2005, 2, 10), 'rahul.2023cse003@college.edu', '9876543203'),
            ('2023CSE004', '26CSE04', 'Sneha Krishnan', date(2005, 11, 3), 'sneha.2023cse004@college.edu', '9876543204'),
        ]
        student_objs = []
        for reg, roll, name, dob, email, phone in sample_students:
            u, u_new = User.objects.get_or_create(
                username=reg,
                defaults={'full_name': name, 'email': email, 'role': User.Role.STUDENT},
            )
            if u_new:
                u.set_password(dob.strftime('%Y-%m-%d'))
                u.save()
            stu, _ = Student.objects.get_or_create(
                register_number=reg,
                defaults={
                    'user': u,
                    'roll_number': roll,
                    'dob': dob,
                    'class_section': cse_3a,
                    'email': email,
                    'phone': phone,
                },
            )
            student_objs.append(stu)

        # 7. Internal Mark Rules
        default_rules = [
            ('90% - 100% (Excellent)', Decimal('90.00'), Decimal('100.00'), Decimal('25.00')),
            ('80% - 89.99% (Very Good)', Decimal('80.00'), Decimal('89.99'), Decimal('22.00')),
            ('75% - 79.99% (Eligible)', Decimal('75.00'), Decimal('79.99'), Decimal('18.00')),
            ('65% - 74.99% (Condonation)', Decimal('65.00'), Decimal('74.99'), Decimal('14.00')),
            ('Below 65%', Decimal('0.00'), Decimal('64.99'), Decimal('8.00')),
        ]
        for name, mn, mx, mk in default_rules:
            InternalMarkRule.objects.get_or_create(
                name=name,
                defaults={'min_percentage': mn, 'max_percentage': mx, 'marks_awarded': mk, 'is_active': True},
            )

        # 8. Sample Attendance across 3 months
        sample_dates = [
            date(2026, 10, 5), date(2026, 10, 12), date(2026, 10, 19),
            date(2026, 11, 4), date(2026, 11, 11), date(2026, 11, 18),
            date(2026, 12, 2), date(2026, 12, 9),
        ]
        for idx, stu in enumerate(student_objs):
            for d_idx, d in enumerate(sample_dates):
                for subj, marker in [(s_algo, staff1), (s_dbms, staff2), (s_os, staff2)]:
                    is_absent = (idx == 2 and d_idx % 3 == 0) or (idx == 3 and d_idx % 2 == 0)
                    Attendance.objects.get_or_create(
                        student=stu,
                        subject=subj,
                        date=d,
                        defaults={
                            'class_section': cse_3a,
                            'status': Attendance.Status.ABSENT if is_absent else Attendance.Status.PRESENT,
                            'marked_by': marker,
                        },
                    )

        recalculate_class_internal_marks(cse_3a, updated_by=staff1)
        self.stdout.write(self.style.SUCCESS('Seeded sample college data successfully!'))
