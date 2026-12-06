from django.urls import path
from . import views

urlpatterns = [
    path("staff/checkout/", views.CheckoutView.as_view()),
    path("staff/return/", views.ReturnView.as_view()),
    path("staff/dashboard/", views.DashboardView.as_view()),
    path("staff/members/<int:pk>/loans/", views.MemberLoans.as_view()),
    path("staff/overdue/", views.OverdueLoans.as_view()),
    path("me/loans/", views.MyLoans.as_view()),
    path("me/loans/<int:pk>/renew/", views.MyLoanRenew.as_view()),
    path("staff/loans/<int:pk>/renew/", views.StaffLoanRenew.as_view()),
    path("me/reservations/", views.MyReservations.as_view()),
    path("me/reservations/<int:pk>/cancel/", views.MyReservationCancel.as_view()),
    path("staff/reservations/", views.StaffReservations.as_view()),
    path("staff/reservations/<int:pk>/approve/", views.StaffReservationApprove.as_view()),
    path("staff/reservations/<int:pk>/reject/", views.StaffReservationReject.as_view()),
    path("staff/reservations/<int:pk>/cancel/", views.StaffReservationCancel.as_view()),
]
