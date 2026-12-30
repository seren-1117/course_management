from rest_framework import serializers
from .models import User, College, Major, Student, Teacher, Course, OpenCourse, Enrollment, AuditLog

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'email', 'phone', 'role', 'is_active']

class CollegeSerializer(serializers.ModelSerializer):
    class Meta: model = College; fields = '__all__'

class MajorSerializer(serializers.ModelSerializer):
    college_name = serializers.CharField(source='college.name', read_only=True)
    class Meta: model = Major; fields = ['id', 'college', 'college_name', 'name', 'code', 'description']

class StudentSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source='user.get_full_name', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)
    college_name = serializers.CharField(source='college.name', read_only=True)
    major_name = serializers.CharField(source='major.name', read_only=True, allow_null=True)
    class Meta: model = Student; fields = ['id', 'user', 'student_no', 'college', 'college_name', 'major', 'major_name', 'class_name', 'name', 'username']
    def validate(self, attrs):
        college = attrs.get('college', getattr(self.instance, 'college', None))
        major = attrs.get('major', getattr(self.instance, 'major', None))
        if major and college and major.college_id != college.id:
            raise serializers.ValidationError({'major': '所选专业不属于该院系'})
        return attrs

class TeacherSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source='user.get_full_name', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)
    college_name = serializers.CharField(source='college.name', read_only=True)
    class Meta: model = Teacher; fields = ['id', 'user', 'teacher_no', 'college', 'college_name', 'title', 'name', 'username']

class CourseSerializer(serializers.ModelSerializer):
    college_name = serializers.CharField(source='college.name', read_only=True)
    class Meta: model = Course; fields = '__all__'

class OpenCourseSerializer(serializers.ModelSerializer):
    course_name = serializers.CharField(source='course.name', read_only=True)
    course_code = serializers.CharField(source='course.code', read_only=True)
    teacher_name = serializers.SerializerMethodField()
    enrollment_count = serializers.IntegerField(read_only=True)
    class Meta: model = OpenCourse; fields = ['id', 'course', 'course_name', 'course_code', 'teacher', 'teacher_name', 'semester', 'course_time', 'location', 'capacity', 'enrollment_count']
    def get_teacher_name(self, obj): return obj.teacher.user.get_full_name() or obj.teacher.user.username

class EnrollmentSerializer(serializers.ModelSerializer):
    student_name = serializers.SerializerMethodField()
    student_no = serializers.CharField(source='student.student_no', read_only=True)
    course_name = serializers.CharField(source='offering.course.name', read_only=True)
    course_code = serializers.CharField(source='offering.course.code', read_only=True)
    semester = serializers.CharField(source='offering.semester', read_only=True)
    teacher_name = serializers.SerializerMethodField()
    class Meta: model = Enrollment; fields = ['id', 'student', 'student_name', 'student_no', 'offering', 'course_name', 'course_code', 'semester', 'teacher_name', 'score', 'created_at']
    def get_student_name(self, obj): return obj.student.user.get_full_name() or obj.student.user.username
    def get_teacher_name(self, obj): return obj.offering.teacher.user.get_full_name() or obj.offering.teacher.user.username

class AuditLogSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    class Meta: model = AuditLog; fields = ['id', 'username', 'action', 'detail', 'created_at']
