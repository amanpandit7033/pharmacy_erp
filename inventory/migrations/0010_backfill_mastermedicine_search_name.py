import re
from django.db import migrations


def backfill_search_name(apps, schema_editor):
    if schema_editor.connection.vendor == 'postgresql':
        with schema_editor.connection.cursor() as cursor:
            cursor.execute(
                "UPDATE inventory_mastermedicine "
                "SET search_name = REGEXP_REPLACE(LOWER(TRIM(name)), '[\\s\\-_]+', '', 'g') "
                "WHERE search_name = '' OR search_name IS NULL;"
            )
        return

    MasterMedicine = apps.get_model('inventory', 'MasterMedicine')
    batch = []
    for obj in MasterMedicine.objects.only('id', 'name').iterator(chunk_size=2000):
        obj.search_name = re.sub(r'[\s\-_]+', '', (obj.name or '').strip().lower())
        batch.append(obj)
        if len(batch) >= 2000:
            MasterMedicine.objects.bulk_update(batch, ['search_name'])
            batch.clear()
    if batch:
        MasterMedicine.objects.bulk_update(batch, ['search_name'])


class Migration(migrations.Migration):

    dependencies = [
        ('inventory', '0009_mastermedicine_search_name_and_more'),
    ]

    operations = [
        migrations.RunPython(backfill_search_name, migrations.RunPython.noop),
    ]
