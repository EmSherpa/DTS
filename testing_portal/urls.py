from django.contrib import admin
from django.urls import path, include
from core.views import home 

urlpatterns = [
    path('', home, name='home'), 
    path('admin/', admin.site.urls),
    path('student/', include('student_portal.urls')),
    path('teacher/', include('teacher_panel.urls')),
    path('parent/', include('parent_panel.urls')), 
]