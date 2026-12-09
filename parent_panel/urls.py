from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.parent_login, name='parent_login'),
    path('logout/', views.parent_logout, name='parent_logout'),
    path('dashboard/', views.parent_dashboard, name='parent_dashboard'),
    path('result/<int:result_id>/', views.view_child_result, name='parent_view_result'),
]