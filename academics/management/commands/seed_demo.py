from django.core.management.base import BaseCommand
from academics.models import User, College, Major, Student, Teacher, Course, OpenCourse, Enrollment

class Command(BaseCommand):
    help = 'Create demo users and sample course data for local development.'
    def handle(self, *args, **options):
        college, _ = College.objects.get_or_create(code='CS', defaults={'name': '计算机科学与技术学院', 'description': '示例院系'})
        users = {}
        for username, name, role in [('admin', '系统管理员', 'admin'), ('teacher1', '林老师', 'teacher'), ('student1', '陈同学', 'student')]:
            user, created = User.objects.get_or_create(username=username, defaults={'first_name': name, 'role': role, 'email': username + '@example.edu'})
            if created: user.set_password('Demo12345!'); user.save()
            users[username] = user
        teacher, _ = Teacher.objects.get_or_create(user=users['teacher1'], defaults={'teacher_no': 'T2026001', 'college': college, 'title': '讲师'})
        major, _ = Major.objects.get_or_create(college=college, name='计算机科学与技术', defaults={'code': 'CS'})
        student, _ = Student.objects.get_or_create(user=users['student1'], defaults={'student_no': '2026001001', 'college': college, 'major': major, 'class_name': '计算机 2601 班'})
        examples = [('CS101', 'Python 程序设计', '2026-2027-1'), ('CS205', 'Web 应用开发', '2026-2027-1'), ('CS301', '数据结构与算法', '2026-2027-2')]
        for code, name, semester in examples:
            course, _ = Course.objects.get_or_create(code=code, defaults={'name': name, 'college': college, 'credits': 3, 'description': f'{name}课程教学与实践。'})
            offering, _ = OpenCourse.objects.get_or_create(course=course, teacher=teacher, semester=semester, defaults={'course_time': '周二 3-4 节', 'location': '教 1-201', 'capacity': 60})
            if code == 'CS101': Enrollment.objects.get_or_create(student=student, offering=offering, defaults={'score': 92})
        self.stdout.write(self.style.SUCCESS('演示数据已就绪。登录账号：admin / teacher1 / student1，初始密码均为 Demo12345!'))
