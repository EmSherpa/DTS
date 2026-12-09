from django.db import models
from django.contrib.auth.models import User
import random
import string

class Student(models.Model):
    full_name = models.CharField(max_length=255)
    roll_number = models.CharField(max_length=50)
    grade = models.CharField(max_length=50)
    is_active = models.BooleanField(default=True)

    pin = models.CharField(max_length=4, default='1234', help_text="4-Digit Secure Login PIN")

    def __str__(self):
        return f"{self.full_name} ({self.roll_number})"

class Parent(models.Model):
    full_name = models.CharField(max_length=255)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=20)
    # A parent can have multiple kids, and a kid could theoretically have multiple parent accounts
    students = models.ManyToManyField(Student, related_name='parents')

    def __str__(self):
        return self.full_name

class Exam(models.Model):
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='exams', null=True) 
    subject = models.CharField(max_length=100, default='General')
    access_code = models.CharField(max_length=10, unique=True, blank=True)

    title = models.CharField(max_length=255)
    grade = models.CharField(max_length=50)
    total_marks = models.IntegerField(default=0) # We will ignore this old, static field
    is_published = models.BooleanField(default=False)
    duration_minutes = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def actual_total_marks(self):
        return sum(q.max_marks for q in self.questions.all())
    
    def save(self, *args, **kwargs):
        if not self.access_code:
            self.access_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        super().save(*args, **kwargs)
   
    def __str__(self):
        return f"{self.subject}: {self.title} - Grade {self.grade}"

class Question(models.Model):
    QUESTION_TYPES = (
        ('MCQ', 'Multiple Choice'),
        ('FIB', 'Fill in the Blank'),
        ('TF', 'True/False'),
        ('SA', 'Short Answer'),
        ('LA', 'Long Answer'),
    )

    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='questions')
    type = models.CharField(max_length=3, choices=QUESTION_TYPES)
    text = models.TextField()
    max_marks = models.IntegerField()
    
    # We use JSONField to store options like {"A": "Cat", "B": "Dog"} for MCQs.
    # It remains empty for written answers.
    options = models.JSONField(blank=True, null=True) 
    correct_answer = models.TextField(blank=True, null=True) 

    def __str__(self):
        return f"{self.get_type_display()} - {self.exam.title}"

class Result(models.Model):
    STATUS_CHOICES = (
        ('Pending', 'Pending Manual Grading'),
        ('Graded', 'Fully Graded'),
    )

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='results')
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='results')
    score = models.FloatField(default=0.0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    is_flagged_for_cheating = models.BooleanField(default=False)
    date_taken = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.full_name} - {self.exam.title} ({self.score})"

class StudentAnswer(models.Model):
    result = models.ForeignKey(Result, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    text = models.TextField(blank=True, null=True)
    awarded_marks = models.FloatField(default=0.0)
    needs_manual_grading = models.BooleanField(default=False)
    teacher_feedback = models.TextField(blank=True, null=True)
    def __str__(self):
        return f"Answer by {self.result.student.full_name} to Question {self.question.id}"