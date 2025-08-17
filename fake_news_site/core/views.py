"""
Views for the core application.
"""
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from detector.models import Prediction


def home(request):
    """
    Home page view.
    """
    context = {
        'total_users': User.objects.count(),
        'total_predictions': Prediction.objects.count(),
    }
    return render(request, 'core/home.html', context)


@login_required
def dashboard(request):
    """
    Dashboard view for authenticated users.
    """
    user_predictions = Prediction.objects.filter(user=request.user).order_by('-created_at')[:5]
    recent_predictions = Prediction.objects.order_by('-created_at')[:10]
    
    context = {
        'user_predictions': user_predictions,
        'recent_predictions': recent_predictions,
        'total_predictions': Prediction.objects.count(),
        'user_prediction_count': Prediction.objects.filter(user=request.user).count(),
        'fake_predictions': Prediction.objects.filter(is_fake=True).count(),
        'real_predictions': Prediction.objects.filter(is_fake=False).count(),
    }
    return render(request, 'core/dashboard.html', context)
