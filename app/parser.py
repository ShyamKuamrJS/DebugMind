import re

# Pattern that matches: DATE TIME LEVEL [service] message
LOG_PATTERN = re.compile(
    r"(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) "
    r"(?P<level>\w+) "
    r"\[(?P<service>[^\]]+)\] "
    r"(?P<message>.*)"
)


def parse_line(line):
    """Turn one log line into a dictionary. Returns None if it doesn't match."""
    match = LOG_PATTERN.match(line)
    if match:
        return match.groupdict()
    return None


def parse_file(path):
    """Read a whole log file and return a list of parsed entries."""
    entries = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            parsed = parse_line(line.strip())
            if parsed:
                entries.append(parsed)
    return entries


# This part only runs when you run this file directly (for testing)
if __name__ == "__main__":
    results = parse_file("sample_logs/app.log")
    for entry in results:
        print(entry)
    print(f"\nTotal lines parsed: {len(results)}")