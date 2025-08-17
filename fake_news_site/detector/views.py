"""
Views for the detector application.
"""
import time
import os
import logging
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from .models import Article, Prediction, TrainingJob
from .forms import ArticleForm, TrainingJobForm
from .inference import predict_fake_news
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json

# Configure logger
logger = logging.getLogger(__name__)


@login_required
def create_article(request):
    """
    Create a new article and predict if it's fake news.
    """
    if request.method == 'POST':
        form = ArticleForm(request.POST, request.FILES)
        if form.is_valid():
            article = form.save()
            
            try:
                # Perform prediction with exact notebook consistency
                start_time = time.time()
                is_fake, confidence = predict_fake_news(
                    title=article.title,
                    content=article.content,
                    image_path=article.image.path if article.image else None
                )
                processing_time = time.time() - start_time
                
                # Save prediction with snapshot
                prediction = Prediction.objects.create(
                    article=article,
                    user=request.user,
                    is_fake=is_fake,
                    confidence_score=confidence,
                    processing_time=processing_time,
                    article_title_snapshot=article.title,
                    article_content_snapshot=article.content or '',
                    article_image_snapshot=article.image
                )
                
                messages.success(request, 'Analyse terminée avec succès !')
                return redirect('detector:detail', pk=article.pk)
                
            except Exception as e:
                messages.error(request, f'Erreur lors de l\'analyse : {str(e)}')
                return redirect('detector:detail', pk=article.pk)
    else:
        form = ArticleForm()
    
    return render(request, 'detector/article_form.html', {'form': form})


@login_required
def article_detail(request, pk):
    """
    Display article details and prediction results.
    """
    article = get_object_or_404(Article, pk=pk)
    predictions = article.predictions.filter(user=request.user).order_by('-created_at')
    latest_prediction = predictions.first()
    
    context = {
        'article': article,
        'predictions': predictions,
        'latest_prediction': latest_prediction,
    }
    
    return render(request, 'detector/article_detail.html', context)


@login_required
def prediction_history(request):
    """
    Display user's prediction history grouped by article.
    """
    predictions = Prediction.objects.filter(user=request.user).select_related('article').order_by('-created_at')

    # Filter by prediction result
    filter_type = request.GET.get('filter', 'all')
    if filter_type == 'fake':
        predictions = predictions.filter(is_fake=True)
    elif filter_type == 'real':
        predictions = predictions.filter(is_fake=False)

    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        predictions = predictions.filter(article__title__icontains=search_query)

    # Group predictions by article (show latest prediction per article)
    from django.db.models import Max
    latest_predictions = predictions.values('article').annotate(
        latest_date=Max('created_at')
    ).values_list('article', 'latest_date')

    # Get the actual latest prediction objects with version count
    grouped_predictions = []
    for article_id, latest_date in latest_predictions:
        latest_prediction = predictions.filter(
            article_id=article_id,
            created_at=latest_date
        ).first()
        if latest_prediction:
            # Count total predictions for this article
            article_prediction_count = predictions.filter(article_id=article_id).count()
            latest_prediction.version_count = article_prediction_count
            grouped_predictions.append(latest_prediction)

    # Sort by creation date
    grouped_predictions.sort(key=lambda x: x.created_at, reverse=True)

    # Pagination
    paginator = Paginator(grouped_predictions, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Statistics
    total_predictions = Prediction.objects.filter(user=request.user).count()
    fake_predictions = Prediction.objects.filter(user=request.user, is_fake=True).count()
    real_predictions = total_predictions - fake_predictions

    context = {
        'page_obj': page_obj,
        'filter_type': filter_type,
        'search_query': search_query,
        'total_predictions': total_predictions,
        'fake_predictions': fake_predictions,
        'real_predictions': real_predictions,
        'grouped_view': True,  # Indicate this is grouped view
    }

    return render(request, 'detector/history.html', context)


@login_required
def article_versions(request, pk):
    """
    Display all prediction versions for a specific article.
    """
    article = get_object_or_404(Article, pk=pk)

    # Get all predictions for this article by the current user
    predictions = Prediction.objects.filter(
        article=article,
        user=request.user
    ).order_by('-created_at')

    if not predictions.exists():
        messages.error(request, 'Aucune prédiction trouvée pour cet article.')
        return redirect('detector:history')

    # Pagination
    paginator = Paginator(predictions, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'article': article,
        'page_obj': page_obj,
        'total_versions': predictions.count(),
    }

    return render(request, 'detector/article_versions.html', context)


# Delete prediction function removed for simplicity


@login_required
def training_upload(request):
    """
    Upload dataset for training (optional feature).
    """
    if request.method == 'POST':
        form = TrainingJobForm(request.POST, request.FILES)
        if form.is_valid():
            training_job = form.save(commit=False)
            training_job.user = request.user
            training_job.save()
            
            messages.success(
                request, 
                'Dataset uploadé avec succès ! L\'entraînement sera planifié prochainement.'
            )
            return redirect('detector:training_status', pk=training_job.pk)
    else:
        form = TrainingJobForm()
    
    return render(request, 'detector/training_upload.html', {'form': form})


@login_required
def training_status(request, pk):
    """
    Display training job status.
    """
    training_job = get_object_or_404(TrainingJob, pk=pk, user=request.user)
    return render(request, 'detector/training_status.html', {'training_job': training_job})


# Reanalyze function removed for simplicity - use edit instead


# Debug functions removed as requested


@login_required
def edit_article(request, pk):
    """
    Edit an existing article and automatically reanalyze.
    """
    article = get_object_or_404(Article, pk=pk)

    # Check if user has permission to edit (owner or staff)
    if article.predictions.filter(user=request.user).exists() or request.user.is_staff:
        if request.method == 'POST':
            form = ArticleForm(request.POST, request.FILES, instance=article)
            if form.is_valid():
                # Save the updated article
                updated_article = form.save()

                # Automatically trigger new analysis
                try:
                    # Prepare image path safely
                    image_path = None
                    if updated_article.image:
                        try:
                            image_path = updated_article.image.path
                            if not os.path.exists(image_path):
                                image_path = None
                        except Exception:
                            image_path = None

                    # Perform new prediction
                    start_time = time.time()
                    is_fake, confidence = predict_fake_news(
                        title=updated_article.title,
                        content=updated_article.content,
                        image_path=image_path
                    )
                    processing_time = time.time() - start_time

                    # Save new prediction with snapshot
                    Prediction.objects.create(
                        article=updated_article,
                        user=request.user,
                        is_fake=is_fake,
                        confidence_score=confidence,
                        processing_time=processing_time,
                        article_title_snapshot=updated_article.title,
                        article_content_snapshot=updated_article.content or '',
                        article_image_snapshot=updated_article.image
                    )

                    messages.success(request, 'Article modifié et nouvelle analyse effectuée avec succès !')

                except Exception as e:
                    messages.warning(request, f'Article modifié mais erreur lors de l\'analyse : {str(e)}')

                return redirect('detector:detail', pk=updated_article.pk)
        else:
            form = ArticleForm(instance=article)

        return render(request, 'detector/article_edit.html', {
            'form': form,
            'article': article
        })
    else:
        messages.error(request, 'Vous n\'avez pas la permission de modifier cet article.')
        return redirect('detector:detail', pk=article.pk)


@login_required
def delete_article(request, pk):
    """
    Delete an article with confirmation.
    """
    article = get_object_or_404(Article, pk=pk)

    # Check if user has permission to delete (owner or staff)
    if article.predictions.filter(user=request.user).exists() or request.user.is_staff:
        if request.method == 'POST':
            article_title = article.title
            article.delete()
            messages.success(request, f'Article "{article_title}" supprimé avec succès !')
            return redirect('detector:history')

        return render(request, 'detector/article_confirm_delete.html', {
            'article': article
        })
    else:
        messages.error(request, 'Vous n\'avez pas la permission de supprimer cet article.')
        return redirect('detector:detail', pk=article.pk)


@login_required
@require_http_methods(["POST"])
def quick_delete_article(request, pk):
    """
    Quick delete article via AJAX.
    """
    article = get_object_or_404(Article, pk=pk)

    # Check permissions
    if article.predictions.filter(user=request.user).exists() or request.user.is_staff:
        article_title = article.title
        article.delete()

        if request.headers.get('Accept') == 'application/json':
            return JsonResponse({
                'success': True,
                'message': f'Article "{article_title}" supprimé avec succès !'
            })
        else:
            messages.success(request, f'Article "{article_title}" supprimé avec succès !')
            return redirect('detector:history')
    else:
        if request.headers.get('Accept') == 'application/json':
            return JsonResponse({
                'success': False,
                'error': 'Permission refusée'
            }, status=403)
        else:
            messages.error(request, 'Vous n\'avez pas la permission de supprimer cet article.')
            return redirect('detector:detail', pk=article.pk)


# Bulk delete functionality removed for simplicity


@login_required
@require_http_methods(["POST"])
def submit_feedback(request, pk):
    """
    Submit user feedback for a prediction.
    """
    prediction = get_object_or_404(Prediction, pk=pk)

    try:
        # Get feedback data
        if request.content_type == 'application/json':
            data = json.loads(request.body)
        else:
            data = request.POST

        satisfaction_score = int(data.get('satisfaction_score', 3))
        accuracy_feedback = data.get('accuracy_feedback', 'uncertain')
        comments = data.get('comments', '').strip()

        # Validate data
        if satisfaction_score not in [1, 2, 3, 4, 5]:
            return JsonResponse({
                'success': False,
                'error': 'Score de satisfaction invalide'
            }, status=400)

        if accuracy_feedback not in ['correct', 'incorrect', 'uncertain']:
            return JsonResponse({
                'success': False,
                'error': 'Feedback de précision invalide'
            }, status=400)

        # Create or update feedback
        from .models import UserFeedback
        feedback, created = UserFeedback.objects.update_or_create(
            prediction=prediction,
            user=request.user,
            defaults={
                'satisfaction_score': satisfaction_score,
                'accuracy_feedback': accuracy_feedback,
                'comments': comments
            }
        )

        # Log feedback for model improvement
        logger.info(f"User feedback received - Prediction: {prediction.id}, "
                   f"Satisfaction: {satisfaction_score}/5, "
                   f"Accuracy: {accuracy_feedback}, "
                   f"User: {request.user.username}")

        return JsonResponse({
            'success': True,
            'message': 'Merci pour votre feedback !',
            'feedback_id': str(feedback.id),
            'created': created
        })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Erreur lors de l\'envoi du feedback : {str(e)}'
        }, status=500)
