"""
Management command to create default admin user.
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.conf import settings


class Command(BaseCommand):
    help = 'Create default admin user if it does not exist'

    def handle(self, *args, **options):
        username = getattr(settings, 'DEFAULT_ADMIN_USERNAME', 'admin')
        password = getattr(settings, 'DEFAULT_ADMIN_PASSWORD', 'admin')
        email = getattr(settings, 'DEFAULT_ADMIN_EMAIL', 'admin@fakenews.local')

        if User.objects.filter(username=username).exists():
            self.stdout.write(
                self.style.WARNING(f'Admin user "{username}" already exists')
            )
        else:
            User.objects.create_superuser(
                username=username,
                email=email,
                password=password
            )
            self.stdout.write(
                self.style.SUCCESS(f'Successfully created admin user "{username}"')
            )
            self.stdout.write(
                self.style.SUCCESS(f'Login credentials: {username}/{password}')
            )
