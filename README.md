# django-fqq

[![Tests](https://github.com/apricotdotcool/django-fqq/actions/workflows/tests.yml/badge.svg)](https://github.com/apricotdotcool/django-fqq/actions/workflows/tests.yml)

Generate schema-prefixed table names with the Django ORM.

django-fqq provides a custom database backend that wraps Django's built-in PostgreSQL backend. It overrides `quote_name` to prepend the active schema to table names — so `"my_table"` becomes `"my_schema"."my_table"` automatically. No changes to your models or queries required.

django-fqq does not modify queries if `set_schema` has not been called or has been set to a falsy value (e.g. None or "").

## Installation

```bash
pip install django-fqq
```

## Configuration

### 1. Set the database backend

```python
DATABASES = {
    "default": {
        "ENGINE": "django_fqq.backend",
        "NAME": "your_db",
        # ... other options
    }
}
```

If you need a custom database backend you can either inherit from `django_fqq.backend.base.DatabaseWrapper` or set `ops_class = DatabaseOperations` from `django_fqq.backend.operations.DatabaseOperations` in your DatabaseWrapper.

### 2. Add the app

```python
INSTALLED_APPS = [
    # ...
    "django_fqq",
]
```

### 3. Configure shared apps (optional)

Apps listed in `FQQ_SHARED_APPS` (by app label) will always use the `public` schema, regardless of the active schema.

```python
FQQ_SHARED_APPS = ["auth", "contenttypes"]
```

### 4. Add the middleware (optional)

The middleware provides very basic routing of requests to a specific database schema. For a more robust solution that handles migrations and other functionality, check out [django-tenants](https://pypi.org/project/django-tenants/).

```python
MIDDLEWARE = [
    "django_fqq.middleware.SchemaMiddleware",
    # ...
]
```

Subclass `SchemaMiddleware` and override `_get_schema(request)` to resolve the schema from the request (e.g. from subdomain, header, or URL).

## Usage

### Setting the schema manually

```python
from django_fqq.schema import set_schema, clear_schema

set_schema("my_schema")
# All queries now target the "my_schema" schema
# ...
clear_schema()
```

### In a middleware or view

```python
from django_fqq.middleware import SchemaMiddleware

class MySchemaMiddleware(SchemaMiddleware):
    def _get_schema(self, request):
        host = request.get_host().split(".")[0]
        return host
```

### Using a context manager

`query_schema` sets the schema for the duration of a block and restores the previous state on exit.

```python
from django_fqq.schema import query_schema

with query_schema("my_schema"):
    # All queries target "my_schema"
    ...
# Schema is restored to its previous value (or cleared if none was set)
```

Nesting is supported — each level restores the schema that was active before it:

```python
from django_fqq.schema import set_schema, query_schema

set_schema("schema_a")

with query_schema("schema_b"):
    # queries target "schema_b"
    with query_schema("schema_c"):
        # queries target "schema_c"
        ...
    # back to "schema_b"

# back to "schema_a"
```

### Context-safe

Schema state is stored in a `ContextVar`, so it's safe across concurrent async requests and threads.

## Limitations

- **PostgreSQL only.** The backend wraps Django's built-in PostgreSQL backend.
- **Schemas and tables are not created for you.** django-fqq only changes the names in generated SQL. DDL from the schema editor is qualified too, but `migrate` is not schema-aware: it tracks applied migrations and inspects existing tables through the connection's `search_path`. Use [django-tenants](https://pypi.org/project/django-tenants/) if you need per-schema migrations.
- **Raw SQL is not rewritten.** `Model.objects.raw()`, `cursor.execute()`, and `RawSQL` fragments are passed through as written.
- **Tables are recognised by name.** Any identifier that matches a model's table name is qualified, so a column or annotation alias with the same name as a table produces invalid SQL while a schema is active. Colliding columns are reported by the `django_fqq.W001` system check; rename them with `db_column`.
- **Schema names are not checked against the database.** They are quoted and escaped as identifiers, but a name derived from a request (subdomain, header, URL) should still be checked against your list of known schemas before calling `set_schema`.

## Development

Requires Python 3.12+ and Django 4.2+. Tested against Django 4.2, 5.2, 6.0, and 6.1.

```bash
uv sync
uv run pytest
```

Most tests only inspect generated SQL. Tests that run real queries are skipped unless `DATABASE_URL` points at a PostgreSQL database you can create a test database on:

```bash
DATABASE_URL=postgres://postgres:postgres@localhost:5432/test_fqq uv run pytest
uv run tox  # all supported Django versions
```

## License

MIT
