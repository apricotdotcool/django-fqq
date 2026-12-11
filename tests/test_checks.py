from django.db import models

from django_fqq.checks import check_column_table_collisions


def test_no_warnings_for_ordinary_models():
    assert check_column_table_collisions(None) == []


def test_warns_when_column_is_named_like_a_table():
    class Shelf(models.Model):
        library_book = models.CharField(max_length=10)

        class Meta:
            app_label = "library"

    try:
        warnings = check_column_table_collisions(None)
    finally:
        from django.apps import apps

        del apps.all_models["library"]["shelf"]
        apps.clear_cache()

    assert [w.id for w in warnings] == ["django_fqq.W001"]
    assert warnings[0].obj is Shelf._meta.get_field("library_book")
