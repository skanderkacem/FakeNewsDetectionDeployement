# FakeNewsDetection

Une application Django complète pour la détection multimodale de fake news utilisant l'intelligence artificielle.

## 🎯 Fonctionnalités

- **Authentification sécurisée** avec identifiants par défaut (admin/admin)
- **Interface utilisateur moderne** avec thème Bootstrap cohérent
- **Dashboard interactif** avec statistiques et actions rapides
- **Détection multimodale** : analyse de texte, images ou combinaison des deux
- **API REST complète** pour intégration avec d'autres applications
- **Historique des prédictions** avec filtres et recherche
- **Gestion des utilisateurs** (interface admin + vue liste)
- **Module d'entraînement** pour améliorer le modèle (optionnel)
- **Déploiement facile** avec script automatisé

## 🏗️ Architecture

```
fake_news_site/
├── config/                 # Configuration Django
├── core/                   # Pages principales et thème
├── accounts/               # Authentification et gestion utilisateurs
├── detector/               # Module de détection de fake news
├── static/                 # Fichiers CSS/JS
├── media/                  # Uploads (images, datasets)
└── model/                  # Modèles IA (dans le répertoire parent)
```

## 🚀 Installation et déploiement

### Prérequis

- Python 3.8+
- pip
- Modèles pré-entraînés (fournis)

### Installation rapide

1. **Installer les dépendances :**
   ```bash
   cd fake_news_site
   pip install -r requirements.txt
   ```

2. **Déployer l'application :**
   ```bash
   python deploy.py
   ```

3. **Démarrer le serveur :**
   ```bash
   python manage.py runserver
   ```

4. **Accéder à l'application :**
   - Interface web : http://127.0.0.1:8000
   - Admin : http://127.0.0.1:8000/admin
   - API : http://127.0.0.1:8000/api

### Installation manuelle

Si vous préférez une installation manuelle :

```bash
# 1. Migrations de base de données
python manage.py makemigrations
python manage.py migrate

# 2. Créer le superuser par défaut
python manage.py setup_default_admin

# 3. Collecter les fichiers statiques
python manage.py collectstatic --noinput

# 4. Démarrer le serveur
python manage.py runserver
```

## 🔐 Authentification

**Identifiants par défaut :**
- Nom d'utilisateur : `admin`
- Mot de passe : `admin`

Ces identifiants peuvent être modifiés dans le fichier `.env`.

## 📱 Utilisation

### Interface Web

1. **Connexion** : Utilisez les identifiants par défaut
2. **Dashboard** : Vue d'ensemble des statistiques et actions rapides
3. **Détection** : Analysez un article via le formulaire
4. **Historique** : Consultez vos prédictions précédentes
5. **Administration** : Gérez les utilisateurs et les données

### API REST

L'API REST est disponible à `/api/` avec les endpoints suivants :

#### Prédiction
```bash
POST /api/predict/
Content-Type: multipart/form-data

{
    "title": "Titre de l'article (obligatoire)",
    "content": "Contenu de l'article (optionnel)",
    "image": "fichier_image.jpg (optionnel)"
}
```

#### Liste des prédictions
```bash
GET /api/predictions/
GET /api/predictions/?filter=fake&search=covid&page=1
```

#### Détail d'une prédiction
```bash
GET /api/predictions/{prediction_id}/
```

#### Statistiques utilisateur
```bash
GET /api/stats/
```

### Exemples d'utilisation de l'API

```python
import requests

# Authentification
session = requests.Session()
session.post('http://127.0.0.1:8000/accounts/login/', {
    'username': 'admin',
    'password': 'admin'
})

# Prédiction avec texte seulement
response = session.post('http://127.0.0.1:8000/api/predict/', {
    'title': 'Titre de l\'article à analyser',
    'content': 'Contenu de l\'article...'
})

# Prédiction avec image
with open('image.jpg', 'rb') as f:
    response = session.post('http://127.0.0.1:8000/api/predict/', {
        'title': 'Titre avec image',
    }, files={'image': f})

print(response.json())
```

## 🤖 Modèle IA

L'application utilise un modèle multimodal pré-entraîné qui combine :
- **Analyse textuelle** : Tokenisation et encodage BERT
- **Analyse d'images** : CNN pour extraction de features
- **Fusion multimodale** : Combinaison des features texte/image

### Fichiers requis
- `best_multimodal_model.pth` : Modèle PyTorch
- `image_transform.pkl` : Transformations d'images
- `saved_tokenizer/` : Tokenizer BERT

## 🎨 Interface utilisateur

- **Thème moderne** avec Bootstrap 5
- **Design responsive** pour mobile et desktop
- **Icônes Font Awesome** pour une meilleure UX
- **Animations CSS** pour les interactions
- **Couleurs cohérentes** avec la charte graphique

## 📊 Fonctionnalités avancées

### Entraînement du modèle (optionnel)
- Upload de datasets au format CSV/JSON/Excel
- Traitement asynchrone avec Celery
- Suivi du progrès en temps réel
- Logs détaillés d'entraînement

### Gestion des utilisateurs
- Interface d'administration Django
- Vue liste des utilisateurs pour les admins
- Recherche et filtres
- Statistiques d'utilisation

### Historique et analytics
- Historique complet des prédictions
- Filtres par type (fake/vrai)
- Recherche dans les titres
- Statistiques personnalisées

## 🔧 Configuration

### Variables d'environnement (.env)
```env
DEBUG=True
SECRET_KEY=your-secret-key
ALLOWED_HOSTS=localhost,127.0.0.1

# Base de données
DATABASE_URL=sqlite:///db.sqlite3

# Chemins des modèles
MODEL_PATH=../model/best_multimodal_model.pth
IMAGE_TRANSFORM_PATH=../model/image_transform.pkl
TOKENIZER_PATH=../model/saved_tokenizer/

# Admin par défaut
DEFAULT_ADMIN_USERNAME=admin
DEFAULT_ADMIN_PASSWORD=admin
DEFAULT_ADMIN_EMAIL=admin@fakenews.local
```

### Déploiement en production
1. Modifier `DEBUG=False` dans `.env`
2. Configurer une base de données PostgreSQL
3. Utiliser un serveur web (Nginx + Gunicorn)
4. Configurer Redis pour Celery
5. Sécuriser les fichiers statiques

## 🧪 Tests

```bash
# Tests Django
python manage.py test

# Vérification de la configuration
python manage.py check

# Test du modèle
python -c "from detector.inference import predict_fake_news; print(predict_fake_news('Test title'))"
```

## 📝 Logs

Les logs sont configurés pour capturer :
- Erreurs de prédiction
- Chargement des modèles
- Activité des utilisateurs
- Processus d'entraînement

## 🤝 Contribution

1. Fork le projet
2. Créer une branche feature
3. Commiter les changements
4. Pousser vers la branche
5. Ouvrir une Pull Request

## 📄 Licence

Ce projet est sous licence MIT. Voir le fichier LICENSE pour plus de détails.

## 🆘 Support

Pour toute question ou problème :
1. Vérifiez la documentation
2. Consultez les logs d'erreur
3. Utilisez le script de déploiement
4. Contactez l'équipe de développement

---

**Développé avec ❤️ pour la lutte contre la désinformation**
