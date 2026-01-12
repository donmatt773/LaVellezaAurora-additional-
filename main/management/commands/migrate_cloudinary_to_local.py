from django.core.management.base import BaseCommand
from django.conf import settings
from django.core.files.base import ContentFile
from urllib.parse import urlparse
import os
import hashlib
import requests

from main.models import RoomImage


class Command(BaseCommand):
    help = 'Download remote (Cloudinary) images to local MEDIA_ROOT and update ImageField paths.'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true', help='Show actions without saving files')
        parser.add_argument('--limit', type=int, help='Maximum number of images to process')
        parser.add_argument('--force', action='store_true', help='Overwrite existing local files')
        parser.add_argument('--skip-existing', action='store_true', default=True, help='Skip if local file already exists')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        limit = options.get('limit')
        force = options['force']
        skip_existing = options['skip_existing']

        qs = RoomImage.objects.all()

        total = qs.count()
        processed = 0
        skipped = 0
        failed = 0

        self.stdout.write(f'Found {total} RoomImage objects. Starting migration...')

        for ri in qs:
            if limit and processed >= limit:
                break

            try:
                # Try to obtain a URL for the image
                try:
                    url = ri.image.url
                except Exception:
                    url = None

                if not url or not str(url).startswith('http'):
                    skipped += 1
                    continue

                parsed = urlparse(url)
                filename = os.path.basename(parsed.path)
                if not filename:
                    # fallback filename from sha1 of url
                    filename = hashlib.sha1(url.encode()).hexdigest() + '.jpg'

                dest_path = os.path.join('room_images', filename)
                local_full_path = os.path.join(settings.MEDIA_ROOT, dest_path)

                if os.path.exists(local_full_path) and not force:
                    if skip_existing:
                        self.stdout.write(f'SKIP (exists): {local_full_path}')
                        skipped += 1
                        continue

                self.stdout.write(f'Processing: {url} -> {dest_path}')

                if dry_run:
                    processed += 1
                    continue

                # download
                resp = requests.get(url, stream=True, timeout=30)
                resp.raise_for_status()
                content = resp.content

                # ensure directory
                os.makedirs(os.path.dirname(local_full_path), exist_ok=True)

                # save via ImageField so storage backend is used
                ri.image.save(dest_path, ContentFile(content), save=False)
                ri.save()

                processed += 1

            except Exception as e:
                failed += 1
                self.stderr.write(f'Failed processing {getattr(ri.image, "name", "<unknown>")}: {e}')

        self.stdout.write('Migration complete')
        self.stdout.write(f'Processed: {processed}  Skipped: {skipped}  Failed: {failed}')
