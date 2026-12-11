"""Tests that execute real queries against PostgreSQL schemas."""

import os

import pytest
from django.contrib.auth.models import Group, User
from django.db import connection, transaction
from django.db.models import Count

from django_fqq.schema import query_schema
from tests.library.models import Author, Book, Tag

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.skipif(
        not os.environ.get("DATABASE_URL"), reason="DATABASE_URL is not set"
    ),
]


@pytest.fixture(autouse=True)
def schemas(db):
    """Create the library tables in schemas "a" and "b".

    DDL is transactional in PostgreSQL, so this is rolled back with the test.
    """
    for schema in ("a", "b"):
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE SCHEMA {schema}")
        with query_schema(schema), connection.schema_editor(atomic=False) as editor:
            for model in (Author, Book, Tag):
                editor.create_model(model)


def _tables(schema):
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname = %s", [schema]
        )
        return {row[0] for row in cursor.fetchall()}


def test_tables_created_in_each_schema():
    expected = {"library_author", "library_book", "library_tag", "library_tag_books"}
    assert _tables("a") == expected
    assert _tables("b") == expected


def test_rows_are_isolated_between_schemas():
    with query_schema("a"):
        Author.objects.create(name="in a")
    with query_schema("b"):
        assert Author.objects.count() == 0
        Author.objects.create(name="in b")
    with query_schema("a"):
        assert list(Author.objects.values_list("name", flat=True)) == ["in a"]
    # No schema set: unqualified names resolve through search_path (public).
    assert Author.objects.count() == 0


def test_crud_and_joins():
    with query_schema("a"):
        author = Author.objects.create(name="Ann")
        Book.objects.bulk_create(
            [Book(title="One", author=author), Book(title="Two", author=author)]
        )
        author.name = "Anne"
        author.save()
        assert Book.objects.filter(author__name="Anne").update(title="Same") == 2
        assert list(
            Author.objects.annotate(n=Count("book")).values_list("name", "n")
        ) == [("Anne", 2)]
        book = Book.objects.select_related("author").first()
        assert book.author.name == "Anne"
        assert Author.objects.all().delete()[0] == 3


def test_many_to_many():
    with query_schema("a"):
        book = Book.objects.create(title="One", author=Author.objects.create(name="A"))
        tag = Tag.objects.create(name="t")
        tag.books.add(book)
        assert list(tag.books.all()) == [book]
        assert Tag.objects.filter(books__title="One").count() == 1
    with query_schema("b"):
        assert Tag.books.through.objects.count() == 0


def test_shared_app_uses_public_schema():
    with query_schema("a"):
        user = User.objects.create(username="u")
        user.groups.add(Group.objects.create(name="g"))
    with query_schema("b"):
        assert User.objects.get().groups.get().name == "g"
    assert User.objects.count() == 1


def test_select_for_update_of():
    with query_schema("a"):
        Book.objects.create(title="One", author=Author.objects.create(name="A"))
        with transaction.atomic():
            books = Book.objects.select_related("author").select_for_update(
                of=("self", "author")
            )
            assert len(books) == 1
