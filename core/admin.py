from django.contrib import admin
from .models import Student, Parent, Exam, Question, Result, StudentAnswer

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'roll_number', 'grade', 'is_active')
    search_fields = ('full_name', 'roll_number')

@admin.register(Parent)
class ParentAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'phone', 'email')

@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ('title', 'grade', 'duration_minutes', 'is_published')
    list_filter = ('grade', 'is_published')

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('exam', 'type', 'max_marks')
    list_filter = ('type', 'exam')

@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = ('student', 'exam', 'score', 'status', 'is_flagged_for_cheating')
    list_filter = ('status', 'is_flagged_for_cheating')

@admin.register(StudentAnswer)
class StudentAnswerAdmin(admin.ModelAdmin):
    list_display = ('result', 'question', 'awarded_marks', 'needs_manual_grading')