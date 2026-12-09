from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.admin.views.decorators import staff_member_required
from django.http import HttpResponse
from django.db import models
from core.models import Exam, Question, Result
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages



# --- AUTHENTICATION ---
def teacher_login(request):
    # If they are already logged in, send them straight to the dashboard
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('teacher_dashboard')

    if request.method == 'POST':
        u_name = request.POST.get('username')
        p_word = request.POST.get('password')
        
        # Authenticate checks the hashed password in the database
        user = authenticate(request, username=u_name, password=p_word)
        
        if user is not None and user.is_staff:
            login(request, user) # This creates the session cookie!
            return redirect('teacher_dashboard')
        else:
            messages.error(request, "Invalid credentials or unauthorized access.")

    return render(request, 'teacher_panel/login.html')

def teacher_logout(request):
    logout(request) # This destroys the session cookie
    return redirect('teacher_login')
# --- 1. THE DASHBOARD ---
@staff_member_required
def teacher_dashboard(request):
    query = request.GET.get('q', '')
    tab = request.GET.get('tab', 'all')
    
    # SECURE: Only show exams authored by the logged-in teacher
    exams = Exam.objects.filter(author=request.user).order_by('-created_at')
    
    if query:
        exams = exams.filter(models.Q(title__icontains=query) | models.Q(subject__icontains=query))
        
    if tab == 'drafts':
        exams = exams.filter(is_published=False)
    elif tab == 'published':
        exams = exams.filter(is_published=True)

    if request.headers.get('HX-Request') == 'true':
        return render(request, 'teacher_panel/partials/exam_table.html', {'exams': exams})

    # SECURE: Only show grading alerts for this teacher's exams
    pending_results = Result.objects.filter(status='Pending', exam__author=request.user)
    flagged_results = Result.objects.filter(is_flagged_for_cheating=True, exam__author=request.user)

    return render(request, 'teacher_panel/dashboard.html', {
        'exams': exams,
        'pending_results': pending_results,
        'flagged_results': flagged_results,
    })

# --- 2. HTMX PUBLISH TOGGLE ---
@staff_member_required
def toggle_publish(request, exam_id):
    if request.method == "POST":
        # SECURE: Ensure they own it before toggling
        exam = get_object_or_404(Exam, id=exam_id, author=request.user)
        exam.is_published = not exam.is_published
        exam.save()
        return render(request, 'teacher_panel/partials/publish_toggle.html', {'exam': exam})

# --- 3. CREATE EXAM ---
@staff_member_required
def create_exam(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        subject = request.POST.get('subject', 'General')
        grade = request.POST.get('grade')
        duration = request.POST.get('duration_minutes')
        
        new_exam = Exam.objects.create(
            author=request.user, # Assigns the current teacher!
            subject=subject,
            title=title,
            grade=grade,
            duration_minutes=duration,
            is_published=False 
        )
        return redirect('question_editor', exam_id=new_exam.id)
        
    return render(request, 'teacher_panel/create_exam.html')


# --- EXAM SETTINGS (Edit Title, Duration, etc.) ---
@staff_member_required
def edit_exam_settings(request, exam_id):
    # SECURE: Ensure only the author can edit these settings
    exam = get_object_or_404(Exam, id=exam_id, author=request.user)
    
    if request.method == 'POST':
        exam.title = request.POST.get('title')
        exam.subject = request.POST.get('subject')
        exam.grade = request.POST.get('grade')
        exam.duration_minutes = request.POST.get('duration_minutes')
        exam.save()
        
        # Add a success message (make sure you imported 'messages' at the top of your file!)
        messages.success(request, "Exam settings updated successfully.")
        return redirect('question_editor', exam_id=exam.id)
        
    return render(request, 'teacher_panel/edit_exam_settings.html', {'exam': exam})


# --- 4. QUESTION EDITOR (Add/View) ---
@staff_member_required
def question_editor(request, exam_id):
    exam = get_object_or_404(Exam, id=exam_id, author=request.user)
    
    if request.method == 'POST':
        q_type = request.POST.get('type')
        text = request.POST.get('text')
        max_marks = request.POST.get('max_marks')
        correct_answer = request.POST.get('correct_answer')
        
        options = None
        if q_type == 'MCQ':
            options = {
                "A": request.POST.get('opt_a'),
                "B": request.POST.get('opt_b'),
                "C": request.POST.get('opt_c'),
                "D": request.POST.get('opt_d'),
            }
            
        Question.objects.create(
            exam=exam,
            type=q_type,
            text=text,
            max_marks=max_marks,
            options=options,
            correct_answer=correct_answer
        )
        return redirect('question_editor', exam_id=exam.id)

    questions = exam.questions.all()
    return render(request, 'teacher_panel/question_editor.html', {
        'exam': exam,
        'questions': questions
    })

# --- 5. EDIT QUESTION ---
@staff_member_required
def edit_question(request, question_id):
    # SECURE: Verify via the exam's author
    question = get_object_or_404(Question, id=question_id, exam__author=request.user)
    exam = question.exam

    if request.method == 'POST':
        question.type = request.POST.get('type')
        question.text = request.POST.get('text')
        question.max_marks = request.POST.get('max_marks')
        question.correct_answer = request.POST.get('correct_answer')
        
        if question.type == 'MCQ':
            question.options = {
                "A": request.POST.get('opt_a'),
                "B": request.POST.get('opt_b'),
                "C": request.POST.get('opt_c'),
                "D": request.POST.get('opt_d'),
            }
        else:
            question.options = None

        question.save()
        return redirect('question_editor', exam_id=exam.id)

    return render(request, 'teacher_panel/edit_question.html', {
        'question': question,
        'exam': exam
    })

# --- 6. DELETE QUESTION (HTMX) ---
@staff_member_required
def delete_question(request, question_id):
    if request.method == 'POST':
        question = get_object_or_404(Question, id=question_id, exam__author=request.user)
        exam = question.exam 
        question.delete()
        remaining_count = exam.questions.count()
        
        oob_html = f'''
        <span id="question-count-badge" hx-swap-oob="true" class="text-sm font-medium text-gray-500 bg-gray-100 px-3 py-1 rounded-full">
            {remaining_count} Questions Total
        </span>
        '''
        return HttpResponse(oob_html)

# --- 7. GRADING CENTER ---
@staff_member_required
def grade_submission(request, result_id):
    # SECURE: Teachers can only grade exams they created
    result = get_object_or_404(Result, id=result_id, exam__author=request.user)
    answers = result.answers.all()

    if request.method == 'POST':
        total_score = 0
        for answer in answers:
            marks = request.POST.get(f'marks_{answer.id}', 0)
            feedback = request.POST.get(f'feedback_{answer.id}', '') 
            
            answer.awarded_marks = float(marks)
            answer.teacher_feedback = feedback
            answer.needs_manual_grading = False
            answer.save()
            
            total_score += answer.awarded_marks
        
        result.score = total_score
        result.status = 'Graded'
        result.save()
        return redirect('teacher_dashboard')

    for answer in answers:
        if answer.question.type in ['MCQ', 'TF']:
            student_text = str(answer.text).strip().lower()
            correct_text = str(answer.question.correct_answer).strip().lower()
            if student_text == correct_text:
                answer.suggested_marks = answer.question.max_marks
            else:
                answer.suggested_marks = 0
        else:
            answer.suggested_marks = ""

    return render(request, 'teacher_panel/grade_submission.html', {
        'result': result,
        'answers': answers
    })

# --- 9. THE ANALYTICS HUB (Level 1: Overview) ---
@staff_member_required
def analytics_hub(request):
    # Grab all exams authored by this teacher
    exams = Exam.objects.filter(author=request.user).order_by('-created_at')
    
    analytics_data = []
    
    for exam in exams:
        # Pull only the graded results for accurate math
        graded_results = Result.objects.filter(exam=exam, status='Graded')
        graded_count = graded_results.count()
        
        avg_score = 0
        avg_percentage = 0
        
        if graded_count > 0:
            total_score = sum(r.score for r in graded_results)
            avg_score = round(total_score / graded_count, 1)
            
            if exam.actual_total_marks > 0:
                avg_percentage = round((avg_score / exam.actual_total_marks) * 100, 1)

        analytics_data.append({
            'exam': exam,
            'graded_count': graded_count,
            'avg_score': avg_score,
            'avg_percentage': avg_percentage,
            # We also count pending to let the teacher know if they have homework
            'pending_count': Result.objects.filter(exam=exam, status='Pending').count() 
        })

    return render(request, 'teacher_panel/analytics_hub.html', {
        'analytics_data': analytics_data
    })

# --- 10. THE EXAM ROSTER (Level 2: Drill-Down) ---
@staff_member_required
def exam_roster(request, exam_id):
    # SECURE: Ensure the teacher owns the exam before showing the roster
    exam = get_object_or_404(Exam, id=exam_id, author=request.user)
    
    # Order by highest score first, so top performers are at the top
    results = Result.objects.filter(exam=exam).order_by('-score')
    
    # Calculate class average for the header
    graded_results = results.filter(status='Graded')
    avg_score = 0
    if graded_results.count() > 0:
        avg_score = round(sum(r.score for r in graded_results) / graded_results.count(), 1)

    return render(request, 'teacher_panel/exam_roster.html', {
        'exam': exam,
        'results': results,
        'avg_score': avg_score,
        'total_graded': graded_results.count()
    })