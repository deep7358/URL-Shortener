from django.http import HttpResponse
from django.shortcuts import render
from django.http import JsonResponse, HttpResponseRedirect
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
import json, datetime
import secrets, base64

from .models import ShortURL, Click
from . import utils

@csrf_exempt
def create_short_url(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        data = json.loads(request.body)
    except:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    url = data.get("url")
    validity = data.get("validity", 30)
    shortcode = data.get("shortcode")

    # validate
    normalized = utils.normalize_url(url)
    if not normalized:
        return JsonResponse({"error": "Invalid URL"}, status=400)

    if validity <= 0:
        return JsonResponse({"error": "Validity must be > 0"}, status=400)

    if shortcode:
        if not utils.is_valid_custom_shortcode(shortcode):
            return JsonResponse({"error": "Invalid shortcode"}, status=400)
        if ShortURL.objects.filter(shortcode=shortcode).exists():
            return JsonResponse({"error": "Shortcode already in use"}, status=409)
    else:
        # generate unique shortcode
        while True:
            shortcode = utils.generate_shortcode()
            if not ShortURL.objects.filter(shortcode=shortcode).exists():
                break

    expiry = timezone.now() + datetime.timedelta(minutes=validity)

    short = ShortURL.objects.create(
        shortcode=shortcode,
        original_url=normalized,
        expiry=expiry,
        validity_minutes=validity
    )

    base = request.build_absolute_uri("/")[:-1]
    short_link = f"{base}/{shortcode}"

    return JsonResponse({"shortLink": short_link, "expiry": expiry.isoformat()}, status=201)


def get_stats(request, shortcode):
    try:
        short = ShortURL.objects.get(shortcode=shortcode)
    except ShortURL.DoesNotExist:
        return JsonResponse({"error": "Not found"}, status=404)

    clicks = [
        {
            "timestamp": c.timestamp.isoformat(),
            "source": c.referer or "direct",
            "geo": c.geo,
        }
        for c in short.clicks.all()
    ]

    resp = {
        "shortcode": short.shortcode,
        "originalUrl": short.original_url,
        "createdAt": short.created_at.isoformat(),
        "expiry": short.expiry.isoformat(),
        "totalClicks": short.clicks.count(),
        "clicks": clicks,
    }
    return JsonResponse(resp)


@csrf_exempt
def create_log(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        payload = json.loads(request.body or b"{}")
    except Exception:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    allowed_stacks = {"backend", "frontend"}
    allowed_levels = {"debug", "info", "warn", "error", "fatal"}
    allowed_packages_backend = {"cache","controller","cron_job","db","domain","handler","repository","route","service"}
    allowed_packages_frontend = {"api"}
    allowed_packages_common = {"auth","config","middleware","utils"}

    stack = payload.get("stack")
    level = payload.get("level")
    package = payload.get("package")
    message = payload.get("message")

    missing = [k for k in ["stack","level","package","message"] if not payload.get(k)]
    if missing:
        return JsonResponse({"error": "Missing fields", "fields": missing}, status=400)

    if stack not in allowed_stacks:
        return JsonResponse({"error": "Invalid stack"}, status=400)
    if level not in allowed_levels:
        return JsonResponse({"error": "Invalid level"}, status=400)

    allowed_packages = set()
    allowed_packages |= allowed_packages_common
    if stack == "backend":
        allowed_packages |= allowed_packages_backend
    else:
        allowed_packages |= allowed_packages_frontend

    if package not in allowed_packages:
        return JsonResponse({"error": "Invalid package for stack"}, status=400)

    # Create a mock log entry using helper
    result = utils.log(stack, level, package, message)
    return JsonResponse(result)


def redirect_url(request, shortcode):
    try:
        short = ShortURL.objects.get(shortcode=shortcode)
    except ShortURL.DoesNotExist:
        return JsonResponse({"error": "Not found"}, status=404)

    if short.is_expired():
        return JsonResponse({"error": "Expired"}, status=410)

    Click.objects.create(
        shorturl=short,
        referer=request.META.get("HTTP_REFERER"),
        user_agent=request.META.get("HTTP_USER_AGENT"),
        ip=request.META.get("REMOTE_ADDR"),
        geo=None,  # could integrate GeoIP lookup
    )

    return HttpResponseRedirect(short.original_url)


def home(request):
    return HttpResponse("<h2>URL Shortener Service Running 🚀</h2>")


def shortner_alias(request):
    
    return JsonResponse({
        "error": "Invalid endpoint",
        "hint": "Use POST /shorturls with JSON {url, validity?, shortcode?}",
        "docs": "/shorturls"
    }, status=400)


@csrf_exempt
def register_evaluation(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        payload = json.loads(request.body or b"{}")
    except Exception:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    required_fields = [
        "email",
        "name",
        "mobileNo",
        "githubusername",
        "rollNo",
        "accessCode",
    ]

    missing = [f for f in required_fields if not payload.get(f)]
    if missing:
        return JsonResponse({"error": "Missing fields", "fields": missing}, status=400)

    response = {
        "status": "registered",
        "received": {
            "email": payload.get("email"),
            "name": payload.get("name"),
            "mobileNo": payload.get("mobileNo"),
            "githubusername": payload.get("githubusername"),
            "rollNo": payload.get("rollNo"),
            "accessCode": payload.get("accessCode"),
        },
        "ts": timezone.now().isoformat(),
    }

    return JsonResponse(response, status=201)


@csrf_exempt
def auth_evaluation(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        payload = json.loads(request.body or b"{}")
    except Exception:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    required = [
        "email",
        "name",
        "rollNo",
        "accessCode",
        "clientID",
        "clientSecret",
    ]
    missing = [f for f in required if not payload.get(f)]
    if missing:
        return JsonResponse({"error": "Missing fields", "fields": missing}, status=400)

    # Generate a mock bearer token
    random_bytes = secrets.token_bytes(48)
    access_token = base64.urlsafe_b64encode(random_bytes).decode("utf-8").rstrip("=")

    resp = {
        "token_type": "Bearer",
        "access_token": access_token,
        "issued_at": int(datetime.datetime.utcnow().timestamp()),
        "expires_in": 3600,
    }
    return JsonResponse(resp)