# Övning 18: Automatisering med Python

**Läs först:** [Guide: Automatisering med Python](../guider/python-automatisering.md)

Den som har hand om system skriver små program som gör jobbet åt dem: *lever alla tjänster?*, *vilka containrar har kraschat?*,
*hur mycket trafik var det i natt?* Här skriver du sådana verktyg. De använder bara Pythons standardbibliotek.

```
18-python-automatisering/
├── automatisering.py   ← funktionerna (uppgift 1–5, 7–9)
├── halsokontroll.py    ← ett färdigt program som använder dem (uppgift 6)
├── tjanster.json       tjänsterna som ska kontrolleras
└── prova.py            kör dina funktioner
```

Starta gärna chatten och övning 14–15 först, så att det finns tjänster att kontrollera. Kör sedan:

```powershell
cd 18-python-automatisering
python prova.py
```

---

## Del A: Hälsokontroll (uppgift 1–6)

| Uppgift | Funktion | Gör |
|---|---|---|
| 1 | `las_tjanster(fil)` | Läs `tjanster.json` (en lista med `namn` och `url`) med `json.load` |
| 2–3 | `kontrollera(url)` | Hämta adressen med `urllib.request.urlopen` och mät tiden. Returnera `ok`, `status` och `ms` |
| 4 | `kontrollera_alla(tjanster)` | `kontrollera` för varje tjänst, med namnet i resultatet |
| 5 | `rapport(resultat)` | En rad per tjänst: `✅ webb (200, 12 ms)` eller `❌ api (svarar inte)` |
| 6 | `halsokontroll.py` | Ett program som gör allt, sparar `rapport.json` och avslutar med **0** om allt är ok, annars **1** |

<details>
<summary>Ledtråd: tre sorters svar i kontrollera</summary>

```python
start = time.perf_counter()
try:
    with urllib.request.urlopen(url, timeout=timeout) as svar:
        status = svar.status                       # 200, 301 ...
except urllib.error.HTTPError as fel:
    status = fel.code                              # servern svarade, men med ett fel: 404, 500 ...
except (urllib.error.URLError, OSError):
    return {"url": url, "ok": False, "status": None, "ms": None}   # ingen svarade alls
ms = round((time.perf_counter() - start) * 1000)
```
</details>

### Varför spelar avslutningskoden roll?

Ett program som avslutas med `sys.exit(1)` säger *något gick fel* till den som startade det. Då kan andra program reagera:

```powershell
python halsokontroll.py tjanster.json
if ($LASTEXITCODE -ne 0) { Write-Host "Något är nere!" }
```

Det är så automatiska tester, GitHub Actions och övervakning vet om något gick bra. Docker använder samma sak i `healthcheck`.

**Prova:** kör `halsokontroll.py` med chatten igång, stoppa sedan `klient1` (`docker compose stop klient1` i chatt) och kör igen.

---

## Del B: Styr Docker från Python (uppgift 7–8)

Docker kan skriva ut sina listor som JSON, en rad per container:

```powershell
docker ps -a --format "{{json .}}"
```

| Uppgift | Funktion | Gör |
|---|---|---|
| 7 | `tolka_docker_ps(text)` | En dict per rad: `{"namn": ..., "image": ..., "status": ...}` (fälten `Names`, `Image`, `Status`) |
| 8 | `stoppade(containrar)` | Namnen på dem vars status börjar med `Exited` |

Så här kör du `docker` från Python (det gör `prova.py`):

```python
import subprocess
text = subprocess.run(["docker", "ps", "-a", "--format", "{{json .}}"], capture_output=True, text=True).stdout
```

**Bonus:** skriv ett program `starta_om.py` som startar om alla stoppade containrar med `docker start`.

---

## Del C: Fråga Prometheus (uppgift 9)

Allt du ser i Prometheus och Grafana går att hämta med Prometheus **API**:

```
http://localhost:9090/api/v1/query?query=up
```

```json
{"status": "success", "data": {"result": [
  {"metric": {"__name__": "up", "job": "nginx"}, "value": [1733312345.1, "1"]}
]}}
```

`fraga_prometheus(bas, uttryck)` ska returnera en lista med `(etiketter, värde)`, där värdet är ett `float`.
Uttrycket måste **URL-kodas**, eftersom det kan innehålla `{`, `"` och mellanslag: `urllib.parse.quote(uttryck)`.

**Prova** med övning 16 igång:

```python
from automatisering import fraga_prometheus
for etiketter, varde in fraga_prometheus("http://localhost:9090", "topk(3, chatt_emojis_totalt)"):
    print(etiketter["emoji"], int(varde))
```

---

✅ **Klar när** Kursappen visar 9/9 för övning 18. Testa själv innan du pushar: `.\testa.cmd 18`

### Bonus

| Bonus | Mål |
|---|---|
| Schemalagd kontroll | Kör `halsokontroll.py` var 5:e minut i en container (en loop med `time.sleep`), och skriv till en logg |
| Larm i chatten | När en tjänst går ner: skicka ett meddelande till chatten (se övning 19) |
| Egen exporter | Ett Python-program med `/metrics` som visar hälsokontrollens resultat, så att Prometheus kan hämta dem |

➡️ Nästa: [Övning 19: Chattbot i Python](../19-chattbot/)
