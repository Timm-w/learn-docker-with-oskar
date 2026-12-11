# Övning 08: nginx-konfiguration

**Läs först:** [Guide: nginx](../guider/nginx.md)

Du byter ut nginx standardkonfiguration mot din egen. Filen [`default.conf`](default.conf) har
kommentarer där du ska skriva. `Dockerfile` är färdig: den kopierar in `default.conf` och mappen `html`.

```
08-nginx-config/
├── Dockerfile       färdig
├── default.conf     ← här skriver du
└── html/
    ├── index.html
    └── 404.html     din egen felsida
```

Efter varje ändring:

```powershell
docker build -t webb-config .
docker run --rm webb-config nginx -t
docker rm -f webbconf
docker run -d --name webbconf -p 8080:80 webb-config
```

`nginx -t` testar konfigurationen **innan** du kör den. Ett fel gör annars att nginx inte startar.

---

## Uppgift 1: Konfigurationen är giltig

Kör `docker run --rm webb-config nginx -t`. Du ska se `syntax is ok` och `test is successful`.
Mallen är redan giltig, så uppgiften räknas först när din ändrade konfiguration också klarar någon av uppgift 2–6.
Ta sedan bort ett semikolon med flit, bygg om och läs felmeddelandet. Det talar om vilken rad som är fel. Rätta det.

## Uppgift 2: /health

En adress som övervakning kan fråga: *lever du?* Den ska svara `200` med texten `OK`.

<details>
<summary>Ledtråd</summary>

```nginx
location = /health {
    default_type text/plain;
    return 200 "OK\n";
}
```
`=` betyder *exakt den här adressen*.
</details>

## Uppgift 3: /info

Svara `200` med texten `Docker-kursen v1`. Samma mönster som uppgift 2.

## Uppgift 4: Omdirigering

`/gammal` ska skicka besökaren vidare till `/` med statuskoden `301`.

<details>
<summary>Ledtråd</summary>

`return 301 /;`
</details>

## Uppgift 5: Egen 404-sida

Adresser som inte finns ska visa `html/404.html` (med statuskoden 404).

<details>
<summary>Ledtråd</summary>

```nginx
error_page 404 /404.html;
location = /404.html {
    internal;
}
```
`internal` betyder att sidan bara kan visas som felsida, inte besökas direkt.
</details>

## Uppgift 6: Egen header

Alla svar ska ha headern `X-Kurs: docker`. Kontrollera med:

```powershell
curl.exe -I http://localhost:8080/
```

<details>
<summary>Ledtråd</summary>

Lägg raden direkt i `server`-blocket: `add_header X-Kurs "docker" always;`
</details>

---

### Bonus: ändra utan att bygga om

Under utveckling kan du montera konfigurationen i stället för att bygga om:

```powershell
docker rm -f webbconf
docker run -d --name webbconf -p 8080:80 -v "${PWD}/default.conf:/etc/nginx/conf.d/default.conf:ro" -v "${PWD}/html:/usr/share/nginx/html:ro" nginx:alpine
docker exec webbconf nginx -t
docker exec webbconf nginx -s reload
```

✅ **Klar när** Kursappen visar 6/6 för övning 08. Testa själv innan du pushar: `.\testa.cmd 08` Städa: `docker rm -f webbconf`

➡️ Nästa: [Övning 09: Docker-nätverk](../09-docker-natverk/)
