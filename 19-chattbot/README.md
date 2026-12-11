# Övning 19: Chattbot i Python

**Läs först:** [Guide: Automatisering med Python](../guider/python-automatisering.md#6-chattboten)
**Innan du börjar:** övning 13 ska vara klar (chatten har `hej` och `anslot`).

Du bygger en **bot** som är med i chatten och svarar på kommandon. Boten är ett Python-program som körs som en egen
tjänst i chattens `compose.yaml` och pratar WebSocket med servern, precis som webbsidan gör.

```
                    ┌──────────── chatt-nat ────────────┐
 Webbläsare ──► klient1 ── /ws ──► chattserver ◄── bot  │   (Python, WebSocket)
                    └───────────────────────────────────┘

  Anna: !rakna 2+3*4
  Bot:  = 14
```

Filerna ligger i [`chatt/bot`](../chatt/bot/):

| Fil | |
|---|---|
| `kommandon.py` | ← vad boten svarar (uppgift 1–7). Inga nätverksanrop, så det är lätt att prova |
| `bot.py` | Anslutningen till chatten. Nästan färdig: uppgift 8 är att hälsa på nya användare |
| `requirements.txt` | Biblioteket `websockets` |
| `Dockerfile` | ← receptet för botens image (uppgift 8) |

---

## Del A: Kommandona (uppgift 1–7)

Prova funktionerna direkt, utan chatten:

```powershell
cd chatt\bot
python -c "from kommandon import *; print(svara('!rakna 2+3*4'))"
```

| Uppgift | Funktion | Ska |
|---|---|---|
| 1–2 | `rakna("2+3*4")` → `14` | Räkna med `+ - * /` och parenteser, multiplikation före addition |
| 3 | | **Utan** `eval` eller `exec` |
| 4 | `svara("!hjalp")` | Lista kommandona |
| 5 | `svara("!tid")` | `Klockan är 14:05`. Och `svara("hej")` → `None` |
| 6 | `svara("!emoji")`, `svara("!rakna 6*7")` | En emoji, och svaret på uträkningen |
| 7 | `valkomna("Anna")` | En hälsning med namnet |

### Varför inte eval?

`eval("2+3*4")` ger 14. Men `eval` kör **vilken Python-kod som helst**. Någon i chatten skulle kunna skriva
`!rakna __import__('os').system('...')` och köra kommandon i botens container. Text från användare får aldrig köras som kod.

Skriv i stället en liten **parser**: dela upp texten i tal och tecken, och räkna med reglerna för prioritet.

<details>
<summary>Ledtråd: rekursiv parser</summary>

Grammatiken (hur ett uttryck är uppbyggt):

```
summa   = produkt { ("+" | "-") produkt }
produkt = faktor  { ("*" | "/") faktor }
faktor  = tal | "(" summa ")" | "-" faktor
```

```python
delar = re.findall(r"\d+(?:\.\d+)?|[-+*/()]|\S", uttryck)   # "2+3*4" -> ["2", "+", "3", "*", "4"]
```

Skriv en funktion per rad i grammatiken. `summa()` anropar `produkt()`, som anropar `faktor()`, som (vid en parentes) anropar `summa()` igen.
Kasta `ValueError` om något tecken är okänt, om en parentes saknas eller om uttrycket tar slut för tidigt.
</details>

---

## Del B: Boten i chatten (uppgift 8–10)

### Uppgift 8: Dockerfile och tjänsten bot

1. Skriv `chatt/bot/Dockerfile` (kommentarerna i filen visar stegen, se [Guide: Dockerfile](../guider/dockerfile.md)).
2. Lägg till boten i `chatt/compose.yaml`:
   ```yaml
     bot:
       build: ./bot
       environment:
         CHATT_URL: ws://chattserver:3000
       networks:
         - chatt-nat
       depends_on:
         - chattserver
       restart: unless-stopped
   ```
3. I `bot.py`: när servern skickar `{"typ": "anslot", "namn": ...}` ska boten skicka `valkomna(namn)`.

```powershell
cd chatt
docker compose up -d --build
docker compose logs -f bot
```

Öppna chatten och skriv `!hjalp`.

`restart: unless-stopped` gör att Docker startar om boten om den kraschar. Prova: `docker compose kill bot` och titta med `docker compose ps`.

### Uppgift 9–10: Kontrollen

Kontrollen startar chatten med boten, skriver `!rakna 6*7` och väntar på `42`, och ansluter en ny användare
och väntar på en hälsning.

---

✅ **Klar när** Kursappen visar 10/10 för övning 19. Testa själv innan du pushar: `.\testa.cmd 19`

### Bonus

| Bonus | Mål |
|---|---|
| `!vem` | Lista vem som är online (boten får `{"typ":"narvaro"}`) |
| `!vader` | Hämta vädret från ett öppet API med `urllib` |
| `!status` | Fråga Prometheus (övning 18) och svara med antal anslutna och meddelanden per minut |
| `!statistik` | Räkna meddelanden per person sedan boten startade |
| Larmbot | Kör `halsokontroll` var minut och skriv i chatten när något går ner |
