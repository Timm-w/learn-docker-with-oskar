# Övning 15: Grafana

**Läs först:** [Guide: Grafana](../guider/grafana.md)
**Innan du börjar:** övning 14 ska vara klar.

Prometheus samlar in och sparar siffror, men det är svårt att se mönster i en tabell.
[Grafana](https://grafana.com/) gör om siffrorna till **dashboards**: grafer, mätare och tal som uppdateras live.

```
  web ◄── exporter ◄── prometheus ◄── grafana ◄── du (localhost:3000)
                        (siffror)      (bilder)
```

`compose.yaml` i den här mappen hämtar in hela övning 14 med `include`, så du skriver bara det som är nytt.
**Stäng ner övning 14 först** (`docker compose down` i den mappen), annars krockar portarna. Starta sedan härifrån:

```powershell
docker compose up -d
```

---

## Uppgift 1: Tjänsten grafana

Lägg till i `compose.yaml`:

```yaml
services:
  grafana:
    image: grafana/grafana
    ports:
      - "3000:3000"
    environment:
      GF_SECURITY_ADMIN_PASSWORD: byt-mig
    volumes:
      - ./grafana/provisioning:/etc/grafana/provisioning:ro
      - ./grafana/dashboards:/var/lib/grafana/dashboards:ro
    depends_on:
      - prometheus
```

## Uppgift 2: Eget lösenord

Byt `byt-mig` mot ett eget lösenord. (Standardlösenordet `admin` godkänns inte.)

> I ett riktigt system skulle lösenordet ligga i en `.env`-fil som **inte** pushas till GitHub. Här räcker det i `compose.yaml`.

## Uppgift 3: Grafana startar

```powershell
docker compose up -d
docker compose logs grafana
```

Öppna **http://localhost:3000** och logga in som `admin` med ditt lösenord.

## Uppgift 4: Datakällan Prometheus

Grafana behöver veta var siffrorna finns. I stället för att klicka i Grafana skriver du det i en fil, som Grafana
läser när den startar. Det kallas **provisioning**, och gör att allt går att återskapa med `docker compose up`.

Skriv i `grafana/provisioning/datasources/prometheus.yml`, under `apiVersion: 1`:

```yaml
datasources:
  - name: Prometheus
    type: prometheus
    uid: prometheus
    url: http://prometheus:9090
    isDefault: true
```

`http://prometheus:9090` fungerar för att Grafana och Prometheus ligger i samma Compose-nätverk.
Starta om Grafana (`docker compose restart grafana`) och titta under **Connections → Data sources**.
Klicka på *Prometheus* och sedan **Test**.

## Uppgift 5: Dashboarden Nginx

Dashboarden `grafana/dashboards/nginx.json` har redan en panel: *Är nginx uppe?*
Öppna **Dashboards → Nginx**. Lägg till en panel till, så att det blir minst två.

Det enklaste sättet:

1. **Edit → Add → Visualization** i Grafana.
2. Skriv en PromQL-fråga, t.ex. `nginx_connections_active`, välj typ (*Time series*, *Stat*, *Gauge*…) och en titel.
3. **Save dashboard**. Grafana säger att den inte kan spara en provisionerad dashboard och visar JSON i stället.
   Klicka **Copy JSON to clipboard**.
4. Klistra in allt i `grafana/dashboards/nginx.json` (ersätt det gamla), spara, och kör `docker compose restart grafana`.

Nu finns panelen kvar även efter `docker compose down`.

## Uppgift 6: Anrop per sekund

En panel ska visa **anrop per sekund**, med frågan från övning 14:

```promql
rate(nginx_http_requests_total[1m])
```

Välj typen *Time series*. Ladda om **http://localhost:8080** många gånger (eller kör
`for ($i = 0; $i -lt 200; $i++) { curl.exe -s -o NUL http://localhost:8080 }` i PowerShell) och se kurvan gå upp.

## Uppgift 7: Spara en bild av dashboarden

Ladda om **http://localhost:8080** många gånger så att kurvan syns, och ta ett skärmklipp av hela dashboarden.
Spara det som **`15-grafana/bilder/dashboard-nginx.png`**. Se [bilder/README.md](bilder/README.md) och
[Bilder och skärmklipp](../guider/sa-jobbar-du.md#bilder-och-skärmklipp).

---

### Bonus

- Ändra enheten på panelen till *requests/sec* (**Standard options → Unit**).
- Lägg till en **Stat**-panel med `up` och sätt färgen till röd när värdet är 0 (**Thresholds**).
- Stoppa exportern (`docker compose stop exporter`). Vad visar panelerna? Starta den igen.

✅ **Klar när** Kursappen visar 7/7 för övning 15. Testa själv innan du pushar: `.\testa.cmd 15`

➡️ Nästa: [Övning 16: Övervaka chatten](../16-overvaka-chatten/)
