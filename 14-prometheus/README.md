# Övning 14: Prometheus

**Läs först:** [Guide: Övervakning](../guider/overvakning.md) och [Guide: Prometheus och PromQL](../guider/prometheus.md)

Ett system som kör måste man kunna **se**: lever det, hur mycket används det, blir det långsammare?
[Prometheus](https://prometheus.io/) samlar in **mätvärden (metrics)** från dina tjänster var femte sekund,
sparar dem över tid och låter dig ställa frågor till dem med frågespråket **PromQL**.

## Det här bygger du

```
 ┌──────────┐  /nginx_status   ┌──────────┐  /metrics   ┌────────────┐
 │   web    │ ◄─────────────── │ exporter │ ◄────────── │ prometheus │ ◄── du (localhost:9090)
 │ (nginx)  │  nginx egna      │  :9113   │  Prometheus │   :9090    │
 └──────────┘  siffror         └──────────┘  format     └────────────┘
```

- nginx kan visa några egna siffror (`stub_status`), men inte i Prometheus format.
- En **exporter** är ett litet program som översätter. `nginx-prometheus-exporter` läser `stub_status`
  och visar samma siffror på `/metrics` i Prometheus format.
- **Prometheus hämtar själv** (*pull*) från varje mål, var 5:e sekund. Målen skickar ingenting själva.

Starta i den här mappen och starta om efter varje ändring:

```powershell
docker compose up -d
docker compose ps
```

---

## Uppgift 1: nginx visar sina siffror

Lägg till i `nginx/default.conf`:

```nginx
location = /nginx_status {
    stub_status;
}
```

Starta om (`docker compose restart web`) och öppna **http://localhost:8080/nginx_status**:

```
Active connections: 1
server accepts handled requests
 12 12 15
Reading: 0 Writing: 1 Waiting: 0
```

Ladda om några gånger. Vilket tal växer?

## Uppgift 2: Exportern

Lägg till tjänsten `exporter` i `compose.yaml`:

```yaml
  exporter:
    image: nginx/nginx-prometheus-exporter
    command: --nginx.scrape-uri=http://web/nginx_status
    depends_on:
      - web
```

Kör `docker compose up -d`. Exportern har ingen publicerad port, men du kan titta på den inifrån nätverket:

```powershell
docker compose exec web wget -qO- http://exporter:9113/metrics
```

Leta efter raden `nginx_up 1` och raderna som börjar med `nginx_http_requests_total`.
Varje rad är **en mätserie**: ett namn, eventuellt etiketter inom `{ }`, och ett värde.

## Uppgift 3: Prometheus hämtar från exportern

Lägg till ett jobb i `prometheus/prometheus.yml`, under det som redan finns:

```yaml
  - job_name: nginx
    static_configs:
      - targets: ["exporter:9113"]
```

Indraget är viktigt: `- job_name` ska stå precis under `- job_name: prometheus`.

## Uppgift 4: Öppna Prometheus

Publicera port 9090 för `prometheus` i `compose.yaml` (som du gjorde för `web`), och kör `docker compose up -d`.
Prometheus läser bara konfigurationen när den startar: `docker compose restart prometheus`.

Öppna **http://localhost:9090** → **Status → Target health**. Båda jobben ska vara **UP**.
Står något som DOWN? Felmeddelandet står på samma rad.

## Uppgift 5: Din första PromQL-fråga

Gå till **Query** i Prometheus. Skriv `nginx_up` och tryck **Execute**.

**Svara i svar.txt, Fråga 1:** En PromQL-fråga som visar om nginx är uppe (värdet 1).

Prova också `up`. Den finns för **alla** mål, och är 0 om Prometheus inte når målet.

## Uppgift 6: Anrop per sekund

`nginx_http_requests_total` är en **counter**: den räknar alla anrop sedan nginx startade och växer hela tiden.
Det intressanta är oftast hur **snabbt** den växer:

```promql
rate(nginx_http_requests_total[1m])
```

betyder *genomsnittligt antal anrop per sekund under den senaste minuten*. Ladda om
**http://localhost:8080** många gånger och titta på fliken **Graph** i Prometheus.

**Svara i svar.txt, Fråga 2:** Frågan som visar anrop per sekund.

## Uppgift 7: Counter eller gauge?

| Typ | Beter sig så här | Exempel |
|---|---|---|
| **counter** | Växer bara (nollställs när programmet startar om) | `nginx_http_requests_total` |
| **gauge** | Kan gå både upp och ned | temperatur, minne, antal anslutna |

**Svara i svar.txt, Fråga 3:** Är `nginx_connections_active` en counter eller en gauge?
(Ledtråd: läs raden `# TYPE` i exporterns `/metrics`.)

---

### Bonus

- `sum(rate(nginx_http_requests_total[1m]))`: vad gör `sum`?
- Kör `docker compose stop exporter` och titta på `up` och **Target health**. Starta igen.
- Ta bort `[1m]` ur `rate(...)`. Vilket felmeddelande får du, och varför?

✅ **Klar när** Kursappen visar 7/7 för övning 14. Testa själv innan du pushar: `.\testa.cmd 14` Stäng ner med `docker compose down` innan du börjar på övning 15, som bygger vidare på den här.

➡️ Nästa: [Övning 15: Grafana](../15-grafana/)
