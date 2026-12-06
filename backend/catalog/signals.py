from django.contrib.postgres.search import SearchVector
from django.db.models import Value
from django.db.models.signals import m2m_changed, post_save
from django.dispatch import receiver

from .models import Author, Book, BookCopy
from .search import bump_catalog_version


def refresh_vector(book_id):
    # Joined fields are not allowed in UPDATE, so fetch author names first.
    authors = " ".join(Author.objects.filter(books=book_id).values_list("name", flat=True))
    Book.objects.filter(pk=book_id).update(
        search_vector=SearchVector("title", weight="A", config="english")
        + SearchVector(Value(authors), weight="B", config="english")
        + SearchVector("description", weight="C", config="english"))


@receiver(post_save, sender=Book)
def book_saved(sender, instance, **kw):
    refresh_vector(instance.pk)
    bump_catalog_version()


@receiver(m2m_changed, sender=Book.authors.through)
def authors_changed(sender, instance, action, **kw):
    if action.startswith("post") and isinstance(instance, Book):
        refresh_vector(instance.pk)
        bump_catalog_version()


@receiver(post_save, sender=BookCopy)
def copy_saved(sender, instance, **kw):
    bump_catalog_version()
