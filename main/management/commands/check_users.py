from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from main.models import CustomUser


class Command(BaseCommand):
    help = 'Check all users in both User and CustomUser tables'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('\n=== Django Users (auth_user table) ==='))
        django_users = User.objects.all()
        if django_users.exists():
            for user in django_users:
                self.stdout.write(f"Username: {user.username}")
                self.stdout.write(f"  Email: {user.email}")
                self.stdout.write(f"  is_staff: {user.is_staff}")
                self.stdout.write(f"  is_superuser: {user.is_superuser}")
                self.stdout.write(f"  is_active: {user.is_active}")
                self.stdout.write("---")
        else:
            self.stdout.write(self.style.WARNING("No Django users found"))
        
        self.stdout.write(self.style.SUCCESS('\n=== Custom Users (main_customuser table) ==='))
        custom_users = CustomUser.objects.all()
        if custom_users.exists():
            for user in custom_users:
                self.stdout.write(f"Username: {user.username}")
                self.stdout.write(f"  Email: {user.email}")
                self.stdout.write(f"  Role: {user.role}")
                self.stdout.write(f"  is_active: {user.is_active}")
                self.stdout.write("---")
        else:
            self.stdout.write(self.style.WARNING("No custom users found"))
