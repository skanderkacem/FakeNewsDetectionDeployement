"""
URL configuration for detector application.
"""
from django.urls import path
from . import views

app_name = 'detector'

urlpatterns = [
    path('create/', views.create_article, name='create'),
    path('article/<uuid:pk>/', views.article_detail, name='detail'),
    path('article/<uuid:pk>/edit/', views.edit_article, name='edit'),
    path('article/<uuid:pk>/delete/', views.delete_article, name='delete'),
    path('article/<uuid:pk>/quick-delete/', views.quick_delete_article, name='quick_delete'),

    path('article/<uuid:pk>/versions/', views.article_versions, name='article_versions'),
    path('prediction/<uuid:pk>/feedback/', views.submit_feedback, name='submit_feedback'),

    path('history/', views.prediction_history, name='history'),

    path('training/upload/', views.training_upload, name='training_upload'),
    path('training/<uuid:pk>/status/', views.training_status, name='training_status'),
]
