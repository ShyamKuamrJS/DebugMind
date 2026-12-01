from app.parser import parse_file

# Which log levels count as a problem
ERROR_LEVELS = {"ERROR", "CRITICAL", "FATAL"}


def find_errors(entries, context_size=3):
    """Return every error, plus the few log lines that came right before it."""
    errors = []
    for i, entry in enumerate(entries):
        if entry["level"] in ERROR_LEVELS:
            start = max(0, i - context_size)   # don't go below line 0
            error = dict(entry)                 # copy the entry
            error["context"] = entries[start:i] # lines just before it
            errors.append(error)
    return errors


if __name__ == "__main__":
    entries = parse_file("sample_logs/app.log")
    errors = find_errors(entries)

    for e in errors:
        print(f"\n🔴 [{e['level']}] {e['service']}: {e['message']}")
        print("   Context before it:")
        for c in e["context"]:
            print(f"     - {c['level']}: {c['message']}")

    print(f"\nFound {len(errors)} errors out of {len(entries)} lines")