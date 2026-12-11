"""Lägger rättningens detaljer (varje uppgift med meddelande) i en check run som heter "detaljer".

Lärarpanelen läser den och sparar elevens felmeddelanden och när varje uppgift blev klar.
Körs av autorättningen:  python3 .github/scripts/publicera_detaljer.py detaljer.json
Behöver GH_TOKEN, GITHUB_REPOSITORY och GITHUB_SHA. Ett fel här påverkar aldrig rättningen.
"""
import json
import os
import sys
import urllib.error
import urllib.request

MAX_TECKEN = 60000  # GitHub tillåter 65 535 tecken i output.text


def komprimera(data):
    """Gör texten kortare tills den får plats: kortare meddelanden, sedan bara de röda uppgifternas."""
    for langd in (300, 150, 80, 0):
        for o in data.get("ovningar", []):
            for t in o.get("tester", []):
                t["meddelande"] = t.get("meddelande", "")[:langd]
        text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        if len(text) <= MAX_TECKEN:
            return text
    return text[:MAX_TECKEN]


def main():
    try:
        with open(sys.argv[1], encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, IndexError, json.JSONDecodeError) as fel:
        print(f"Hittar inga detaljer: {fel}")
        return
    tester = [t for o in data.get("ovningar", []) for t in o.get("tester", [])]
    klara = sum(1 for t in tester if t.get("ok"))
    kropp = {
        "name": "detaljer",
        "head_sha": os.environ["GITHUB_SHA"],
        "status": "completed",
        "conclusion": "neutral",
        "output": {
            "title": f"{klara}/{len(tester)} uppgifter klara",
            "summary": "Varje uppgift med meddelande, för lärarpanelen. Påverkar inte rättningen.",
            "text": komprimera(data),
        },
    }
    api = os.environ.get("GITHUB_API_URL", "https://api.github.com")
    fraga = urllib.request.Request(
        f"{api}/repos/{os.environ['GITHUB_REPOSITORY']}/check-runs",
        data=json.dumps(kropp).encode(),
        method="POST",
        headers={
            "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(fraga, timeout=30) as svar:
            print(f"Detaljer publicerade ({svar.status}).")
    except (urllib.error.URLError, OSError) as fel:
        print(f"Kunde inte publicera detaljerna (påverkar inte rättningen): {fel}")


if __name__ == "__main__":
    main()
