from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from core.models import Student, Exam, Result, StudentAnswer, Question

def student_login(request):
    # If they are already logged in, send them to the dashboard
    if request.session.get('student_id'):
        return redirect('student_dashboard')

    if request.method == 'POST':
        grade = request.POST.get('grade')
        roll_no = request.POST.get('roll_number')
        pin = request.POST.get('pin')

        try:
            # Look for the exact match in the database
            student = Student.objects.get(grade=grade, roll_number=roll_no, pin=pin)
            
            # Success! Log them in using Django's session dictionary
            request.session['student_id'] = student.id
            return redirect('student_dashboard')
            
        except Student.DoesNotExist:
            messages.error(request, "Invalid Grade, Roll Number, or PIN. Please try again.")

    return render(request, 'student_portal/login.html')

def student_dashboard(request):
    student_id = request.session.get('student_id')
    if not student_id:
        return redirect('student_login')
        
    student = Student.objects.get(id=student_id)

    # --- 1. HANDLE ACCESS CODE SUBMISSION ---
    if request.method == 'POST':
        # Grab the code and force it to uppercase so it's foolproof
        code = request.POST.get('access_code', '').strip().upper() 
        
        try:
            # Look for an exam that matches the code AND is actively published
            exam = Exam.objects.get(access_code=code, is_published=True)
            
            # Check if they already took it
            if Result.objects.filter(student=student, exam=exam).exists():
                messages.warning(request, "You have already completed this exam.")
            else:
                # Teleport them straight into the test!
                return redirect('take_exam', exam_id=exam.id)
                
        except Exam.DoesNotExist:
            # If the code is wrong, or the teacher hasn't hit "Publish" yet
            messages.error(request, "Invalid or inactive Access Code. Please check the board.")
    results = Result.objects.filter(student=student).order_by('-date_taken')
    
    return render(request, 'student_portal/dashboard.html', {
        'student': student,
        'results': results
    })
def take_exam(request, exam_id):
    student_id = request.session.get('student_id')
    if not student_id:
        return redirect('student_login')
        
    student = Student.objects.get(id=student_id)
    exam = get_object_or_404(Exam, id=exam_id, is_published=True)
    
    # NEW SECURITY CHECK: If they already have a result, kick them back to the dashboard
    if Result.objects.filter(student=student, exam=exam).exists():
        return redirect('student_dashboard')

    questions = exam.questions.all()

    if request.method == 'POST':
        is_cheating = request.POST.get('is_flagged_for_cheating') == 'True'
        
        result = Result.objects.create(
            student=student,
            exam=exam,
            status='Pending', 
            is_flagged_for_cheating=is_cheating
        )
        
        for q in questions:
            answer_text = request.POST.get(f'question_{q.id}', '')
            StudentAnswer.objects.create(
                result=result,
                question=q,
                text=answer_text,
                needs_manual_grading=True
            )
            
        return redirect('student_dashboard')

    return render(request, 'student_portal/active_exam.html', {
        'student': student,
        'exam': exam,
        'questions': questions
    })


def view_result(request, exam_id):
    student_id = request.session.get('student_id')
    if not student_id:
        return redirect('student_login')
        
    student = Student.objects.get(id=student_id)
    exam = get_object_or_404(Exam, id=exam_id)
    result = get_object_or_404(Result, student=student, exam=exam)

    # Security: Only let them view it if the teacher has finalized the grade
    if result.status != 'Graded':
        return redirect('student_dashboard')

    answers = result.answers.all()

    return render(request, 'student_portal/view_result.html', {
        'student': student,
        'exam': exam,
        'result': result,
        'answers': answers
    })

def student_logout(request):
    # Securely remove the student_id from the session dictionary
    if 'student_id' in request.session:
        del request.session['student_id']
        
    # Alternatively, request.session.flush() wipes EVERYTHING, 
    # but targeting the specific key is cleaner.
    
    return redirect('student_login')