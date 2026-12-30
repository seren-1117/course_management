from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    ROLE_CHOICES = [('admin', '管理员'), ('teacher', '教师'), ('student', '学生')]
    role = models.CharField(max_length=12, choices=ROLE_CHOICES, default='student', db_index=True)
    phone = models.CharField(max_length=30, blank=True)
    def __str__(self): return self.username

class College(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=30, unique=True)
    description = models.CharField(max_length=255, blank=True)
    def __str__(self): return self.name

class Major(models.Model):
    college = models.ForeignKey(College, on_delete=models.CASCADE, related_name='majors')
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=30, blank=True)
    description = models.CharField(max_length=255, blank=True)
    class Meta:
        ordering = ['college__name', 'name']
        constraints = [models.UniqueConstraint(fields=['college', 'name'], name='unique_major_per_college')]
    def __str__(self): return f'{self.college.name} · {self.name}'

class Student(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    student_no = models.CharField(max_length=30, unique=True)
    college = models.ForeignKey(College, on_delete=models.PROTECT, related_name='students')
    major = models.ForeignKey(Major, on_delete=models.SET_NULL, related_name='students', blank=True, null=True)
    class_name = models.CharField(max_length=100, blank=True)
    def __str__(self): return f'{self.student_no} {self.user.get_full_name() or self.user.username}'

class Teacher(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='teacher_profile')
    teacher_no = models.CharField(max_length=30, unique=True)
    college = models.ForeignKey(College, on_delete=models.PROTECT, related_name='teachers')
    title = models.CharField(max_length=100, blank=True)
    def __str__(self): return f'{self.teacher_no} {self.user.get_full_name() or self.user.username}'

class Course(models.Model):
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=150)
    college = models.ForeignKey(College, on_delete=models.PROTECT, related_name='courses')
    credits = models.DecimalField(max_digits=4, decimal_places=1, default=2)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='courses/', blank=True, null=True)
    syllabus = models.FileField(upload_to='syllabus/', blank=True, null=True)
    def __str__(self): return self.name

class OpenCourse(models.Model):
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name='offerings')
    teacher = models.ForeignKey(Teacher, on_delete=models.PROTECT, related_name='offerings')
    semester = models.CharField(max_length=30, db_index=True)
    course_time = models.CharField(max_length=120, blank=True)
    location = models.CharField(max_length=120, blank=True)
    capacity = models.PositiveIntegerField(default=60)
    def __str__(self): return f'{self.course.name} {self.semester}'

class Enrollment(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='enrollments')
    offering = models.ForeignKey(OpenCourse, on_delete=models.CASCADE, related_name='enrollments')
    score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['student', 'offering'], name='unique_student_offering')]
    def __str__(self): return f'{self.student} - {self.offering}'

class AuditLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='audit_logs')
    action = models.CharField(max_length=80)
    detail = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ['-created_at']
