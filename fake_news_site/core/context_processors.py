"""
Context processors for the core application.
"""

def site_info(request):
    """
    Add site-wide information to template context.
    """
    return {
        'site_name': 'FakeNewsDetection',
        'site_description': 'Détection multimodale de fake news',
        'site_version': '1.0.0',
    }
