from django.urls import path

from . import views

app_name = "payments"

urlpatterns = [
    path("plans/", views.plans, name="plans"),
    path("checkout/<slug:slug>/", views.checkout, name="checkout"),
    path("success/", views.success, name="success"),
]
