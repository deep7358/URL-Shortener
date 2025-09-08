from django.urls import path
from . import views

urlpatterns = [
        path("", views.home, name="home"), 
    path("shorturls", views.create_short_url, name="create"),
    path("shorturls/", views.create_short_url, name="create-slash"),
    path("shorturls/<str:shortcode>", views.get_stats, name="stats"),
    path("shorturls/<str:shortcode>/", views.get_stats, name="stats-slash"),
    path("evaluation-service/register", views.register_evaluation, name="register"),
    path("evaluation-service/auth", views.auth_evaluation, name="auth"),
    path("evaluation-service/logs", views.create_log, name="logs"),
    # Common typo alias for convenience (must be before catch-all)
    path("shortner", views.shortner_alias, name="shortner-alias"),
    path("<str:shortcode>", views.redirect_url, name="redirect"),
]
