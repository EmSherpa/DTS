from django.shortcuts import render

def home(request):
    # This simply loads our landing page template
    return render(request, 'home.html')