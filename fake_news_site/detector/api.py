"""
API endpoints for the detector application.
"""
import time
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import serializers
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.db import models
from django.urls import path
import os
import tempfile
from .models import Article, Prediction
from .inference import predict_fake_news


class PredictionRequestSerializer(serializers.Serializer):
    """
    Serializer for prediction requests.
    """
    title = serializers.CharField(max_length=500, required=True)
    content = serializers.CharField(required=False, allow_blank=True)
    image = serializers.ImageField(required=False)

    def validate_title(self):
        title = self.validated_data.get('title')
        if not title or not title.strip():
            raise serializers.ValidationError('Le titre est obligatoire.')
        return title.strip()


class PredictionResponseSerializer(serializers.Serializer):
    """
    Serializer for prediction responses.
    """
    article_id = serializers.UUIDField()
    prediction_id = serializers.UUIDField()
    title = serializers.CharField()
    is_fake = serializers.BooleanField()
    confidence_score = serializers.FloatField()
    confidence_percentage = serializers.FloatField()
    prediction_label = serializers.CharField()
    confidence_level = serializers.CharField()
    processing_time = serializers.FloatField()
    model_version = serializers.CharField()
    created_at = serializers.DateTimeField()
    content_type = serializers.CharField()


class ArticleSerializer(serializers.ModelSerializer):
    """
    Serializer for Article model.
    """
    content_type = serializers.ReadOnlyField()
    has_content = serializers.ReadOnlyField()
    has_image = serializers.ReadOnlyField()

    class Meta:
        model = Article
        fields = ['id', 'title', 'content', 'image', 'content_type', 
                 'has_content', 'has_image', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class PredictionSerializer(serializers.ModelSerializer):
    """
    Serializer for Prediction model.
    """
    article = ArticleSerializer(read_only=True)
    confidence_percentage = serializers.ReadOnlyField()
    prediction_label = serializers.ReadOnlyField()
    confidence_level = serializers.ReadOnlyField()

    class Meta:
        model = Prediction
        fields = ['id', 'article', 'is_fake', 'confidence_score', 
                 'confidence_percentage', 'prediction_label', 'confidence_level',
                 'model_version', 'processing_time', 'created_at']
        read_only_fields = ['id', 'created_at']


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def predict_api(request):
    """
    API endpoint for fake news prediction.
    
    POST /api/predict/
    {
        "title": "Article title (required)",
        "content": "Article content (optional)",
        "image": "Image file (optional)"
    }
    
    Returns:
    {
        "success": true,
        "data": {
            "article_id": "uuid",
            "prediction_id": "uuid",
            "title": "Article title",
            "is_fake": true/false,
            "confidence_score": 0.85,
            "confidence_percentage": 85.0,
            "prediction_label": "Fake News" or "Information Vraie",
            "confidence_level": "high/medium/low",
            "processing_time": 1.23,
            "model_version": "v1.0",
            "created_at": "2025-01-01T12:00:00Z",
            "content_type": "multimodal/text/image/title_only"
        }
    }
    """
    try:
        # Validate input data
        serializer = PredictionRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'success': False,
                'error': 'Données invalides',
                'details': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        validated_data = serializer.validated_data
        title = validated_data['title']
        content = validated_data.get('content', '')
        image_file = validated_data.get('image')

        # Create article
        article = Article.objects.create(
            title=title,
            content=content if content else None
        )

        # Handle image upload
        image_path = None
        if image_file:
            # Save image temporarily for processing
            image_name = f"temp_{article.id}_{image_file.name}"
            image_path = default_storage.save(f"articles/{image_name}", ContentFile(image_file.read()))
            article.image = image_path
            article.save()
            
            # Get full path for inference
            image_path = default_storage.path(image_path)

        # Perform prediction
        start_time = time.time()
        is_fake, confidence = predict_fake_news(
            title=title,
            content=content,
            image_path=image_path
        )
        processing_time = time.time() - start_time

        # Save prediction
        prediction = Prediction.objects.create(
            article=article,
            user=request.user,
            is_fake=is_fake,
            confidence_score=confidence,
            processing_time=processing_time
        )

        # Prepare response data
        response_data = {
            'article_id': article.id,
            'prediction_id': prediction.id,
            'title': article.title,
            'is_fake': prediction.is_fake,
            'confidence_score': prediction.confidence_score,
            'confidence_percentage': prediction.confidence_percentage,
            'prediction_label': prediction.prediction_label,
            'confidence_level': prediction.confidence_level,
            'processing_time': prediction.processing_time,
            'model_version': prediction.model_version,
            'created_at': prediction.created_at,
            'content_type': article.content_type,
        }

        response_serializer = PredictionResponseSerializer(response_data)

        return Response({
            'success': True,
            'data': response_serializer.data
        }, status=status.HTTP_201_CREATED)

    except Exception as e:
        return Response({
            'success': False,
            'error': f'Erreur lors de la prédiction: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def predictions_list_api(request):
    """
    API endpoint to list user's predictions.
    
    GET /api/predictions/
    Query parameters:
    - page: Page number (default: 1)
    - page_size: Items per page (default: 20, max: 100)
    - filter: 'all', 'fake', 'real' (default: 'all')
    - search: Search in article titles
    """
    try:
        # Get query parameters
        page = int(request.GET.get('page', 1))
        page_size = min(int(request.GET.get('page_size', 20)), 100)
        filter_type = request.GET.get('filter', 'all')
        search_query = request.GET.get('search', '')

        # Get user's predictions
        predictions = Prediction.objects.filter(user=request.user).select_related('article')

        # Apply filters
        if filter_type == 'fake':
            predictions = predictions.filter(is_fake=True)
        elif filter_type == 'real':
            predictions = predictions.filter(is_fake=False)

        # Apply search
        if search_query:
            predictions = predictions.filter(article__title__icontains=search_query)

        # Order by creation date
        predictions = predictions.order_by('-created_at')

        # Pagination
        start = (page - 1) * page_size
        end = start + page_size
        total_count = predictions.count()
        predictions_page = predictions[start:end]

        # Serialize data
        serializer = PredictionSerializer(predictions_page, many=True)

        return Response({
            'success': True,
            'data': {
                'predictions': serializer.data,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total_count': total_count,
                    'total_pages': (total_count + page_size - 1) // page_size,
                    'has_next': end < total_count,
                    'has_previous': page > 1,
                }
            }
        }, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({
            'success': False,
            'error': f'Erreur lors de la récupération des prédictions: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def prediction_detail_api(request, prediction_id):
    """
    API endpoint to get prediction details.
    
    GET /api/predictions/{prediction_id}/
    """
    try:
        prediction = Prediction.objects.select_related('article').get(
            id=prediction_id, 
            user=request.user
        )
        
        serializer = PredictionSerializer(prediction)
        
        return Response({
            'success': True,
            'data': serializer.data
        }, status=status.HTTP_200_OK)

    except Prediction.DoesNotExist:
        return Response({
            'success': False,
            'error': 'Prédiction non trouvée'
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({
            'success': False,
            'error': f'Erreur lors de la récupération de la prédiction: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_stats_api(request):
    """
    API endpoint to get user statistics.
    
    GET /api/stats/
    """
    try:
        user_predictions = Prediction.objects.filter(user=request.user)
        
        stats = {
            'total_predictions': user_predictions.count(),
            'fake_predictions': user_predictions.filter(is_fake=True).count(),
            'real_predictions': user_predictions.filter(is_fake=False).count(),
            'average_confidence': 0.0,
            'content_types': {
                'multimodal': 0,
                'text': 0,
                'image': 0,
                'title_only': 0,
            }
        }
        
        if stats['total_predictions'] > 0:
            # Calculate average confidence
            avg_confidence = user_predictions.aggregate(
                avg_conf=models.Avg('confidence_score')
            )['avg_conf']
            stats['average_confidence'] = round(avg_confidence * 100, 2) if avg_confidence else 0.0
            
            # Count content types
            for prediction in user_predictions.select_related('article'):
                content_type = prediction.article.content_type
                if content_type in stats['content_types']:
                    stats['content_types'][content_type] += 1

        return Response({
            'success': True,
            'data': stats
        }, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({
            'success': False,
            'error': f'Erreur lors de la récupération des statistiques: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# URL patterns for the API
urlpatterns = [
    path('predict/', predict_api, name='predict_api'),
    path('predictions/', predictions_list_api, name='predictions_list_api'),
    path('predictions/<uuid:prediction_id>/', prediction_detail_api, name='prediction_detail_api'),
    path('stats/', user_stats_api, name='user_stats_api'),
]
