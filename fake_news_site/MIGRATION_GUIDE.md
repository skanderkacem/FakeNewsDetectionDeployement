# Guide de Migration - Modèle Réel

Ce guide vous explique comment remplacer le modèle mock par votre modèle réel pour obtenir des prédictions cohérentes avec votre notebook.

## 🎯 Objectif

Garantir que les prédictions de l'application Django sont **exactement identiques** à celles de votre notebook Jupyter.

## 📋 Étapes de Migration

### 1. Vérification des Fichiers du Modèle

Assurez-vous que ces fichiers sont présents dans le répertoire `model/` :

```
model/
├── best_multimodal_model.pth      # Modèle PyTorch
├── image_transform.pkl            # Transformations d'images
└── saved_tokenizer/               # Tokenizer BERT
    ├── config.json
    ├── tokenizer.json
    ├── tokenizer_config.json
    └── vocab.txt
```

### 2. Installation des Dépendances

```bash
pip install transformers torch torchvision
```

Si l'installation échoue, essayez :
```bash
pip install transformers --no-deps
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```

### 3. Configuration de l'Architecture du Modèle

**CRITIQUE** : L'architecture dans `detector/inference.py` doit correspondre **exactement** à celle de votre notebook.

#### A. Vérifiez la classe `MultimodalFakeNewsModel`

Comparez avec votre notebook et ajustez :

```python
class MultimodalFakeNewsModel(nn.Module):
    def __init__(self, text_model_name='bert-base-uncased', hidden_size=768, num_classes=2, dropout_rate=0.3):
        super().__init__()
        
        # IMPORTANT: Ces paramètres doivent correspondre à votre modèle
        self.text_encoder = AutoModel.from_pretrained(text_model_name)
        self.image_encoder = # ... votre architecture exacte
        self.classifier = # ... votre architecture exacte
```

#### B. Vérifiez les paramètres de configuration

Dans `detector/inference.py`, ajustez ces constantes :

```python
MAX_LENGTH = 512        # Longueur max des tokens (doit correspondre au notebook)
IMAGE_SIZE = 224        # Taille des images (doit correspondre au notebook)
HIDDEN_SIZE = 768       # Taille des features (doit correspondre au notebook)
NUM_CLASSES = 2         # Nombre de classes (Real=0, Fake=1)
```

### 4. Preprocessing du Texte

**CRITIQUE** : Le preprocessing doit être **identique** au notebook.

#### A. Fonction `clean_text()`

Modifiez la fonction pour correspondre exactement à votre notebook :

```python
def clean_text(text):
    """
    IMPORTANT: Cette fonction doit être identique à celle du notebook
    """
    if not text:
        return ""
    
    # Ajustez selon votre notebook :
    text = text.lower().strip()
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'http\S+|www\S+|https\S+', '', text, flags=re.MULTILINE)
    # ... autres transformations de votre notebook
    
    return text
```

#### B. Tokenisation

Vérifiez les paramètres de tokenisation :

```python
encoded = tokenizer(
    cleaned_text,
    max_length=MAX_LENGTH,      # Doit correspondre au notebook
    truncation=True,
    padding='max_length',       # Doit correspondre au notebook
    return_tensors='pt',
    return_attention_mask=True
)
```

### 5. Preprocessing des Images

**CRITIQUE** : Les transformations d'images doivent être identiques.

#### A. Vérifiez `get_image_transforms()`

```python
def get_image_transforms():
    return transforms.Compose([
        transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),  # Taille exacte du notebook
        transforms.ToTensor(),
        transforms.Normalize(
            mean=[0.485, 0.456, 0.406],  # Moyennes ImageNet (vérifiez le notebook)
            std=[0.229, 0.224, 0.225]    # Écarts-types ImageNet (vérifiez le notebook)
        )
    ])
```

### 6. Chargement du Modèle

#### A. Vérifiez la fonction `load_model()`

```python
def load_model():
    # Initialisez avec les MÊMES paramètres que le notebook
    _model = MultimodalFakeNewsModel(
        text_model_name='bert-base-uncased',  # Même modèle BERT
        hidden_size=HIDDEN_SIZE,              # Même taille
        num_classes=NUM_CLASSES,              # Même nombre de classes
        dropout_rate=0.3                      # Même dropout (IMPORTANT!)
    )
    
    # Chargez les poids
    state_dict = torch.load(model_path, map_location='cpu')
    _model.load_state_dict(state_dict, strict=True)  # strict=True pour vérifier
    
    # CRITIQUE: Mode évaluation pour désactiver dropout
    _model.eval()
```

### 7. Fonction de Prédiction

#### A. Vérifiez `predict_fake_news()`

```python
def predict_fake_news(title, content=None, image_path=None):
    # Combinaison du texte EXACTEMENT comme dans le notebook
    text_input = title.strip() if title else ""
    if content and content.strip():
        text_input = f"{text_input} {content.strip()}"  # Format exact du notebook
    
    # Preprocessing identique
    cleaned_text = clean_text(text_input)
    
    # Prédiction avec torch.no_grad() et model.eval()
    model.eval()
    with torch.no_grad():
        logits = model(input_ids=input_ids, attention_mask=attention_mask, image_input=image_tensor)
        probabilities = F.softmax(logits, dim=1)
        
        # Seuil EXACT du notebook
        fake_prob = probabilities[0][1].item()
        is_fake = fake_prob > 0.5  # Même seuil que le notebook
        confidence = max(fake_prob, 1 - fake_prob)  # Même calcul de confiance
```

### 8. Tests de Cohérence

#### A. Exécutez le script de test

```bash
python test_consistency.py
```

#### B. Utilisez l'interface de debug

1. Allez sur http://127.0.0.1:8000/detector/debug/
2. Testez avec les mêmes exemples que votre notebook
3. Comparez les résultats

#### C. Vérifiez les informations du modèle

Allez sur http://127.0.0.1:8000/detector/model-info/ pour vérifier le chargement.

### 9. Validation Finale

#### A. Tests avec vos données

Testez avec les **mêmes exemples** que votre notebook :

```python
# Dans le shell Django (python manage.py shell)
from detector.inference import predict_fake_news

# Test avec un exemple de votre notebook
title = "Votre titre de test"
content = "Votre contenu de test"
is_fake, confidence, debug_info = predict_fake_news(title, content, debug=True)

print(f"Prédiction: {'FAKE' if is_fake else 'REAL'}")
print(f"Confiance: {confidence:.4f}")
print(f"Debug: {debug_info}")
```

#### B. Comparaison des résultats

Les résultats doivent être **identiques** à votre notebook :
- Même prédiction (fake/real)
- Même score de confiance (±0.001)
- Mêmes logits bruts

## 🔧 Dépannage

### Problème : Prédictions différentes

1. **Vérifiez l'architecture** : Chaque couche doit correspondre
2. **Vérifiez le preprocessing** : Même nettoyage de texte
3. **Vérifiez les paramètres** : Même max_length, même normalisation
4. **Vérifiez le mode** : `model.eval()` et `torch.no_grad()`

### Problème : Erreur de chargement du modèle

1. **Vérifiez les chemins** : Fichiers dans le bon répertoire
2. **Vérifiez l'architecture** : Même structure que lors de la sauvegarde
3. **Utilisez `strict=False`** : Si certaines couches ont changé

### Problème : Transformers non disponible

1. **Réinstallez** : `pip install transformers --force-reinstall`
2. **Version spécifique** : `pip install transformers==4.21.0`
3. **Mode offline** : Copiez les fichiers du tokenizer manuellement

## 📊 Métriques de Validation

Une fois la migration terminée, vous devriez obtenir :

- **Cohérence** : 100% des prédictions identiques au notebook
- **Confiance** : Scores identiques (±0.001)
- **Performance** : Temps de prédiction < 2 secondes
- **Stabilité** : Résultats reproductibles

## 🎯 Checklist Finale

- [ ] Architecture du modèle identique au notebook
- [ ] Preprocessing du texte identique
- [ ] Transformations d'images identiques
- [ ] Paramètres de tokenisation identiques
- [ ] Modèle en mode `eval()`
- [ ] Tests de cohérence passés
- [ ] Interface web fonctionnelle
- [ ] API REST fonctionnelle

Une fois tous ces points validés, votre application Django produira des prédictions **exactement identiques** à votre notebook ! 🎉
