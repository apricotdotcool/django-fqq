import dj_database_url
import django
from django.conf import settings


def pytest_configure():
    # Most tests only inspect generated SQL and never connect. Tests in
    # test_database.py run real queries and are skipped unless DATABASE_URL
    # is set.
    settings.configure(
        DATABASES={
            "default": dj_database_url.config(
                default="postgres:///test_fqq", engine="django_fqq.backend"
            )
        },
        INSTALLED_APPS=[
            "django.contrib.contenttypes",
            "django.contrib.auth",
            "django_fqq",
            "tests.library",
        ],
        DEFAULT_AUTO_FIELD="django.db.models.BigAutoField",
        FQQ_SHARED_APPS=["auth"],
    )
    django.setup()
