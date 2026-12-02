import re
from django.db import migrations


def backfill_medicine_search_name(apps, schema_editor):
    Medicine = apps.get_model('inventory', 'Medicine')
    batch = []
    for obj in Medicine.objects.only('id', 'name').iterator(chunk_size=1000):
        obj.search_name = re.sub(r'[\s\-_]+', '', (obj.name or '').strip().lower())
        batch.append(obj)
        if len(batch) >= 1000:
            Medicine.objects.bulk_update(batch, ['search_name'])
            batch.clear()
    if batch:
        Medicine.objects.bulk_update(batch, ['search_name'])


def reverse_backfill_medicine_search_name(apps, schema_editor):
    Medicine = apps.get_model('inventory', 'Medicine')
    Medicine.objects.update(search_name='')


class Migration(migrations.Migration):

    dependencies = [
        ('inventory', '0013_medicine_search_name'),
    ]

    operations = [
        migrations.RunPython(backfill_medicine_search_name, reverse_backfill_medicine_search_name),
    ]
