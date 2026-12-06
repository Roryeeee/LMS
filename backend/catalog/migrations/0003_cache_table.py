from django.core.management import call_command
from django.db import migrations


def create_cache_table(apps, schema_editor):
    # Creates the table behind DatabaseCache when that cache is configured (no-op for Redis/locmem),
    # so a deploy needs nothing beyond `migrate`. Safe to repeat: existing tables are skipped.
    call_command("createcachetable", database=schema_editor.connection.alias, verbosity=0)


class Migration(migrations.Migration):
    dependencies = [("catalog", "0002_searchterm")]
    operations = [migrations.RunPython(create_cache_table, migrations.RunPython.noop)]
