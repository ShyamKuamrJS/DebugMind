import json
import os

from dotenv import load_dotenv

from app.parser import parse_file
from app.detector import find_errors
from app.grouper import group_errors

load_dotenv()  # reads the .env file
API_KEY = os.getenv("GROQ_API_KEY")
MODELS = ["gemini-flash-latest", "gemini-flash-lite-latest"]  # main model, then backup

def build_prompt(group):
    """Create the question we send to the AI."""
    e = group["example"]
    context = "\n".join(f"{c['level']}: {c['message']}" for c in e["context"])
    return f"""You are a senior Site Reliability Engineer. Analyze this software failure.

Service: {group['service']}
Error level: {group['level']}
Error message: {e['message']}
Occurrences: {group['count']} (from {group['first_seen']} to {group['last_seen']})

Log lines just before the error:
{context}

Reply ONLY with valid JSON, no other text, in exactly this format:
{{"root_cause": "short explanation of the most likely cause",
  "confidence": "low or medium or high",
  "category": "database or network or null-reference or memory or config or other",
  "suggested_fix": "concrete steps to fix it",
  "prevention": "how to stop it happening again"}}"""


def analyze_with_ai(group):
    """Ask Groq to analyze the failure (fast + free tier)."""
    from groq import Groq

    client = Groq(api_key=API_KEY, timeout=30)
    print("   🤖 Asking Groq...")
    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{"role": "user", "content": build_prompt(group)}],
        response_format={"type": "json_object"},   # forces a JSON reply
    )
    text = response.choices[0].message.content.strip()
    return json.loads(text)

def analyze_with_rules(group):
    """Simple backup analysis when there is no API key."""
    msg = group["example"]["message"].lower()
    rules = [
        ("timeout", "network", "A dependency (likely the database) is responding too slowly.",
         "Check DB health and slow queries; add retries with backoff.", "Add timeouts, connection pooling and DB monitoring."),
        ("nullpointer", "null-reference", "Code used an object that was null.",
         "Add a null check at the reported line.", "Validate inputs and add unit tests for missing data."),
        ("outofmemory", "memory", "The app ran out of memory.",
         "Increase heap size and look for memory leaks.", "Add memory monitoring and alerts."),
    ]
    for keyword, category, cause, fix, prevent in rules:
        if keyword in msg:
            return {"root_cause": cause, "confidence": "low", "category": category,
                    "suggested_fix": fix, "prevention": prevent}
    return {"root_cause": "Unknown – needs manual investigation.", "confidence": "low",
            "category": "other", "suggested_fix": "Check the logs around this time.",
            "prevention": "Add more detailed logging."}


def analyze(group):
    """Use AI if a key exists, otherwise use the rules. Never crash."""
    if API_KEY:
        try:
            result = analyze_with_ai(group)
            result["source"] = "ai"
            return result
        except Exception as err:
            print(f"   ⚠️ AI failed ({err}), using rules instead")
    result = analyze_with_rules(group)
    result["source"] = "rules"
    return result


if __name__ == "__main__":
    groups = group_errors(find_errors(parse_file("sample_logs/app.log")))
    print("Using AI ✅" if API_KEY else "No API key found – using rules ⚙️")

    for g in groups:
        print(f"\n{'=' * 60}\n🔴 {g['service']}: {g['pattern']}  (x{g['count']})")
        a = analyze(g)
        print(f"   Source     : {a['source']}")
        print(f"   Category   : {a['category']}  ({a['confidence']} confidence)")
        print(f"   Root cause : {a['root_cause']}")
        print(f"   Fix        : {a['suggested_fix']}")
        print(f"   Prevention : {a['prevention']}")