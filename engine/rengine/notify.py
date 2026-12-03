"""Phone/desktop notifications for the 'notify' action.

v1 supports ntfy (free, no account) and Pushover. Both are a single HTTP POST,
so no extra Python dependency is needed. Email is a planned Tier-2 addition.
"""
import json
import urllib.request


def _post(url, data=None, headers=None, timeout=6):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status


def send(settings_notify, service, message, title=None, extra=None):
    """Send one notification. `settings_notify` is config.settings.notify.

    Returns (ok: bool, detail: str).
    """
    extra = extra or {}
    try:
        if service == "ntfy":
            s = settings_notify.get("ntfy", {})
            server = (s.get("server") or "https://ntfy.sh").rstrip("/")
            topic = extra.get("topic") or s.get("topic") or ""
            if not topic:
                return False, "ntfy topic not configured"
            headers = {}
            if title:
                headers["Title"] = title
            status = _post(f"{server}/{topic}", data=message.encode("utf-8"), headers=headers)
            return (200 <= status < 300), f"ntfy HTTP {status}"

        if service == "pushover":
            s = settings_notify.get("pushover", {})
            token = extra.get("token") or s.get("token") or ""
            user = extra.get("user") or s.get("user") or ""
            if not token or not user:
                return False, "pushover token/user not configured"
            body = urllib_form({"token": token, "user": user,
                                "message": message, "title": title or "Recipes"})
            status = _post("https://api.pushover.net/1/messages.json",
                           data=body, headers={"Content-Type": "application/x-www-form-urlencoded"})
            return (200 <= status < 300), f"pushover HTTP {status}"

        return False, f"unknown notify service '{service}'"
    except Exception as e:
        return False, f"{service} failed: {e}"


def urllib_form(d):
    import urllib.parse
    return urllib.parse.urlencode(d).encode("utf-8")
