# Automatisering med Python

Läs först [Python för nätverk](python-natverk.md).

Allt du gör för hand i terminalen kan ett program göra åt dig: kontrollera att tjänster lever, starta om det som har kraschat,
samla siffror och larma när något går fel. Det är så drift fungerar i stora system, och så rättas den här kursen.

## 1. Filer och JSON

```python
import json

with open("tjanster.json", encoding="utf-8") as f:
    tjanster = json.load(f)               # JSON-fil -> listor och dicts

with open("rapport.json", "w", encoding="utf-8") as f:
    json.dump(resultat, f, ensure_ascii=False, indent=2)   # tillbaka till fil, med å, ä och ö

text = json.dumps({"typ": "hej"})         # dict -> text
data = json.loads('{"typ": "hej"}')       # text -> dict
```

| JSON | Python |
|---|---|
| `{"a": 1}` | `dict` |
| `[1, 2]` | `list` |
| `"text"` | `str` |
| `1`, `1.5` | `int`, `float` |
| `true`, `false`, `null` | `True`, `False`, `None` |

## 2. Köra andra program: subprocess

```python
import subprocess

p = subprocess.run(["docker", "ps", "-a", "--format", "{{json .}}"], capture_output=True, text=True)
p.returncode            # 0 = lyckades
p.stdout                # det programmet skrev ut
p.stderr                # felmeddelanden
```

Skriv kommandot som en **lista**, inte en sträng. Då kan ett namn med mellanslag eller konstiga tecken aldrig bli ett annat kommando.

Många program kan skriva ut **JSON** i stället för tabeller, så att andra program kan läsa dem: `docker ps --format "{{json .}}"`,
`docker inspect`, `docker compose config --format json`.

## 3. Program med argument och avslutningskod

```python
import sys

fil = sys.argv[1] if len(sys.argv) > 1 else "tjanster.json"   # python halsokontroll.py minfil.json
...
sys.exit(0 if allt_ok else 1)
```

**Avslutningskoden** talar om för den som startade programmet om det gick bra: `0` = ja, allt annat = nej.

```powershell
python halsokontroll.py
$LASTEXITCODE                 # PowerShell
```

GitHub Actions, Docker `healthcheck` och schemalagda jobb läser avslutningskoden för att veta om något gick fel.

## 4. Mäta tid

```python
import time

start = time.perf_counter()
...                                            # det som ska mätas
ms = (time.perf_counter() - start) * 1000
```

## 5. API:er

Ett **API** är en adress som svarar med data (oftast JSON) i stället för en webbsida. Prometheus, Grafana, GitHub och Docker har API:er.

```python
import urllib.parse, urllib.request, json

uttryck = 'sum(rate(chatt_meddelanden_totalt[1m]))'
url = "http://localhost:9090/api/v1/query?query=" + urllib.parse.quote(uttryck)   # URL-koda!
with urllib.request.urlopen(url, timeout=5) as svar:
    data = json.load(svar)
for r in data["data"]["result"]:
    print(r["metric"], float(r["value"][1]))
```

**URL-kodning** gör om tecken som inte får stå i en adress: `{` blir `%7B`, mellanslag `%20`.

## 6. Chattboten

Boten i övning 19 ansluter till chatten med **WebSocket**, med biblioteket [`websockets`](https://websockets.readthedocs.io/)
(`pip install websockets`). Den använder `asyncio`: programmet kan vänta på flera saker samtidigt utan trådar.

```python
import asyncio, json, websockets

async def main():
    async with websockets.connect("ws://chattserver:3000") as ws:          # anslut
        await ws.send(json.dumps({"typ": "hej", "namn": "Bot"}))           # skicka
        async for data in ws:                                              # vänta på nästa meddelande, om och om igen
            m = json.loads(data)
            if m.get("typ") == "meddelande" and m.get("text") == "!tid":
                await ws.send(json.dumps({"typ": "meddelande", "namn": "Bot", "text": "Klockan är ..."}))

asyncio.run(main())
```

- `async def` är en funktion som kan **vänta** (`await`) utan att stoppa hela programmet.
- `async for data in ws` väntar på varje nytt meddelande.
- Boten måste **ignorera sina egna meddelanden**, annars kan den svara sig själv i all oändlighet.
- Dela upp koden: **vad** boten svarar (`kommandon.py`, vanliga funktioner som är lätta att testa) och **hur** den pratar med
  chatten (`bot.py`). Det gör att du kan testa svaren utan att starta chatten.

### Text från användare är inte kod

Använd aldrig `eval()` eller `exec()` på text som någon annan har skrivit. Det låter dem köra vilken kod som helst på din server.
Tolka i stället texten själv (en *parser*), och tillåt bara det du förväntar dig.

## 7. Bra vanor för verktyg

- **Timeout överallt.** Ett nätverksanrop utan timeout kan vänta för evigt.
- **Fånga rätt fel** (`URLError`, `OSError`), inte allt med `except:`. Annars döljer du dina egna buggar.
- **Skriv ut vad som händer.** Den som kör verktyget klockan tre på natten vill veta vad som gick fel.
- **Inga lösenord i koden.** Läs dem från miljövariabler: `os.environ.get("GRAFANA_LOSENORD")`.

➡️ Övningar: [18 – Automatisering](../18-python-automatisering/), [19 – Chattbot](../19-chattbot/)
