from django.urls import path
from . import api_views

urlpatterns = [
    path("csrf/", api_views.csrf, name="api_csrf"),
    path("register/", api_views.register, name="api_register"),
    path("login/", api_views.login_api, name="api_login"),
    path("logout/", api_views.logout_api, name="api_logout"),
    path("me/", api_views.me, name="api_me"),
]
