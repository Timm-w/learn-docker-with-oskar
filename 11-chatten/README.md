# Övning 11: Chatten

**Läs först:** [Guide: Docker Compose](../guider/docker-compose.md) och [Guide: nginx](../guider/nginx.md)

Nu använder du allt du har lärt dig på ett riktigt projekt: ett chattrum med en Node-server och två
nginx-klienter, som pratar med varandra via WebSocket. Projektet ligger i mappen [`chatt`](../chatt/).

**Gör chattövningarna 1–19 i [chatt/README.md](../chatt/README.md).** Du ändrar filerna i mappen `chatt`.

> 📝 **Svaren skriver du i `11-chatten/svar.txt`**, alltså i den här mappen, inte i mappen `chatt`.
> Det är fyra frågor. I `chatt/README.md` är de märkta med **📝 Svara i 11-chatten/svar.txt**.
> De andra *Svara på*-frågorna i chatt/README.md svarar du på muntligt.
>
> ```
> learn-docker-with-oskar/
> ├── chatt/              ← här ändrar du koden (compose.yaml, klient/, server/)
> └── 11-chatten/
>     ├── svar.txt        ← här skriver du svaren på Fråga 1–4
>     └── bilder/         ← här sparar du bilderna från chattövning 2
> ```

> 💡 Övning 12 (egna emojis) och 16 (övervaka chatten) bygger vidare på chatten.
> Ta inte bort det du gör här.

## Det här kontrolleras

Vissa chattövningar ändrar du tillbaka efteråt (t.ex. 10, 13 och 14). De kontrolleras inte. Det här kontrolleras:

| Uppgift | Chattövning | Kontroll |
|---|---|---|
| 1 | 6 | Rubriken i `chatt/klient/index.html` är inte längre *Chattrum* |
| 2 | 8 | `klient3` finns i `chatt/compose.yaml` med port 8083 |
| 3 | 11 | Alla tjänster ligger i nätverket `chatt-nat` |
| 4 | 15 | `chattserver` har `mem_limit: 64m` och `cpus: "0.5"` |
| 5 | 16 | Klockslag före varje meddelande |
| 6 | 17 | Sidan ansluter på nytt av sig själv |
| 7 | – | Ett meddelande från klient1 når klient2 (genom nginx) |
| 8 | 18 | Servern loggar `Ansluten. Antal: …` |
| 9 | 19 | En ny klient får de tidigare meddelandena |
| 10–13 | 4, 12, 13, sabotage 3 | Frågorna i `svar.txt` |
| 14 | 2 | Bilden `bilder/chattovning-02-websocket.png` finns |
| 15 | 2 | Bilden `bilder/chattovning-02-meddelandets-vag.png` finns |

Kontrollen startar en egen kopia av chatten (utan portar), så din egen chatt påverkas inte.

## Bilder

Chattövning 2 ber om två bilder. Spara dem i mappen [`bilder`](bilder/README.md) **här, i 11-chatten** (inte i `chatt`), med exakt de här namnen:

| Filnamn | Visar |
|---|---|
| `chattovning-02-websocket.png` | F12 → Network → WS: `ws` med status 101, och ett meddelande under Messages |
| `chattovning-02-meddelandets-vag.png` | Din ritning av meddelandets väg (ett foto av en ritning på papper går bra, då som `.jpg`) |

Hur du tar och sparar ett skärmklipp: [Bilder och skärmklipp](../guider/sa-jobbar-du.md#bilder-och-skärmklipp).

## Frågor i svar.txt

Öppna [`11-chatten/svar.txt`](svar.txt) och skriv svaret efter kolonet, på samma rad, till exempel `Fråga 3: 426`.

| Fråga i svar.txt | Från | Fråga |
|---|---|---|
| **Fråga 1** | Chattövning 4 | Vem översätter namnet `chattserver` till en IP-adress? |
| **Fråga 2** | Chattövning 12 | Varför kan containern som startades *utan* `--network chatt-nat` inte hitta `klient1`? |
| **Fråga 3** | Chattövning 13, steg 3 | Vilken statuskod svarar servern med när du når den direkt med `curl.exe`? (tre siffror) |
| **Fråga 4** | Sabotage 3 i del 5 | Vilken statuskod får webbläsaren när `proxy_pass` pekar på fel port? (tre siffror) |

---

✅ **Klar när** Kursappen visar 15/15 för övning 11. Testa själv innan du pushar: `.\testa.cmd 11`

➡️ Nästa: [Övning 12: Egna emojis i chatten](../12-egna-emojis/)
