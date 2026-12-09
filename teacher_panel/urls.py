from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.teacher_login, name='teacher_login'),
    path('logout/', views.teacher_logout, name='teacher_logout'),
    path('dashboard/', views.teacher_dashboard, name='teacher_dashboard'),
    path('exam/new/', views.create_exam, name='create_exam'),
    path('exam/<int:exam_id>/edit/', views.question_editor, name='question_editor'),
    path('exam/<int:exam_id>/toggle/', views.toggle_publish, name='toggle_publish'),
    path('question/<int:question_id>/edit/', views.edit_question, name='edit_question'),
    path('question/<int:question_id>/delete/', views.delete_question, name='delete_question'),
    path('result/<int:result_id>/grade/', views.grade_submission, name='grade_submission'),
    path('exam/<int:exam_id>/settings/', views.edit_exam_settings, name='edit_exam_settings'),
    path('analytics/', views.analytics_hub, name='analytics_hub'),
    path('analytics/<int:exam_id>/', views.exam_roster, name='exam_roster'),
]