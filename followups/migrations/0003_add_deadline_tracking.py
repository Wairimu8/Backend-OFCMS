# Generated migration to add deadline tracking to FollowUpVisit

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('followups', '0002_followupvisit_social_worker_casenote_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='followupvisit',
            name='deadline_date',
            field=models.DateField(blank=True, null=True, help_text='By when should this visit be completed?'),
        ),
        migrations.AlterField(
            model_name='followupvisit',
            name='status',
            field=models.CharField(
                choices=[('Scheduled', 'Scheduled'), ('Completed', 'Completed'), ('Missed', 'Missed'), ('Overdue', 'Overdue')],
                default='Scheduled',
                max_length=20
            ),
        ),
    ]
