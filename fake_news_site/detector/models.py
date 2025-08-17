"""
Models for the detector application.
"""
from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
import uuid


class Article(models.Model):
    """
    Model representing an article to be analyzed.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=500, verbose_name="Titre")
    content = models.TextField(blank=True, null=True, verbose_name="Contenu")
    image = models.ImageField(upload_to='articles/', blank=True, null=True, verbose_name="Image")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Créé le")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Modifié le")

    class Meta:
        verbose_name = "Article"
        verbose_name_plural = "Articles"
        ordering = ['-created_at']

    def __str__(self):
        return self.title[:100]

    def get_absolute_url(self):
        return reverse('detector:detail', kwargs={'pk': self.pk})

    @property
    def has_content(self):
        """Check if article has text content."""
        return bool(self.content and self.content.strip())

    @property
    def has_image(self):
        """Check if article has an image."""
        return bool(self.image)

    @property
    def content_type(self):
        """Return the type of content available."""
        if self.has_content and self.has_image:
            return "multimodal"
        elif self.has_image:
            return "image"
        elif self.has_content:
            return "text"
        else:
            return "title_only"


class Prediction(models.Model):
    """
    Model representing a fake news prediction.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name='predictions')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='predictions')
    is_fake = models.BooleanField(verbose_name="Est une fake news")
    confidence_score = models.FloatField(verbose_name="Score de confiance")
    model_version = models.CharField(max_length=50, default="v1.0", verbose_name="Version du modèle")
    processing_time = models.FloatField(null=True, blank=True, verbose_name="Temps de traitement (s)")

    # Snapshot of article content at prediction time
    article_title_snapshot = models.CharField(max_length=500, verbose_name="Titre au moment de la prédiction")
    article_content_snapshot = models.TextField(blank=True, verbose_name="Contenu au moment de la prédiction")
    article_image_snapshot = models.ImageField(upload_to='prediction_snapshots/', blank=True, null=True, verbose_name="Image au moment de la prédiction")

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Créé le")

    class Meta:
        verbose_name = "Prédiction"
        verbose_name_plural = "Prédictions"
        ordering = ['-created_at']

    def __str__(self):
        status = "Fake" if self.is_fake else "Vrai"
        return f"{self.article.title[:50]} - {status} ({self.confidence_score:.2%})"

    @property
    def confidence_percentage(self):
        """Return confidence score as percentage."""
        return self.confidence_score * 100

    @property
    def prediction_label(self):
        """Return human-readable prediction label."""
        return "Fake News" if self.is_fake else "Information Vraie"

    @property
    def confidence_level(self):
        """Return confidence level category."""
        if self.confidence_score >= 0.8:
            return "high"
        elif self.confidence_score >= 0.6:
            return "medium"
        else:
            return "low"

    @property
    def version_content_type(self):
        """Return content type for this version snapshot."""
        has_title = bool(self.article_title_snapshot)
        has_content = bool(self.article_content_snapshot)
        has_image = bool(self.article_image_snapshot)

        if has_title and has_content and has_image:
            return "multimodal"
        elif has_title and has_image:
            return "image_title"
        elif has_title and has_content:
            return "text"
        elif has_title:
            return "title_only"
        else:
            return "unknown"


class TrainingJob(models.Model):
    """
    Model representing a training job (optional feature).
    """
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('running', 'En cours'),
        ('completed', 'Terminé'),
        ('failed', 'Échoué'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='training_jobs')
    dataset_file = models.FileField(upload_to='training_datasets/', verbose_name="Fichier de données")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="Statut")
    progress = models.IntegerField(default=0, verbose_name="Progression (%)")
    log_file = models.FileField(upload_to='training_logs/', blank=True, null=True, verbose_name="Fichier de log")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Créé le")
    started_at = models.DateTimeField(null=True, blank=True, verbose_name="Démarré le")
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name="Terminé le")

    class Meta:
        verbose_name = "Tâche d'entraînement"
        verbose_name_plural = "Tâches d'entraînement"
        ordering = ['-created_at']

    def __str__(self):
        return f"Training Job {self.id} - {self.get_status_display()}"


class UserFeedback(models.Model):
    """
    User feedback on prediction accuracy to improve model performance.
    """
    SATISFACTION_CHOICES = [
        (1, 'Très insatisfait'),
        (2, 'Insatisfait'),
        (3, 'Neutre'),
        (4, 'Satisfait'),
        (5, 'Très satisfait'),
    ]

    ACCURACY_CHOICES = [
        ('correct', 'Prédiction correcte'),
        ('incorrect', 'Prédiction incorrete'),
        ('uncertain', 'Incertain'),
    ]

    prediction = models.ForeignKey(Prediction, on_delete=models.CASCADE, related_name='feedbacks')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    satisfaction_score = models.IntegerField(choices=SATISFACTION_CHOICES, verbose_name="Score de satisfaction")
    accuracy_feedback = models.CharField(max_length=20, choices=ACCURACY_CHOICES, verbose_name="Précision de la prédiction")
    comments = models.TextField(blank=True, verbose_name="Commentaires", help_text="Commentaires optionnels")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Créé le")

    class Meta:
        unique_together = ['prediction', 'user']  # One feedback per user per prediction
        ordering = ['-created_at']
        verbose_name = "Feedback utilisateur"
        verbose_name_plural = "Feedbacks utilisateur"

    def __str__(self):
        return f"Feedback {self.satisfaction_score}/5 pour {self.prediction}"

    @property
    def satisfaction_label(self):
        """Return human-readable satisfaction label."""
        return dict(self.SATISFACTION_CHOICES)[self.satisfaction_score]

    @property
    def accuracy_label(self):
        """Return human-readable accuracy label."""
        return dict(self.ACCURACY_CHOICES)[self.accuracy_feedback]
