from django.urls import path
from . import views

urlpatterns = [
    path('', views.DashboardView.as_view(), name='dashboard'),
    path('followups/create/', views.CreateFollowUpView.as_view(), name='create_followup'),
    path('followups/<int:pk>/edit/', views.EditFollowUpView.as_view(), name='edit_followup'),
    path('followups/<int:pk>/done/', views.MarkAsDoneView.as_view(), name='mark_done'),
    path('followups/import/', views.CSVUploadView.as_view(), name='csv_upload'),
    path('p/<str:public_token>/', views.PublicFollowUpView.as_view(), name='public_followup'),
]
