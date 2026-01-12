from django.core.management.base import BaseCommand
from main.models import RoomImage


class Command(BaseCommand):
    help = 'Fix duplicate media/ prefix in RoomImage paths'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true', help='Preview changes without saving')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        # Find images with 'media/' prefix in their path
        all_images = RoomImage.objects.all()
        fixed_count = 0
        
        for img in all_images:
            if img.image and img.image.name.startswith('media/'):
                old_path = img.image.name
                new_path = img.image.name[6:]  # Remove 'media/' prefix (6 chars)
                
                self.stdout.write(f'  {old_path} -> {new_path}')
                
                if not dry_run:
                    img.image.name = new_path
                    img.save(update_fields=['image'])
                
                fixed_count += 1
        
        if dry_run:
            self.stdout.write(self.style.WARNING(f'\nDRY RUN: Would fix {fixed_count} images'))
        else:
            self.stdout.write(self.style.SUCCESS(f'\nFixed {fixed_count} images'))
