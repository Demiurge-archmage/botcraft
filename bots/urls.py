from django.urls import path

from . import views

app_name = "bots"

urlpatterns = [
    path("", views.home, name="home"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("bots/new/", views.bot_create, name="bot_create"),
    path("bots/<int:pk>/", views.bot_detail, name="bot_detail"),
    path("bots/<int:pk>/edit/", views.bot_update, name="bot_update"),
    path("bots/<int:pk>/delete/", views.bot_delete, name="bot_delete"),
    path("bots/<int:pk>/blocks/add/", views.block_add, name="block_add"),
    path("blocks/<int:pk>/delete/", views.block_delete, name="block_delete"),
    path("bots/<int:pk>/toggle/", views.bot_toggle, name="bot_toggle"),
    path("bots/<int:pk>/export/", views.bot_export, name="bot_export"),
    path("bots/<int:pk>/broadcasts/", views.broadcast_list, name="broadcast_list"),
    path("blocks/<int:pk>/buttons/add/", views.button_add, name="button_add"),
    path("buttons/<int:pk>/delete/", views.button_delete, name="button_delete"),
]
