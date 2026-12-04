# Portar och protokoll

En IP-adress talar om **vilken dator**. Men på en dator kör många program samtidigt: webbserver, databas, spel.
**Porten** talar om vilket program ett paket ska till. Ett **protokoll** är reglerna för hur programmen pratar.

```
   Webbläsaren                                         Servern 93.184.215.14
   192.168.1.23 : 51734  ──────── TCP ────────►  93.184.215.14 : 80   (webbserver)
   (slumpad port)                                                : 22   (SSH)
                                                                 : 5432 (databas)
```

---

## 1. Lagren

Nätverk byggs i **lager**. Varje lager löser ett problem och använder lagret under.

| Lager | Löser | Exempel |
|---|---|---|
| **Applikation** | Vad programmen säger | HTTP, DNS, SSH, WebSocket |
| **Transport** | Till rätt program, och (med TCP) att allt kommer fram | TCP, UDP, **portar** |
| **Nätverk** | Till rätt dator, även genom flera nät | IP, **IP-adresser**, routrar |
| **Länk** | Till nästa enhet på samma kabel eller wifi | Ethernet, Wi-Fi, MAC-adresser |

När du hämtar en webbsida läggs ett HTTP-meddelande i ett TCP-segment, som läggs i ett IP-paket, som skickas över wifi.
Det kallas **inkapsling**.

---

## 2. TCP och UDP

| | **TCP** | **UDP** |
|---|---|---|
| Anslutning | Ja. Handskakning först: *SYN → SYN-ACK → ACK* | Nej. Skickar bara |
| Kommer allt fram? | Ja. Det som försvinner skickas om | Inte säkert |
| Rätt ordning? | Ja | Inte säkert |
| Snabbhet | Lite långsammare | Snabbare, mindre extra data |
| Används till | Webben (HTTP), e-post, SSH, databaser, WebSocket | DNS, videosamtal, onlinespel, strömmad video |

Tumregel: **TCP** när allt måste komma fram exakt. **UDP** när det är viktigare att det går fort, och en förlorad bit inte gör så mycket
(ett tappat ljud i ett samtal är bättre än att samtalet stannar).

---

## 3. Portar

En port är ett tal mellan **0 och 65 535** (16 bitar). En anslutning bestäms av fyra saker:
*avsändarens IP och port* och *mottagarens IP och port*.

| Portar | Kallas | Används av |
|---|---|---|
| 0–1023 | Välkända | Standardtjänster (kräver ofta administratörsrätt) |
| 1024–49151 | Registrerade | Program som har "bokat" en port, t.ex. 3306 för MySQL |
| 49152–65535 | Dynamiska | Slumpas fram åt klienten när den ansluter |

### Välkända portar

| Port | Protokoll | Tjänst |
|---|---|---|
| 20, 21 | TCP | FTP (filöverföring) |
| 22 | TCP | SSH (fjärrinloggning) |
| 25 | TCP | SMTP (skicka e-post) |
| 53 | UDP (och TCP) | DNS |
| 67, 68 | UDP | DHCP |
| 80 | TCP | HTTP |
| 443 | TCP | HTTPS |
| 3000 | TCP | Vanlig för Node-program och Grafana |
| 3306 | TCP | MySQL |
| 5432 | TCP | PostgreSQL |
| 6379 | TCP | Redis |
| 8080 | TCP | Vanlig "andra" webbport, t.ex. för test |
| 9090 | TCP | Prometheus |

### Lyssna och ansluta

En server **lyssnar** på en port och väntar på anslutningar. Se vilka portar som lyssnar på din dator:

```powershell
Get-NetTCPConnection -State Listen | Sort-Object LocalPort
netstat -an | findstr LISTEN
```

Bara **ett** program åt gången kan lyssna på en viss port och adress. Därför får du felet
`port is already allocated` om två containrar försöker publicera samma port på datorn.

---

## 4. DNS: namn till adress

Människor minns namn, datorer använder adresser. **DNS** (*Domain Name System*) översätter.

```powershell
nslookup example.com
```

1. Datorn frågar sin DNS-server (oftast routern eller skolans server): *vilken adress har example.com?*
2. Vet den inte svaret frågar den vidare, uppifrån: rotservrarna, `.com`-servrarna, och till sist `example.com`s egen server.
3. Svaret sparas en stund (cache), så att nästa fråga går fort.

| Posttyp | Betyder |
|---|---|
| A | Namn → IPv4-adress |
| AAAA | Namn → IPv6-adress |
| CNAME | Namn → ett annat namn |
| MX | Var domänens e-post ska |

Docker har en egen liten DNS-server i varje nätverk (`127.0.0.11`). Den gör att containrar hittar varandra med namn,
t.ex. `http://api/`. Läs mer i [Docker-nätverk](docker-natverk.md).

---

## 5. HTTP

HTTP är **text**. En förfrågan och ett svar ser ut så här:

```
GET /index.html HTTP/1.1          ← metod, sökväg, version
Host: example.com                 ← headers (namn: värde)
User-Agent: curl/8.5.0
Accept: */*
                                  ← tom rad: slut på headers

HTTP/1.1 200 OK                   ← version, statuskod, text
Content-Type: text/html
Content-Length: 1256
Server: nginx/1.27.0
                                  ← tom rad
<!doctype html> ...               ← innehållet (body)
```

### Metoder

| Metod | Betyder |
|---|---|
| GET | Hämta något |
| POST | Skicka in något nytt (formulär, data) |
| PUT / PATCH | Ändra något |
| DELETE | Ta bort något |
| HEAD | Som GET, men bara headers (`curl.exe -I`) |

### Statuskoder

| Kod | Grupp | Exempel |
|---|---|---|
| 1xx | Information | **101 Switching Protocols** (WebSocket) |
| 2xx | Lyckades | **200 OK** |
| 3xx | Omdirigering | **301 Moved Permanently**, 302, 304 Not Modified |
| 4xx | Klientens fel | **400** Bad Request, **403** Forbidden, **404 Not Found**, **426** Upgrade Required |
| 5xx | Serverns fel | **500** Internal Server Error, **502 Bad Gateway** (proxyn nådde inte servern bakom), 503 |

### curl

```powershell
curl.exe http://localhost:8080          # hämta och visa innehållet
curl.exe -I http://localhost:8080       # bara headers (HEAD)
curl.exe -i http://localhost:8080       # headers och innehåll
curl.exe -v http://localhost:8080       # allt: > det som skickas, < det som kommer tillbaka
```

> I PowerShell: skriv alltid `curl.exe`. Bara `curl` är ett alias för ett annat kommando.

### HTTPS

HTTPS är HTTP inuti en krypterad tunnel (**TLS**), på port 443. Ingen på vägen kan läsa eller ändra innehållet, och
certifikatet bevisar att du pratar med rätt server.

---

## 6. WebSocket

HTTP är *fråga–svar*: servern kan bara svara, aldrig börja prata själv. En chatt behöver att servern kan skicka
meddelanden **när som helst**. Det löser **WebSocket**: en anslutning som hålls öppen åt båda hållen.

En WebSocket börjar som en vanlig HTTP-förfrågan som ber om att få **byta protokoll**:

```
GET /ws HTTP/1.1
Host: localhost:8081
Connection: Upgrade
Upgrade: websocket
Sec-WebSocket-Version: 13
Sec-WebSocket-Key: SGVsbG8sIHdvcmxkIQ==

HTTP/1.1 101 Switching Protocols
Upgrade: websocket
Connection: Upgrade
```

Efter `101` används samma TCP-anslutning för små meddelanden (*frames*) åt båda hållen, så länge någon inte stänger.
En nginx som ska skicka vidare en WebSocket måste därför skicka vidare `Upgrade`- och `Connection`-headers.
Det är därför chattens `default.conf` har de raderna.

---

## Kontrollfrågor

1. Varför använder DNS oftast UDP?
2. Vad betyder `0.0.0.0:8080->80/tcp` i `docker ps`?
3. Vad är skillnaden mellan 404 och 502?

<details>
<summary>Svar</summary>

1. En DNS-fråga är liten och svaret kommer snabbt. Försvinner något frågar man bara igen. Att sätta upp en TCP-anslutning först skulle ta längre tid än själva frågan.
2. Datorn lyssnar på port 8080 på alla sina adresser, och skickar vidare med TCP till port 80 i containern.
3. 404: servern fanns, men inte sidan. 502: proxyn (t.ex. nginx) fick inget svar från servern bakom sig.
</details>

➡️ Övning: [04 – Portar och protokoll](../04-portar-och-protokoll/)
