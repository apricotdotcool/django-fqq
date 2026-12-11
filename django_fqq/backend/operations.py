from django.db.backends.postgresql.operations import (
    DatabaseOperations as PostgresqlDatabaseOperations,
)

from django_fqq.schema import get_schema


class DatabaseOperations(PostgresqlDatabaseOperations):
    _table_names: set[str] = set()
    _shared_table_names: set[str] = set()

    def quote_name(self, name):

        schema = get_schema()
        if not schema:
            return super().quote_name(name)

        if name.startswith('"'):
            return name

        if "." in name:
            parts = name.split(".")
            quote = super().quote_name
            return ".".join(quote(part) for part in parts)

        if name in self._table_names:
            if name in self._shared_table_names:
                schema = "public"
            # Escape embedded quotes so a schema name can never break out of
            # the identifier.
            quoted_schema = '"' + schema.replace('"', '""') + '"'
            return quoted_schema + "." + super().quote_name(name)

        return super().quote_name(name)

    def for_update_sql(self, nowait=False, skip_locked=False, of=(), no_key=False):
        # PostgreSQL rejects schema-qualified names in FOR UPDATE OF; it wants
        # the bare table name (or alias) as it appears in the FROM clause.
        of = tuple(_strip_schema(name) for name in of)
        return super().for_update_sql(
            nowait=nowait, skip_locked=skip_locked, of=of, no_key=no_key
        )


def _strip_schema(quoted_name):
    _, sep, table = quoted_name.rpartition('"."')
    return '"' + table if sep else quoted_name
