from django.urls import path
from .views import LoginView, RegisterView, PublicCollegesView, PublicMajorsView, MeView, PasswordView, AdminCollectionView, AdminDetailView, StudentOpenView, EnrollmentView, ScoreView, StudentLookupView, AnalysisView, ExportView, DashboardView, LogsView

urlpatterns = [
    path('auth/login/', LoginView.as_view()), path('auth/register/', RegisterView.as_view()), path('public/colleges/', PublicCollegesView.as_view()), path('public/majors/', PublicMajorsView.as_view()), path('auth/me/', MeView.as_view()), path('auth/password/', PasswordView.as_view()),
    path('dashboard/', DashboardView.as_view()), path('analysis/', AnalysisView.as_view()), path('analysis/export/', ExportView.as_view()),
    path('student/open/search/', StudentOpenView.as_view()), path('student/score/search/', EnrollmentView.as_view()), path('student/score/create/', EnrollmentView.as_view()), path('student/score/delete/<int:pk>/', EnrollmentView.as_view()),
    path('teacher/score/search/', EnrollmentView.as_view()), path('teacher/score/edit/<int:pk>/', ScoreView.as_view()), path('teacher/student/info/', StudentLookupView.as_view()), path('teacher/open/search/', StudentOpenView.as_view()),
    path('admin/logs/', LogsView.as_view()), path('admin/<str:resource>/', AdminCollectionView.as_view()), path('admin/<str:resource>/<int:pk>/', AdminDetailView.as_view()),
]
