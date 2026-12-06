from rest_framework import serializers
from rest_framework.exceptions import APIException
from django.db import transaction

from .models import Author, Book, BookCopy, Branch, Genre


class BookSerializer(serializers.ModelSerializer):
    authors = serializers.SlugRelatedField(many=True, slug_field="name", read_only=True)
    genres = serializers.SlugRelatedField(many=True, slug_field="name", read_only=True)
    available_copies = serializers.IntegerField(read_only=True)
    total_copies = serializers.IntegerField(read_only=True)

    class Meta:
        model = Book
        fields = ["id", "title", "isbn", "authors", "genres", "description", "published_year",
                  "available_copies", "total_copies"]


class HoldConflict(APIException):
    status_code = 409
    default_detail = "This copy is held for a member. Release the reservation first."
    default_code = "held"


class CopySerializer(serializers.ModelSerializer):
    branch_name = serializers.CharField(source="branch.name", read_only=True)
    book_title = serializers.CharField(source="book.title", read_only=True)

    class Meta:
        model = BookCopy
        fields = ["id", "book", "book_title", "barcode", "branch", "branch_name", "condition_notes", "status"]

    def validate(self, attrs):
        new, copy = attrs.get("status"), self.instance
        reserved = BookCopy.Status.RESERVED
        if new == reserved and (copy is None or copy.status != reserved):
            raise serializers.ValidationError({"status": "Reserved is set by approving a reservation request."})
        if copy and copy.status == reserved and new and new != reserved and copy.reservations.filter(status="approved").exists():
            raise HoldConflict()
        return attrs


class BranchSerializer(serializers.ModelSerializer):
    copy_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Branch
        fields = ["id", "name", "address", "copy_count"]


class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ["id", "name"]


class NameListField(serializers.ListField):
    """Reads as a list of names from a related manager; writes as a list of strings."""
    child = serializers.CharField()

    def to_representation(self, value):
        items = value.all() if hasattr(value, "all") else value
        return [i.name if hasattr(i, "name") else str(i) for i in items]


class StaffBookSerializer(serializers.ModelSerializer):
    """Authors and genres are written as lists of names and created on demand."""
    authors = NameListField(allow_empty=False)
    genres = NameListField(required=False)

    class Meta:
        model = Book
        fields = ["id", "title", "isbn", "authors", "genres", "description", "published_year"]

    @staticmethod
    def _names(values):
        return [v.strip() for v in values if v.strip()]

    def _apply(self, book, authors, genres):
        if authors is not None:
            book.authors.set([Author.objects.get_or_create(name=n)[0] for n in self._names(authors)])
        if genres is not None:
            book.genres.set([Genre.objects.get_or_create(name=n)[0] for n in self._names(genres)])

    @transaction.atomic
    def create(self, validated):
        authors, genres = validated.pop("authors"), validated.pop("genres", [])
        book = Book.objects.create(**validated)
        self._apply(book, authors, genres)
        return book

    @transaction.atomic
    def update(self, book, validated):
        authors, genres = validated.pop("authors", None), validated.pop("genres", None)
        for k, v in validated.items():
            setattr(book, k, v)
        book.save()
        self._apply(book, authors, genres)
        return book
