import django.contrib.postgres.indexes
import django.db.models.functions.text
from django.contrib.postgres.operations import AddIndexConcurrently
from django.db import migrations


class Migration(migrations.Migration):
    atomic = False

    dependencies = [
        ('inventory', '0014_backfill_medicine_search_name'),
    ]

    operations = [
        AddIndexConcurrently(
            model_name='medicine',
            index=django.contrib.postgres.indexes.GinIndex(fields=['search_name'], name='store_med_search_name_gin', opclasses=['gin_trgm_ops']),
        ),
        AddIndexConcurrently(
            model_name='medicine',
            index=django.contrib.postgres.indexes.GinIndex(django.contrib.postgres.indexes.OpClass(django.db.models.functions.text.Upper('generic_name'), name='gin_trgm_ops'), name='store_med_gen_upper_gin'),
        ),
    ]
