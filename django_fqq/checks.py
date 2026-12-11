from django.apps import apps
from django.core.checks import Warning


def check_column_table_collisions(app_configs, **kwargs):
    """Warn about columns named like a table.

    The backend recognises tables by name alone, so a column that shares its
    name with any table would be schema-qualified too, producing invalid SQL.
    """
    models = apps.get_models(include_auto_created=True)
    table_names = {model._meta.db_table for model in models}
    warnings = []
    for model in models:
        for field in model._meta.local_concrete_fields:
            if field.column in table_names:
                warnings.append(
                    Warning(
                        f'Column "{field.column}" has the same name as a database '
                        "table. django-fqq will schema-qualify it while a schema "
                        "is active, producing invalid SQL.",
                        hint="Rename the column with db_column.",
                        obj=field,
                        id="django_fqq.W001",
                    )
                )
    return warnings
