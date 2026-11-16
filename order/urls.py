from django.urls import path

from . import views  # the views.py next to this file

urlpatterns = [
    path("", views.menu_selection, name="menu_selection"),  # home page: choose products
    path("payment/", views.payment_page, name="payment"),  # pay with coins, notes or QR
    path("payment-history/", views.payment_history, name="payment_history"),
]