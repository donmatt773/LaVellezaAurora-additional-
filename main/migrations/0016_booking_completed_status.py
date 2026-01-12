# Generated migration for adding 'completed' status to Booking model

from django.db import migrations, models

class Migration(migrations.Migration):

    dependencies = [
        ('main', '0015_booking_total_payment'),
    ]

    operations = [
        migrations.AlterField(
            model_name='booking',
            name='status',
            field=models.CharField(
                choices=[
                    ('pending', 'Pending'),
                    ('accepted', 'Accepted'),
                    ('completed', 'Completed'),
                    ('denied', 'Denied'),
                ],
                default='pending',
                max_length=20
            ),
        ),
    ]
