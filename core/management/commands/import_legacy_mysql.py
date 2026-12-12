from django.core.management.base import BaseCommand
from django.db import connection, transaction
from core.models import (
    ClassSection,
    Department,
    Staff,
    Student,
    Subject,
    SubjectAllocation,
    User,
)


class Command(BaseCommand):
    help = 'Import existing data from legacy tables (admins, departments, classes, staff, students, subjects, staff_subjects) into Django core_* tables.'

    @transaction.atomic
    def handle(self, *args, **options):
        with connection.cursor() as cur:
            # 1. Admins
            cur.execute('SELECT id, full_name, email, password_hash FROM admins')
            for _, full_name, email, pw_hash in cur.fetchall():
                u, created = User.objects.get_or_create(
                    email=email,
                    defaults={
                        'username': email,
                        'full_name': full_name,
                        'role': User.Role.ADMIN,
                        'is_staff': True,
                        'is_superuser': True,
                    },
                )
                if created or pw_hash == 'SET_DJANGO_PASSWORD_HASH':
                    u.set_password('admin123')
                    u.save()

            # 2. Departments
            dept_map = {}
            cur.execute('SELECT id, name, code FROM departments')
            for old_id, name, code in cur.fetchall():
                dept, _ = Department.objects.get_or_create(
                    code=code,
                    defaults={'name': name, 'description': f'Department of {name}'},
                )
                dept_map[old_id] = dept

            # 3. Classes
            class_map = {}
            cur.execute('SELECT id, department_id, class_name, academic_year FROM classes')
            for old_id, dept_id, class_name, academic_year in cur.fetchall():
                dept = dept_map[dept_id]
                # Parse section from e.g. 'CSE-A' -> 'A'
                section = class_name.split('-')[-1].strip() if '-' in class_name else class_name.strip()
                cls, _ = ClassSection.objects.get_or_create(
                    department=dept,
                    year=1,
                    section=section,
                    defaults={'academic_year': academic_year or '2026-2027'},
                )
                class_map[old_id] = cls

            # 4. Staff
            staff_map = {}
            cur.execute('SELECT id, unique_id, full_name, email, department_id, password_hash, is_active FROM staff')
            for idx, (old_id, uid, full_name, email, dept_id, pw_hash, is_active) in enumerate(cur.fetchall()):
                dept = dept_map[dept_id]
                u, created = User.objects.get_or_create(
                    username=uid,
                    defaults={
                        'full_name': full_name,
                        'email': email or '',
                        'role': User.Role.STAFF,
                        'is_active': bool(is_active),
                    },
                )
                if created:
                    u.set_password('staff123' if pw_hash == 'SET_DJANGO_PASSWORD_HASH' else pw_hash)
                    u.save()
                stf, _ = Staff.objects.get_or_create(
                    unique_id=uid,
                    defaults={
                        'user': u,
                        'department': dept,
                        'designation': 'Assistant Professor',
                        'is_class_incharge_authorized': True,
                    },
                )
                staff_map[old_id] = stf

            # 5. Subjects
            subj_map = {}
            cur.execute('SELECT id, department_id, subject_code, subject_name FROM subjects')
            for old_id, dept_id, code, name in cur.fetchall():
                dept = dept_map[dept_id]
                subj, _ = Subject.objects.get_or_create(
                    code=code,
                    defaults={
                        'name': name,
                        'department': dept,
                        'year': 1,
                        'max_internal_marks': 25,
                    },
                )
                subj_map[old_id] = subj

            # 6. Staff-Subject Allocations
            cur.execute('SELECT staff_id, subject_id, class_id FROM staff_subjects')
            for stf_id, subj_id, cls_id in cur.fetchall():
                stf = staff_map.get(stf_id)
                subj = subj_map.get(subj_id)
                cls = class_map.get(cls_id)
                if stf and subj and cls:
                    SubjectAllocation.objects.get_or_create(
                        subject=subj,
                        class_section=cls,
                        defaults={'staff': stf},
                    )

            # 7. Students
            cur.execute('SELECT register_number, full_name, date_of_birth, class_id, email FROM students')
            imported_students = 0
            for reg_no, full_name, dob, cls_id, email in cur.fetchall():
                cls = class_map.get(cls_id)
                if not cls:
                    continue
                u, created = User.objects.get_or_create(
                    username=reg_no,
                    defaults={
                        'full_name': full_name,
                        'email': email or '',
                        'role': User.Role.STUDENT,
                    },
                )
                if created:
                    u.set_password(dob.strftime('%Y-%m-%d'))
                    u.save()
                _, s_created = Student.objects.get_or_create(
                    register_number=reg_no,
                    defaults={
                        'user': u,
                        'roll_number': reg_no,
                        'dob': dob,
                        'class_section': cls,
                        'email': email or '',
                    },
                )
                if s_created:
                    imported_students += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Imported {len(dept_map)} depts, {len(class_map)} classes, {len(staff_map)} staff, '
                f'{len(subj_map)} subjects, and {imported_students} new students into Django tables.'
            )
        )
