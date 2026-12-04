# Prometheus och PromQL

Läs först [Övervakning](overvakning.md).

## Textformatet

Ett mål visar sina mätvärden som text på `/metrics`:

```
# HELP nginx_http_requests_total Total http requests
# TYPE nginx_http_requests_total counter
nginx_http_requests_total 4711
# HELP chatt_emojis_totalt Hur många gånger varje emoji har använts.
# TYPE chatt_emojis_totalt counter
chatt_emojis_totalt{emoji=":katt:"} 7
chatt_emojis_totalt{emoji=":val:"} 2
```

- `# HELP` förklarar, `# TYPE` talar om vilken typ.
- Varje rad är **en mätserie**: ett namn, eventuellt **etiketter** inom `{ }`, och ett värde.
- Namnen skrivs med små bokstäver och `_`. Counters slutar ofta på `_total` (här `_totalt`), och enheten står i namnet (`_bytes`, `_seconds`).

## Typer

| Typ | Beter sig | Exempel | Använd med |
|---|---|---|---|
| **counter** | Växer bara. Nollställs när programmet startar om | anrop, meddelanden, fel | `rate()`, `increase()` |
| **gauge** | Går upp och ned | anslutna, minne, temperatur | direkt, `avg_over_time()` |
| **histogram** | Räknar värden i hinkar | svarstider | `histogram_quantile()` |

## Konfigurationen

```yaml
global:
  scrape_interval: 5s           # hämta var 5:e sekund (standard är 1 minut)
  evaluation_interval: 5s       # kontrollera larm var 5:e sekund

rule_files:
  - larm.yml

scrape_configs:
  - job_name: prometheus        # Prometheus övervakar sig själv
    static_configs:
      - targets: ["localhost:9090"]

  - job_name: chattserver
    static_configs:
      - targets: ["chattserver:3000"]    # tjänstens namn och port i Docker-nätverket
```

Varje mål får automatiskt etiketterna `job` och `instance`, och mätvärdet `up` (1 = svarar, 0 = svarar inte).
Prometheus läser konfigurationen när den startar: `docker compose restart prometheus`.

**Status → Target health** på http://localhost:9090 visar alla mål och om de svarar.

## PromQL

Skriv frågorna under **Query** och välj **Table** eller **Graph**.

### Välja mätserier

```promql
up                                    # alla mål
up{job="chattserver"}                 # bara ett jobb
chatt_emojis_totalt{emoji=":katt:"}   # en etikett
chatt_emojis_totalt{emoji!=":katt:"}  # alla utom
chatt_emojis_totalt{emoji=~":k.*"}    # reguljärt uttryck
```

### Hastighet: rate

En counter som har värdet 4711 säger inte så mycket. Det intressanta är hur **snabbt** den växer:

```promql
rate(nginx_http_requests_total[1m])      # per sekund, i snitt den senaste minuten
increase(chatt_meddelanden_totalt[5m])   # hur mycket den har ökat de senaste 5 minuterna
```

`[1m]` är ett **tidsfönster**. Det måste vara minst två gånger `scrape_interval`, annars finns det inte två värden att jämföra.
`rate()` förstår att en counter nollställs när programmet startar om.

### Räkna ihop: aggregering

```promql
sum(rate(nginx_http_requests_total[1m]))             # alla nginx tillsammans
sum by (job) (up)                                     # en summa per jobb
topk(3, chatt_emojis_totalt)                          # de tre största
avg_over_time(chatt_anslutna[10m])                    # medelvärde över tid
max_over_time(process_resident_memory_bytes[1h])      # högsta värdet
```

### Räkna med mätvärden

```promql
process_resident_memory_bytes / 1024 / 1024                     # byte → MB
rate(chatt_skickade_totalt[1m]) / rate(chatt_meddelanden_totalt[1m])   # ut per in
```

## Larm

```yaml
groups:
  - name: chatten
    rules:
      - alert: ChattservernNere
        expr: up{job="chattserver"} == 0     # frågan
        for: 30s                             # måste vara sann så här länge
        labels:
          severity: kritisk
        annotations:
          summary: Chattservern svarar inte
```

Ett larm är **Inactive** (frågan ger inget), **Pending** (sant, men inte i 30 s än) eller **Firing**.
Se dem under **Alerts**. I ett riktigt system skickar en **Alertmanager** sedan e-post, SMS eller chattmeddelanden.

## Skriva egna mätvärden

Programmet behöver bara svara på `GET /metrics` med texten ovan. I Node:

```js
res.writeHead(200, { 'Content-Type': 'text/plain; version=0.0.4' });
res.end(`# TYPE chatt_anslutna gauge\nchatt_anslutna ${wss.clients.size}\n`);
```

För större program finns färdiga bibliotek, t.ex. `prom-client` för Node.

➡️ Övningar: [14 – Prometheus](../14-prometheus/), [16 – Övervaka chatten](../16-overvaka-chatten/)
