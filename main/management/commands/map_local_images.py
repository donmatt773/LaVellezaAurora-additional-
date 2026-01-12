from django.core.management.base import BaseCommand
from django.conf import settings
from main.models import RoomImage
import os
import re


class Command(BaseCommand):
    help = 'Map RoomImage DB records to actual local files by matching base names'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true', help='Preview changes without saving')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        # Get all local files
        media_dir = os.path.join(settings.MEDIA_ROOT, 'room_images')
        if not os.path.exists(media_dir):
            self.stdout.write(self.style.ERROR(f'Directory not found: {media_dir}'))
            return
        
        local_files = os.listdir(media_dir)
        self.stdout.write(f'Found {len(local_files)} local files')
        
        # Build a mapping of base names to actual files
        base_to_file = {}
        for fname in local_files:
            # Extract base name (remove extensions, -_Copy patterns, and Django/Cloudinary suffixes)
            base = fname
            # Remove extension
            base = re.sub(r'\.[^.]+$', '', base)
            # Remove Django suffixes like _XyRBAKV
            base = re.sub(r'_[a-zA-Z0-9]{7}$', '', base)
            # Remove -_Copy patterns
            base = re.sub(r'(_-_Copy.*|_Copy.*|\s-\sCopy.*)$', '', base)
            
            if base not in base_to_file:
                base_to_file[base] = fname
        
        # Process all RoomImage records
        fixed = 0
        not_found = 0
        
        for img in RoomImage.objects.all():
            if not img.image:
                continue
                
            current_name = img.image.name
            # Get just the filename
            current_file = os.path.basename(current_name)
            
            # Check if it exists
            full_path = os.path.join(media_dir, current_file)
            if os.path.exists(full_path):
                continue  # File exists, no need to fix
            
            # Try to find matching local file
            base = current_file
            # Remove extension
            base = re.sub(r'\.[^.]+$', '', base)
            # Remove Cloudinary suffixes like _g7mh9i, _tjtpuk
            base = re.sub(r'_[a-z0-9]{6}$', '', base)
            # Remove Django suffixes like _XyRBAKV
            base = re.sub(r'_[a-zA-Z0-9]{7}$', '', base)
            # Remove -_Copy patterns
            base = re.sub(r'(_-_Copy.*|_Copy.*|\s-\sCopy.*)$', '', base)
            
            if base in base_to_file:
                new_file = base_to_file[base]
                new_path = f'room_images/{new_file}'
                
                self.stdout.write(f'  {current_name} -> {new_path}')
                
                if not dry_run:
                    img.image.name = new_path
                    img.save(update_fields=['image'])
                
                fixed += 1
            else:
                self.stdout.write(self.style.WARNING(f'  No match for: {current_file}'))
                not_found += 1
        
        if dry_run:
            self.stdout.write(self.style.WARNING(f'\nDRY RUN: Would fix {fixed}, {not_found} not found'))
        else:
            self.stdout.write(self.style.SUCCESS(f'\nFixed {fixed} images, {not_found} not found'))
