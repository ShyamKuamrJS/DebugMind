import hashlib
import re

from app.parser import parse_file
from app.detector import find_errors


def normalize(message):
    """Replace parts that change (IDs, numbers) with placeholders."""
    msg = re.sub(r"[0-9a-fA-F]{8}-[0-9a-fA-F-]{27}", "<UUID>", message)  # UUIDs
    msg = re.sub(r"\b\d+\.\d+\.\d+\.\d+\b", "<IP>", msg)                 # IP addresses
    msg = re.sub(r"\d+", "<N>", msg)                                     # any number
    return msg


def fingerprint(error):
    """Make a short unique ID from the service + normalized message."""
    text = error["service"] + "|" + normalize(error["message"])
    return hashlib.md5(text.encode()).hexdigest()[:10]


def group_errors(errors):
    """Group identical failures together and count them."""
    groups = {}
    for e in errors:
        fp = fingerprint(e)
        if fp not in groups:
            groups[fp] = {
                "fingerprint": fp,
                "service": e["service"],
                "level": e["level"],
                "pattern": normalize(e["message"]),
                "example": e,                 # keep one full example (for the AI later)
                "count": 0,
                "first_seen": e["timestamp"],
                "last_seen": e["timestamp"],
            }
        groups[fp]["count"] += 1
        groups[fp]["last_seen"] = e["timestamp"]

    # Most frequent failures first
    return sorted(groups.values(), key=lambda g: g["count"], reverse=True)


if __name__ == "__main__":
    errors = find_errors(parse_file("sample_logs/app.log"))
    groups = group_errors(errors)

    for g in groups:
        tag = "🔁 RECURRING" if g["count"] > 1 else "1️⃣  single"
        print(f"\n{tag}  x{g['count']}  [{g['fingerprint']}]")
        print(f"   Service : {g['service']}")
        print(f"   Pattern : {g['pattern']}")
        print(f"   Seen    : {g['first_seen']}  →  {g['last_seen']}")

    print(f"\n{len(errors)} errors → {len(groups)} unique failures")