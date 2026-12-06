from django.urls import path
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register("staff/books", views.StaffBookViewSet, basename="staff-books")
router.register("staff/branches", views.StaffBranchViewSet, basename="staff-branches")
router.register("staff/copies", views.StaffCopyViewSet, basename="staff-copies")

urlpatterns = [
    path("catalog/books/", views.book_search),
    path("catalog/books/<int:pk>/", views.BookDetail.as_view()),
    path("catalog/books/<int:pk>/copies/", views.BookCopies.as_view()),
    path("catalog/popular-searches/", views.popular),
    path("catalog/stats/", views.stats),
    path("catalog/branches/", views.BranchList.as_view()),
    path("catalog/genres/", views.GenreList.as_view()),
] + router.urls
