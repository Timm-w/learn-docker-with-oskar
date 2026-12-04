# Grafana

[Grafana](https://grafana.com/) visar mätvärden som **dashboards**: sidor med paneler (grafer, tal, mätare) som uppdateras av sig själva.
Grafana sparar inga mätvärden själv. Den frågar en **datakälla**, här Prometheus, med PromQL.

```
 Prometheus (sparar)  ◄── PromQL ──  Grafana (visar)  ◄── du, http://localhost:3000
```

## Starta

```yaml
  grafana:
    image: grafana/grafana
    ports:
      - "3000:3000"
    environment:
      GF_SECURITY_ADMIN_PASSWORD: ditt-lösenord
    volumes:
      - ./grafana/provisioning:/etc/grafana/provisioning:ro
      - ./grafana/dashboards:/var/lib/grafana/dashboards:ro
```

Logga in som `admin`. Inställningar ges som miljövariabler: `GF_<AVSNITT>_<NYCKEL>`, t.ex. `GF_SECURITY_ADMIN_PASSWORD`.

## Provisioning: inställningar som filer

Allt du klickar ihop i Grafana försvinner med `docker compose down -v`. Med **provisioning** skriver du datakällor och
dashboards som filer, som Grafana läser när den startar. Då kan vem som helst återskapa samma Grafana med `docker compose up`,
och filerna kan ligga i git.

```
grafana/
├── provisioning/
│   ├── datasources/prometheus.yml     var finns datan?
│   └── dashboards/dashboards.yml      var finns dashboard-filerna?
└── dashboards/
    └── nginx.json                     själva dashboarden
```

**Datakällan:**

```yaml
apiVersion: 1
datasources:
  - name: Prometheus
    type: prometheus
    uid: prometheus                 # dashboards hänvisar till det här id:t
    url: http://prometheus:9090     # tjänstens namn i Docker-nätverket
    isDefault: true
```

**Var dashboards finns:**

```yaml
apiVersion: 1
providers:
  - name: kursen
    type: file
    options:
      path: /var/lib/grafana/dashboards
```

## Bygga en panel

1. Öppna dashboarden → **Edit → Add → Visualization**.
2. Välj datakällan *Prometheus* och skriv en PromQL-fråga.
3. Välj **typ** till höger:

| Typ | Passar till |
|---|---|
| **Time series** | Hur något förändras över tid: anrop per sekund, minne |
| **Stat** | Ett enda tal just nu: anslutna, uppe/nere |
| **Gauge** | Ett tal mellan en min och max: minne av 64 MB |
| **Bar chart** | Jämföra: mest använda emojis |
| **Table** | Många värden med etiketter |

4. Under **Standard options**: välj **Unit** (bytes, requests/sec, percent). Under **Thresholds**: färger vid gränsvärden.
5. **Legend**: skriv `{{emoji}}` för att visa etiketten i stället för hela namnet.

## Spara en provisionerad dashboard

Grafana kan inte spara ändringar i en dashboard som kommer från en fil. Gör så här:

1. **Save dashboard** → Grafana visar att den är provisionerad.
2. **Copy JSON to clipboard**.
3. Klistra in i filen, t.ex. `grafana/dashboards/nginx.json`, och spara.
4. `docker compose restart grafana`.

Kontrollera att `"uid"` och `"title"` i filen är oförändrade.

## Bra dashboards

- **Det viktigaste högst upp till vänster**: lever tjänsten, hur många använder den.
- **En fråga per panel**, med en tydlig titel och enhet.
- **Samma tidsaxel** för grafer som hör ihop, så att man kan jämföra.
- Färg betyder något: grönt = bra, rött = åtgärda.

➡️ Övningar: [15 – Grafana](../15-grafana/), [16 – Övervaka chatten](../16-overvaka-chatten/)
