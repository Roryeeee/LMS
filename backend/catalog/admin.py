from django.contrib import admin
from .models import Author, Book, BookCopy, Branch, Genre

for m in (Author, Book, BookCopy, Branch, Genre):
    admin.site.register(m)
