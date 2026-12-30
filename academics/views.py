import csv
from django.contrib.auth import authenticate
from django.core import signing
from django.db import transaction
from django.db.models import Avg, Count
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import User, College, Major, Student, Teacher, Course, OpenCourse, Enrollment, AuditLog
from .permissions import IsAdmin, IsStudent, IsTeacher
from .serializers import UserSerializer, CollegeSerializer, MajorSerializer, StudentSerializer, TeacherSerializer, CourseSerializer, OpenCourseSerializer, EnrollmentSerializer, AuditLogSerializer

def log(request, action, detail=''):
    AuditLog.objects.create(user=request.user if request.user.is_authenticated else None, action=action, detail=str(detail)[:255])

def scoped_offerings(queryset, request):
    for key, field in [('course', 'course_id'), ('teacher', 'teacher_id'), ('semester', 'semester'), ('course_time', 'course_time')]:
        if request.query_params.get(key): queryset = queryset.filter(**{field: request.query_params[key]})
    return queryset

class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    def post(self, request):
        username = request.data.get('username', '').strip()
        user = authenticate(request, username=username, password=request.data.get('password', ''))
        if not user or not user.is_active: return Response({'detail': '账号或密码错误'}, status=400)
        token = signing.dumps({'uid': user.pk}, salt='course-manager-auth')
        log(request, '登录', username)
        return Response({'token': token, 'user': UserSerializer(user).data})

class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    def post(self, request):
        d = request.data
        required = ['username', 'password', 'student_no', 'college']
        if any(not d.get(k) for k in required): return Response({'detail': '请填写账号、密码、学号和院系'}, status=400)
        if User.objects.filter(username=d['username']).exists(): return Response({'detail': '账号已存在'}, status=400)
        with transaction.atomic():
            major_value = d.get('major') or None
            major = None
            if major_value:
                major = Major.objects.filter(pk=major_value, college_id=d['college']).first() if str(major_value).isdigit() else Major.objects.filter(name=major_value.strip(), college_id=d['college']).first()
                if not major: return Response({'detail': '请选择该院系已维护的专业'}, status=400)
            user = User.objects.create_user(username=d['username'], password=d['password'], role='student', first_name=d.get('name', ''), email=d.get('email', ''))
            Student.objects.create(user=user, student_no=d['student_no'], college_id=d['college'], major=major, class_name=d.get('class_name', ''))
        return Response({'detail': '注册成功'}, status=201)

class PublicCollegesView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    def get(self, request): return Response(CollegeSerializer(College.objects.all(), many=True).data)

class PublicMajorsView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    def get(self, request):
        qs = Major.objects.select_related('college')
        if request.query_params.get('college'): qs = qs.filter(college_id=request.query_params['college'])
        return Response(MajorSerializer(qs, many=True).data)

class MeView(APIView):
    def get(self, request):
        profile = None
        if request.user.role == 'student': profile = StudentSerializer(getattr(request.user, 'student_profile', None)).data if hasattr(request.user, 'student_profile') else None
        if request.user.role == 'teacher': profile = TeacherSerializer(getattr(request.user, 'teacher_profile', None)).data if hasattr(request.user, 'teacher_profile') else None
        return Response({'user': UserSerializer(request.user).data, 'profile': profile})
    def patch(self, request):
        for field in ('first_name', 'last_name', 'email', 'phone'):
            if field in request.data: setattr(request.user, field, request.data[field])
        request.user.save(); return Response(UserSerializer(request.user).data)

class PasswordView(APIView):
    def post(self, request):
        old, new = request.data.get('password'), request.data.get('password_new')
        if not old or not new or len(new) < 8: return Response({'detail': '请输入原密码和至少 8 位的新密码'}, status=400)
        if not request.user.check_password(old): return Response({'detail': '原密码不正确'}, status=400)
        request.user.set_password(new); request.user.save(); log(request, '修改密码')
        return Response({'detail': '密码已更新'})

class AdminCollectionView(APIView):
    permission_classes = [IsAdmin]
    models = {'colleges': (College, CollegeSerializer), 'majors': (Major, MajorSerializer), 'students': (Student, StudentSerializer), 'teachers': (Teacher, TeacherSerializer), 'courses': (Course, CourseSerializer), 'offerings': (OpenCourse, OpenCourseSerializer), 'users': (User, UserSerializer)}
    def config(self, request):
        key = request.parser_context['kwargs']['resource']
        if key not in self.models: return None
        model, serializer = self.models[key]
        qs = model.objects.all()
        search = request.query_params.get('search', '')
        if key == 'colleges' and search: qs = qs.filter(name__icontains=search)
        elif key == 'majors' and search: qs = qs.filter(name__icontains=search) | qs.filter(code__icontains=search)
        elif key == 'students' and search: qs = qs.filter(student_no__icontains=search) | qs.filter(user__first_name__icontains=search) | qs.filter(major__name__icontains=search)
        elif key == 'teachers' and search: qs = qs.filter(teacher_no__icontains=search) | qs.filter(user__first_name__icontains=search)
        elif key == 'courses' and search: qs = qs.filter(name__icontains=search) | qs.filter(code__icontains=search)
        elif key == 'users' and search: qs = qs.filter(username__icontains=search) | qs.filter(first_name__icontains=search)
        return key, model, serializer, qs
    def get(self, request, resource):
        c = self.config(request)
        if not c: return Response({'detail': '未知资源'}, status=404)
        key, model, serializer, qs = c
        if key == 'offerings': qs = qs.annotate(enrollment_count=Count('enrollments'))
        return Response(serializer(qs, many=True).data)
    @transaction.atomic
    def post(self, request, resource):
        c = self.config(request)
        if not c: return Response({'detail': '未知资源'}, status=404)
        key, model, serializer, qs = c; data = request.data.copy()
        password = data.pop('password', 'ChangeMe123!')
        if key == 'students' and data.get('major'):
            major_value = str(data['major'])
            major = Major.objects.filter(pk=major_value, college_id=data.get('college')).first() if major_value.isdigit() else Major.objects.filter(name=major_value.strip(), college_id=data.get('college')).first()
            if not major: return Response({'major': '请选择该院系已维护的专业'}, status=400)
            data['major'] = major.pk
        if key in ('students', 'teachers'):
            username = data.pop('username', '') or (data.get('student_no') if key == 'students' else data.get('teacher_no'))
            name = data.pop('name', '')
            user = User.objects.create_user(username=username, password=password, role='student' if key == 'students' else 'teacher', first_name=name, email=data.pop('email', ''))
            data['user'] = user.pk
        if key == 'users':
            obj = User.objects.create_user(password=password, **data)
            log(request, '创建用户', obj.username)
            return Response(UserSerializer(obj).data, status=201)
        ser = serializer(data=data); ser.is_valid(raise_exception=True); obj = ser.save(); log(request, f'创建{resource}', obj.pk)
        return Response(serializer(obj).data, status=201)

class AdminDetailView(APIView):
    permission_classes = [IsAdmin]
    map = {'colleges': (College, CollegeSerializer), 'majors': (Major, MajorSerializer), 'students': (Student, StudentSerializer), 'teachers': (Teacher, TeacherSerializer), 'courses': (Course, CourseSerializer), 'offerings': (OpenCourse, OpenCourseSerializer), 'users': (User, UserSerializer)}
    def get_object(self, request, resource, pk):
        if resource not in self.map: return None
        return get_object_or_404(self.map[resource][0], pk=pk)
    def put(self, request, resource, pk): return self.patch(request, resource, pk)
    def patch(self, request, resource, pk):
        obj = self.get_object(request, resource, pk)
        if obj is None: return Response({'detail': '未知资源'}, status=404)
        ser = self.map[resource][1](obj, data=request.data, partial=True); ser.is_valid(raise_exception=True); obj = ser.save(); log(request, f'更新{resource}', pk); return Response(self.map[resource][1](obj).data)
    def delete(self, request, resource, pk):
        obj = self.get_object(request, resource, pk)
        if obj is None: return Response({'detail': '未知资源'}, status=404)
        log(request, f'删除{resource}', pk)
        obj.delete(); return Response(status=204)

class StudentOpenView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        qs = scoped_offerings(OpenCourse.objects.select_related('course', 'teacher__user').annotate(enrollment_count=Count('enrollments')), request)
        if request.user.role == 'teacher': qs = qs.filter(teacher__user=request.user)
        elif request.user.role not in ('student', 'admin'): return Response({'detail': '无权访问'}, status=403)
        search = request.query_params.get('search', '')
        if search: qs = qs.filter(course__name__icontains=search) | qs.filter(course__code__icontains=search) | qs.filter(teacher__user__first_name__icontains=search)
        return Response(OpenCourseSerializer(qs, many=True).data)

class EnrollmentView(APIView):
    def get_queryset(self, request):
        qs = Enrollment.objects.select_related('student__user', 'offering__course', 'offering__teacher__user')
        if request.user.role == 'student': qs = qs.filter(student__user=request.user)
        elif request.user.role == 'teacher': qs = qs.filter(offering__teacher__user=request.user)
        elif request.user.role != 'admin': return qs.none()
        for key, field in [('open', 'offering_id'), ('offering', 'offering_id'), ('student', 'student_id'), ('course', 'offering__course_id'), ('teacher', 'offering__teacher_id'), ('semester', 'offering__semester')]:
            value = request.query_params.get(key)
            if value: qs = qs.filter(**{field: value})
        return qs
    def get(self, request): return Response(EnrollmentSerializer(self.get_queryset(request), many=True).data)
    def post(self, request):
        if request.user.role != 'student': return Response({'detail': '仅学生可以选课'}, status=403)
        offering = get_object_or_404(OpenCourse, pk=request.data.get('open') or request.data.get('offering'))
        student = get_object_or_404(Student, user=request.user)
        if Enrollment.objects.filter(student=student, offering=offering).exists(): return Response({'detail': '你已选择这门课程'}, status=400)
        if offering.enrollments.count() >= offering.capacity: return Response({'detail': '课程名额已满'}, status=400)
        enrollment = Enrollment.objects.create(student=student, offering=offering); log(request, '学生选课', offering.course.name)
        return Response(EnrollmentSerializer(enrollment).data, status=201)
    def delete(self, request, pk=None):
        enrollment = get_object_or_404(self.get_queryset(request), pk=pk or request.query_params.get('id'))
        if request.user.role == 'student' and enrollment.score is not None: return Response({'detail': '成绩已录入，不能退选'}, status=400)
        enrollment.delete(); log(request, '退选课程', enrollment.offering.course.name); return Response(status=204)

class ScoreView(APIView):
    permission_classes = [IsTeacher]
    def patch(self, request, pk):
        enrollment = get_object_or_404(Enrollment, pk=pk, offering__teacher__user=request.user)
        try: score = float(request.data.get('score'))
        except (TypeError, ValueError): return Response({'detail': '成绩必须为 0 到 100 的数字'}, status=400)
        if not 0 <= score <= 100: return Response({'detail': '成绩必须在 0 到 100 之间'}, status=400)
        enrollment.score = score; enrollment.save(update_fields=['score']); log(request, '录入成绩', f'{enrollment.student.student_no}:{score}')
        return Response(EnrollmentSerializer(enrollment).data)

class StudentLookupView(APIView):
    permission_classes = [IsTeacher]
    def get(self, request):
        return Response(StudentSerializer(Student.objects.filter(student_no=request.query_params.get('student_id', request.query_params.get('student_no', ''))), many=True).data)

class AnalysisView(APIView):
    def get(self, request):
        qs = Enrollment.objects.select_related('offering__course', 'offering__teacher__user', 'student')
        if request.user.role == 'student': qs = qs.filter(student__user=request.user)
        elif request.user.role == 'teacher': qs = qs.filter(offering__teacher__user=request.user)
        elif request.user.role != 'admin': return Response({'detail': '无权访问'}, status=403)
        semester = qs.values('offering__semester').annotate(average=Avg('score'), total=Count('id')).order_by('offering__semester')
        courses = qs.values('offering__course__name').annotate(count=Count('id'), average=Avg('score')).order_by('-count')
        return Response({'semester': list(semester), 'courses': list(courses), 'enrollments': EnrollmentSerializer(qs, many=True).data})

class ExportView(APIView):
    def get(self, request):
        qs = EnrollmentView().get_queryset(request).filter(score__isnull=False)
        response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
        response['Content-Disposition'] = 'attachment; filename="course-scores.csv"'
        writer = csv.writer(response); writer.writerow(['学号', '学生', '课程编号', '课程', '学期', '教师', '成绩'])
        for row in qs: writer.writerow([row.student.student_no, row.student.user.get_full_name() or row.student.user.username, row.offering.course.code, row.offering.course.name, row.offering.semester, row.offering.teacher.user.get_full_name() or row.offering.teacher.user.username, row.score])
        return response

class DashboardView(APIView):
    def get(self, request):
        if request.user.role == 'admin':
            return Response({'students': Student.objects.count(), 'teachers': Teacher.objects.count(), 'courses': Course.objects.count(), 'offerings': OpenCourse.objects.count(), 'enrollments': Enrollment.objects.count(), 'average': Enrollment.objects.aggregate(v=Avg('score'))['v']})
        if request.user.role == 'teacher':
            qs = Enrollment.objects.filter(offering__teacher__user=request.user)
            return Response({'courses': OpenCourse.objects.filter(teacher__user=request.user).count(), 'students': qs.values('student').distinct().count(), 'enrollments': qs.count(), 'average': qs.aggregate(v=Avg('score'))['v']})
        qs = Enrollment.objects.filter(student__user=request.user)
        return Response({'courses': qs.count(), 'graded': qs.filter(score__isnull=False).count(), 'average': qs.aggregate(v=Avg('score'))['v']})

class LogsView(APIView):
    permission_classes = [IsAdmin]
    def get(self, request): return Response(AuditLogSerializer(AuditLog.objects.select_related('user')[:200], many=True).data)
