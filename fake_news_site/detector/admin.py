"""
Admin configuration for detector application.
"""
from django.contrib import admin
from .models import Article, Prediction, TrainingJob, UserFeedback


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ['title', 'content_type', 'created_at']
    list_filter = ['created_at']
    search_fields = ['title', 'content']
    readonly_fields = ['id', 'created_at', 'updated_at']
    fieldsets = (
        (None, {
            'fields': ('title', 'content', 'image')
        }),
        ('Métadonnées', {
            'fields': ('id', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Prediction)
class PredictionAdmin(admin.ModelAdmin):
    list_display = ['article', 'user', 'is_fake', 'confidence_score', 'created_at']
    list_filter = ['is_fake', 'created_at', 'model_version']
    search_fields = ['article__title', 'user__username']
    readonly_fields = ['id', 'created_at']
    fieldsets = (
        (None, {
            'fields': ('article', 'user', 'is_fake', 'confidence_score')
        }),
        ('Détails techniques', {
            'fields': ('model_version', 'processing_time'),
        }),
        ('Métadonnées', {
            'fields': ('id', 'created_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(TrainingJob)
class TrainingJobAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'status', 'progress', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['user__username']
    readonly_fields = ['id', 'created_at', 'started_at', 'completed_at']


@admin.register(UserFeedback)
class UserFeedbackAdmin(admin.ModelAdmin):
    list_display = ['prediction', 'user', 'satisfaction_score', 'accuracy_feedback', 'created_at']
    list_filter = ['satisfaction_score', 'accuracy_feedback', 'created_at']
    search_fields = ['user__username', 'prediction__article__title', 'comments']
    readonly_fields = ['created_at']

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('prediction__article', 'user')
    fieldsets = (
        (None, {
            'fields': ('user', 'dataset_file', 'status', 'progress')
        }),
        ('Logs', {
            'fields': ('log_file',),
        }),
        ('Métadonnées', {
            'fields': ('id', 'created_at', 'started_at', 'completed_at'),
            'classes': ('collapse',)
        }),
    )
