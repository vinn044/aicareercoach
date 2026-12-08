import json
from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST
from django.db import IntegrityError, transaction

from .forms import RegistrationForm

def user_data(user):
    return {
        "id": user.pk,
        "username": user.username,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
    }

def read_json(request):
    if request.content_type != "application/json":
        return None
    try:
        data = json.loads(request.body)
        if not isinstance(data, dict):
            raise ValueError()
        return data
    except (ValueError, UnicodeDecodeError):
        return None


@require_GET
@ensure_csrf_cookie
def csrf(request):
    return JsonResponse({"detail": "CSRF cookie initialized.", "csrfToken": get_token(request)})

@require_GET
def me(request):
    if not request.user.is_authenticated:
        return JsonResponse(
            {"authenticated": False, "user": None},
            status=401,
        )
    return JsonResponse({
        "authenticated": True,
        "user": user_data(request.user),
    })

@require_POST
def register(request):
    data = read_json(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON."}, status=400)

    if request.user.is_authenticated:
        return JsonResponse(
            {"error": "Already signed in."}, status=400
        )

    form = RegistrationForm(data)
    if not form.is_valid():
        return JsonResponse(
            {"errors": form.errors.get_json_data()},
            status=400,
        )

    try:
        with transaction.atomic():
            user = form.save()
    except IntegrityError:
        return JsonResponse(
            {"error": "Unable to create this account."},
            status=400,
        )

    login(request, user)

    return JsonResponse({
        "authenticated": True,
        "user": user_data(user),
    }, status=201)

@require_POST
def login_api(request):
    data = read_json(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON."}, status=400)

    username = data.get("username")
    password = data.get("password")

    if not isinstance(username, str) or not isinstance(password, str):
        return JsonResponse(
            {"error": "Invalid credentials."}, status=400
        )

    user = authenticate(
        request, username=username, password=password
    )

    if user is None:
        return JsonResponse(
            {"error": "Invalid username or password."},
            status=401,
        )

    login(request, user)
    return JsonResponse({
        "authenticated": True,
        "user": user_data(user),
    })

@require_POST
def logout_api(request):
    logout(request)
    return JsonResponse({"authenticated": False})
