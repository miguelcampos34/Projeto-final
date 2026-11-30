from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("login", views.login_view, name="login"),
    path("logout", views.logout_view, name="logout"),
    path("register", views.register, name="register"),
    path("create", views.create_tournament, name="create_tournament"),
    path("tournament/<int:tournament_id>", views.tournament_detail, name="tournament_detail"),
    path("tournament/<int:tournament_id>/add_player", views.add_player, name="add_player"),
    path("tournament/<int:tournament_id>/next_round", views.next_round, name="next_round"),
    path("tournament/<int:match_id>/update_match", views.update_match, name="update_match"),
    path("contact", views.contact, name="contact"),
]