"""
Forms for the detector application.
"""
from django import forms
from .models import Article, TrainingJob


class ArticleForm(forms.ModelForm):
    """
    Form for creating/editing articles.
    """
    class Meta:
        model = Article
        fields = ['title', 'content', 'image']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Entrez le titre de l\'article (obligatoire)',
                'required': True
            }),
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 8,
                'placeholder': 'Entrez le contenu de l\'article (optionnel)'
            }),
            'image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            })
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['title'].help_text = 'Le titre est obligatoire pour l\'analyse.'
        self.fields['content'].help_text = 'Le contenu textuel est optionnel mais améliore la précision.'
        self.fields['image'].help_text = 'L\'image est optionnelle mais permet une analyse multimodale.'

    def clean_title(self):
        title = self.cleaned_data.get('title')
        if not title or not title.strip():
            raise forms.ValidationError('Le titre est obligatoire.')
        return title.strip()

    def clean(self):
        cleaned_data = super().clean()
        content = cleaned_data.get('content')
        image = cleaned_data.get('image')
        
        # At least title is required, content and image are optional
        if not content and not image:
            # This is fine, we can analyze with just the title
            pass
        
        return cleaned_data


class TrainingJobForm(forms.ModelForm):
    """
    Form for creating training jobs.
    """
    class Meta:
        model = TrainingJob
        fields = ['dataset_file']
        widgets = {
            'dataset_file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.csv,.json,.xlsx'
            })
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['dataset_file'].help_text = (
            'Uploadez un fichier CSV, JSON ou Excel contenant les données d\'entraînement. '
            'Le fichier doit contenir les colonnes : title, content, image_path, label.'
        )

    def clean_dataset_file(self):
        dataset_file = self.cleaned_data.get('dataset_file')
        if dataset_file:
            # Check file extension
            allowed_extensions = ['.csv', '.json', '.xlsx']
            file_extension = dataset_file.name.lower().split('.')[-1]
            if f'.{file_extension}' not in allowed_extensions:
                raise forms.ValidationError(
                    'Format de fichier non supporté. '
                    'Utilisez CSV, JSON ou Excel (.xlsx).'
                )
            
            # Check file size (max 100MB)
            if dataset_file.size > 100 * 1024 * 1024:
                raise forms.ValidationError(
                    'Le fichier est trop volumineux. Taille maximale : 100MB.'
                )
        
        return dataset_file
