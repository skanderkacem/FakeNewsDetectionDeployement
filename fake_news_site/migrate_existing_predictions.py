#!/usr/bin/env python
"""
Script pour migrer les prédictions existantes et remplir les snapshots.
"""
import os
import sys
import django
from pathlib import Path

# Setup Django
BASE_DIR = Path(__file__).resolve().parent
sys.path.append(str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from detector.models import Prediction


def migrate_existing_predictions():
    """
    Remplit les champs snapshot pour les prédictions existantes.
    """
    predictions = Prediction.objects.filter(
        article_title_snapshot='Titre par défaut'  # Valeur par défaut de la migration
    )
    
    print(f"Migration de {predictions.count()} prédictions existantes...")
    
    updated_count = 0
    for prediction in predictions:
        try:
            # Remplir les snapshots avec les données actuelles de l'article
            prediction.article_title_snapshot = prediction.article.title
            prediction.article_content_snapshot = prediction.article.content or ''
            prediction.article_image_snapshot = prediction.article.image
            prediction.save()
            updated_count += 1
            
        except Exception as e:
            print(f"Erreur pour la prédiction {prediction.id}: {e}")
    
    print(f"Migration terminée. {updated_count} prédictions mises à jour.")


if __name__ == "__main__":
    migrate_existing_predictions()
