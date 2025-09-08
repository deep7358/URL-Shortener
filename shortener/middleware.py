import json, datetime, pathlib

LOG_DIR = pathlib.Path("logs")
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "shortener.log"

class JSONLoggerMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        try:
            record = {
                "ts": datetime.datetime.utcnow().isoformat() + "Z",
                "method": request.method,
                "path": request.path,
                "status": response.status_code,
                "ip": request.META.get("REMOTE_ADDR"),
                "ua": request.META.get("HTTP_USER_AGENT"),
            }
            with open(LOG_FILE, "a") as f:
                f.write(json.dumps(record) + "\n")
        except Exception:
            pass
        return response
