# Övning 16: Övervaka chatten

**Läs först:** [Guide: Övervakning](../guider/overvakning.md), [Guide: Prometheus och PromQL](../guider/prometheus.md) och [Guide: Grafana](../guider/grafana.md)
**Innan du börjar:** övning 11–15 ska vara klara.

Nu använder du Prometheus och Grafana på **din egen** app. Chattservern får egna mätvärden, du bygger en dashboard
och ett larm, och sedan belastar du chatten med hundratals låtsasanvändare. Till sist skriver du **slutsatser**:
var går gränsen, och varför?

```
                                  ┌──────────── chatt-nat ────────────┐
 belastning (10–500 klienter) ──► │ klient1 ──┐                       │
                                  │ klient2 ──┼──► chattserver        │
                                  │ klient3 ──┘    /metrics           │
                                  │   ▲ stub_status    ▲              │
                                  │ exporter1/2        │              │
                                  │        ▲           │              │
                                  │        └─ prometheus ◄── grafana  │ ◄── du
                                  └───────────────────────────────────┘
```

`compose.yaml` hämtar in hela chatten från mappen `chatt` med `include`. **Stäng ner chatten och övning 15 först**
(`docker compose down` i de mapparna). Arbeta sedan i den här mappen:

```powershell
docker compose up -d --build
```

| Del | Vad du gör | Uppgifter |
|---|---|---|
| A | Chattservern visar egna mätvärden på `/metrics` | 1–4 |
| B | Prometheus hämtar från servern och nginx, och larmar | 5–7 |
| C | En dashboard i Grafana | 8 |
| D | Belastningstester, bilder och slutsatser i [`slutsatser.md`](slutsatser.md) | 9–11 |

---

## Del A: Chattservern mäter sig själv

Prometheus förstår ett enkelt textformat. Så här ska det se ut när du öppnar `http://chattserver:3000/metrics`:

```
# HELP chatt_anslutna Antal anslutna klienter just nu.
# TYPE chatt_anslutna gauge
chatt_anslutna 3
# HELP chatt_meddelanden_totalt Meddelanden som servern har tagit emot.
# TYPE chatt_meddelanden_totalt counter
chatt_meddelanden_totalt 42
# HELP chatt_skickade_totalt Meddelanden som servern har skickat ut till klienter.
# TYPE chatt_skickade_totalt counter
chatt_skickade_totalt 126
# HELP chatt_emojis_totalt Hur många gånger varje emoji har använts.
# TYPE chatt_emojis_totalt counter
chatt_emojis_totalt{emoji=":katt:"} 7
chatt_emojis_totalt{emoji=":val:"} 2
# HELP process_resident_memory_bytes Minne som processen använder.
# TYPE process_resident_memory_bytes gauge
process_resident_memory_bytes 51150848
```

### Uppgift 1: /metrics

Hittills skapar servern sin WebSocket-server med `{ port: 3000 }`. Nu behöver den också svara på vanlig HTTP.
Skapa en HTTP-server och låt WebSocket-servern använda den:

```js
const http = require('http');
const { WebSocketServer } = require('ws');

const server = http.createServer((req, res) => {
  if (req.url === '/metrics') {
    res.writeHead(200, { 'Content-Type': 'text/plain; version=0.0.4' });
    res.end(metrics());
    return;
  }
  res.writeHead(426);
  res.end('Den här servern pratar WebSocket.\n');
});
const wss = new WebSocketServer({ server });

// ... all din kod med wss.on('connection', ...) som förut ...

server.listen(3000, () => console.log('Chattserver körs på port 3000'));
```

Skriv funktionen `metrics()` som bygger texten ovan. `process.memoryUsage().rss` ger minnet i byte.
Kontrollera inifrån nätverket:

```powershell
docker compose exec klient1 curl -s http://chattserver:3000/metrics
```

### Uppgift 2: chatt_anslutna

En **gauge**: `wss.clients.size`.

### Uppgift 3: In och ut

Två **counters**: öka `chatt_meddelanden_totalt` med 1 för varje meddelande servern tar emot, och
`chatt_skickade_totalt` med 1 för **varje klient** som meddelandet skickas till.

### Uppgift 4: Emojis per sort

Räkna varje emojikod i texten (`text.match(/:[a-z0-9_]{2,20}:/g)`) och visa en rad per emoji med **etiketten** `emoji`.
Etiketter gör att du kan fråga om en enskild emoji, eller summera alla.

---

## Del B: Prometheus

### Uppgift 5: En exporter per klient

1. Lägg till `stub_status` i `chatt/klient/default.conf` (som i övning 14):
   ```nginx
   location = /nginx_status {
       stub_status;
   }
   ```
2. Lägg till två exportrar i `compose.yaml`, en för `klient1` och en för `klient2`:
   ```yaml
     exporter1:
       image: nginx/nginx-prometheus-exporter
       command: --nginx.scrape-uri=http://klient1/nginx_status
       networks:
         - chatt-nat
   ```

### Uppgift 6: Prometheus hämtar från allt

Lägg till två jobb i `prometheus/prometheus.yml`: `chattserver` (målet `chattserver:3000`) och `nginx` (målen
`exporter1:9113` och `exporter2:9113`). Öppna **http://localhost:9090 → Status → Target health**. Allt ska vara UP.

### Uppgift 7: Larmet ChattservernNere

Ett **larm** är en PromQL-fråga som Prometheus kontrollerar hela tiden. Är svaret sant tillräckligt länge *brinner* larmet.

1. Lägg till `rule_files: [larm.yml]` i `prometheus/prometheus.yml`.
2. Skriv regeln i `prometheus/larm.yml`:
   ```yaml
   groups:
     - name: chatten
       rules:
         - alert: ChattservernNere
           expr: up{job="chattserver"} == 0
           for: 30s
           annotations:
             summary: Chattservern svarar inte
   ```
3. `docker compose restart prometheus`, och titta under **Alerts** i Prometheus.
4. Prova: `docker compose stop chattserver`. Efter 30 sekunder går larmet från *Pending* till *Firing*. Starta servern igen.

---

## Del C: Grafana

### Uppgift 8: Dashboarden Chatten

Öppna **http://localhost:3000** → **Dashboards → Chatten**. Bygg ut den till minst **fyra paneler**, varav minst tre med
`chatt_`-mätvärden. Spara som i övning 15: **Save dashboard → Copy JSON** och klistra in i `grafana/dashboards/chatten.json`.

| Panel | PromQL | Typ |
|---|---|---|
| Anslutna | `chatt_anslutna` | Stat |
| Meddelanden in per sekund | `rate(chatt_meddelanden_totalt[1m])` | Time series |
| Meddelanden ut per sekund | `rate(chatt_skickade_totalt[1m])` | Time series |
| Minne (MB) | `process_resident_memory_bytes / 1024 / 1024` | Time series eller Gauge |
| Mest använda emojis | `topk(5, chatt_emojis_totalt)` | Bar chart |
| nginx: anslutningar | `sum(nginx_connections_active)` | Time series |
| Är servern uppe? | `up{job="chattserver"}` | Stat (röd vid 0) |

---

## Del D: Belasta och dra slutsatser

Belastningsverktyget i mappen `belastning` är färdigt. Det ansluter många låtsasanvändare via `klient1` och skickar
meddelanden med emojis. Var 5:e sekund skriver det hur många som är anslutna, vad som har skickats och tagits emot,
och **svarstiden**: hur lång tid det tar innan avsändaren får tillbaka sitt eget meddelande.

Ha Grafana öppet bredvid medan testerna kör. Varje test tar 2 minuter.

```powershell
# Scenario A: 10 klienter, 6 meddelanden per minut var
docker compose run --rm -e KLIENTER=10 belastning

# Scenario B: 100 klienter
docker compose run --rm -e KLIENTER=100 belastning

# Scenario C: öka tills något går sönder (servern har mem_limit 64m och cpus 0.5)
docker compose run --rm -e KLIENTER=300 belastning
docker compose run --rm -e KLIENTER=500 -e PER_MINUT=30 belastning
```

Under och efter scenario C:

```powershell
docker compose ps -a
docker compose logs --tail 20 chattserver
docker inspect --format "{{.State.OOMKilled}} {{.RestartCount}}" 16-overvaka-chatten-chattserver-1
docker stats --no-stream
```

*(Heter containern något annat? Se `docker compose ps -a`.)*

### Uppgift 11: Bilder från Grafana

Ta ett skärmklipp av dashboarden **Chatten** under varje scenario och spara dem i mappen [`bilder`](bilder/README.md):

| Filnamn | När |
|---|---|
| `bilder/scenario-a.png` | Medan scenario A kör |
| `bilder/scenario-b.png` | Medan scenario B kör |
| `bilder/scenario-c.png` | När chatten gick sönder i scenario C |

Bilderna visas i `slutsatser.md` med raderna `![Scenario A](bilder/scenario-a.png)` osv., som redan finns i mallen.
Kontrollen ser att alla tre bilderna finns. Hur du tar skärmklipp: [Bilder och skärmklipp](../guider/sa-jobbar-du.md#bilder-och-skärmklipp).

### Uppgift 9 och 10: Slutsatser

Svara på de sju frågorna i [`slutsatser.md`](slutsatser.md), med egna ord och **dina egna siffror**.
Autorättningen kontrollerar att alla frågor är besvarade och att varje svar har minst 25 ord. Innehållet läser läraren.

<details>
<summary>Tips för bra slutsatser</summary>

- Skriv siffran **och** var du läste den: *Panelen "Ut per sekund" visade ungefär 180/s.*
- Jämför med vad du räknade ut i förväg. Stämde det? Om inte, varför?
- Tänk på att servern skickar varje meddelande till **alla** i rummet. Vad händer med antalet utskick när både antalet
  avsändare och antalet mottagare växer?
- Skilj på **symptom** (svarstiden växer, larmet brinner) och **orsak** (minnet tar slut, processorn räcker inte).
</details>

---

✅ **Klar när** Kursappen visar 11/11 för övning 16. Testa själv innan du pushar: `.\testa.cmd 16`

### Bonus

| Bonus | Mål |
|---|---|
| Fler larm | `MangaAnslutna` när `chatt_anslutna > 200`, `HogtMinne` när minnet är över 50 MB |
| Per rum | Metricen `chatt_rum{rum="..."}` med antal anslutna per rum (övning 13) |
| Containrarnas resurser | Lägg till [cAdvisor](https://github.com/google/cadvisor) och visa CPU och minne per container |
| Skala | Ta bort `mem_limit` och kör scenario C igen. Vad blir nästa flaskhals? |
| Begränsa | Låt servern avvisa en klient som skickar mer än 5 meddelanden per sekund. Hur syns det i Grafana? |

➡️ Nästa: [Övning 17: Python och nätverk](../17-python-natverk/)
