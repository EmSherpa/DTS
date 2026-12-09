import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from core.models import Parent, Student, Result

def parent_login(request):
    if request.method == 'POST':
        phone = request.POST.get('phone')
        
        try:
            parent = Parent.objects.get(phone=phone)
            request.session['parent_id'] = parent.id
            return redirect('parent_dashboard')
        except Parent.DoesNotExist:
            messages.error(request, "No account found with this phone number.")
            
    return render(request, 'parent_panel/login.html')

def parent_dashboard(request):
    parent_id = request.session.get('parent_id')
    if not parent_id:
        return redirect('parent_login')
        
    parent = Parent.objects.get(id=parent_id)
    
    # 1. Fetch ALL children associated with this parent
    all_children = parent.students.all() 
    
    if not all_children.exists():
        return render(request, 'parent_panel/dashboard.html', {'parent': parent, 'has_student': False})

    # 2. The Multi-Child Selector Logic
    selected_student_id = request.GET.get('student_id')
    
    if selected_student_id:
        # SECURITY: Ensure the requested ID actually belongs to THIS parent's family list
        selected_student = all_children.filter(id=selected_student_id).first()
        if not selected_student:
            # If they try to access a child that isn't theirs, default back to their first child
            selected_student = all_children.first() 
    else:
        # Default view when they first log in
        selected_student = all_children.first()

    # 3. Feed the SELECTED student into our existing queries
    all_results = Result.objects.filter(student=selected_student).order_by('-date_taken')
    graded_results = Result.objects.filter(student=selected_student, status='Graded').order_by('date_taken')
    
    # Calculate Overall Average (same as before)
    total_score = sum(r.score for r in graded_results)
    total_max = sum(r.exam.actual_total_marks for r in graded_results) 
    average_percentage = 0
    if total_max > 0:
        average_percentage = round((total_score / total_max) * 100, 1)

    exam_names = [f"{result.exam.title} ({result.exam.subject})" for result in graded_results]
    scores = [result.score for result in graded_results]

    return render(request, 'parent_panel/dashboard.html', {
        'parent': parent,
        'student': selected_student, # The active child
        'all_children': all_children, # The list of all siblings for the UI
        'has_student': True,
        'results': all_results, 
        'average_percentage': average_percentage,
        'exams_taken': all_results.count(), 
        'chart_categories': json.dumps(exam_names),
        'chart_data': json.dumps(scores)
    })


def parent_logout(request):
    # Securely remove the parent_id from the session dictionary
    if 'parent_id' in request.session:
        del request.session['parent_id']
        
    return redirect('parent_login')

def view_child_result(request, result_id):
    parent_id = request.session.get('parent_id')
    if not parent_id:
        return redirect('parent_login')
        
    parent = Parent.objects.get(id=parent_id)
    result = get_object_or_404(Result, id=result_id)
    
    # SECURITY LEVEL MAX: Ensure this specific result belongs to one of the parent's children
    if result.student not in parent.students.all():
        return redirect('parent_dashboard')

    # We only want parents to see fully graded exams, not half-finished/pending ones
    if result.status != 'Graded':
        return redirect(f"/parent/dashboard/?student_id={result.student.id}")

    return render(request, 'parent_panel/view_result.html', {
        'parent': parent,
        'student': result.student,
        'result': result,
        'exam': result.exam,
        'answers': result.answers.all() # Fetch all the individual Q&A data
    })