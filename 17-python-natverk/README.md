# Övning 17: Python och nätverk

**Läs först:** [Guide: Python för nätverk](../guider/python-natverk.md)
**Bra att ha gjort:** övning 03 (subnät) och 04 (portar och protokoll). Nu gör du samma saker i kod.

Du behöver Python på datorn (`python --version`). Saknas det: `winget install -e --id Python.Python.3.13`,
och öppna sedan ett nytt PowerShell-fönster. Här skriver du funktioner som räknar på adresser,
pratar med nätverket och till sist en egen **server** som körs i en container.

```
17-python-natverk/
├── natverk.py      ← här skriver du funktionerna (uppgift 1–9)
├── prova.py        kör dina funktioner och visar RÄTT eller FEL
└── eko/
    ├── server.py   ← din ekoserver (uppgift 10–11)
    └── Dockerfile  färdig
```

## Så jobbar du

1. Öppna `natverk.py`. Varje funktion har en beskrivning och exempel. Ta bort `raise NotImplementedError` och skriv koden.
2. **Kör programmet** och se vad din kod gör:
   ```powershell
   cd 17-python-natverk
   python prova.py
   ```
   *(Fungerar inte `python`? Prova `py`.)*
3. När `prova.py` visar `RÄTT`: spara, och se resultatet i Kursappen. Kontrollen provar fler värden än `prova.py`.

---

## Del A: Adresser och subnät (uppgift 1–6)

Gör det **utan** modulen `ipaddress` först. Det är samma räkning som i övning 03, men med bitar i stället för penna.

| Uppgift | Funktion | Ledtråd |
|---|---|---|
| 1 | `binart(192)` → `"11000000"` | `format(tal, "08b")` eller `bin(tal)` |
| 2 | `natmask(26)` → `"255.255.255.192"` | 26 ettor följda av nollor: `(0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF` |
| 3 | `natverksadress("192.168.10.77/26")` → `"192.168.10.64"` | adressen **OCH** masken (`&`) |
| 4 | `broadcast(...)` → `"192.168.10.127"` | adressen **ELLER** inverterade masken (`\|` och `~`) |
| 5 | `antal_vardar(26)` → `62` | `2 ** (32 - prefix) - 2` |
| 6 | `samma_subnat(a, b, 26)` | samma nätverksadress? |

<details>
<summary>Ledtråd: gör om en adress till ett enda tal</summary>

```python
def till_tal(adress):
    a, b, c, d = (int(x) for x in adress.split("."))
    return (a << 24) | (b << 16) | (c << 8) | d

def till_adress(tal):
    return ".".join(str((tal >> skift) & 255) for skift in (24, 16, 8, 0))
```
`<<` flyttar bitarna åt vänster: `192 << 24` lägger 192 i den första oktetten.
</details>

**När allt är grönt:** jämför med Pythons egen modul. Samma svar?

```python
import ipaddress
nat = ipaddress.ip_network("192.168.10.77/26", strict=False)
print(nat.network_address, nat.broadcast_address, nat.num_addresses - 2, nat.netmask)
```

## Del B: Prata med nätverket (uppgift 7–9)

### Uppgift 7: DNS

`sla_upp("localhost")` → `"127.0.0.1"`. Använd `socket.gethostbyname`. Prova `sla_upp("example.com")` i `prova.py`.

### Uppgift 8: Är porten öppen?

`port_oppen(vard, port)` försöker ansluta med TCP och svarar `True` eller `False`. Prova med din nginx från övning 02
(`port_oppen("localhost", 8080)`) och en port där ingenting lyssnar.

> ⚠ Prova bara mot **dina egna** datorer och containrar. Att leta efter öppna portar hos andra (portskanning) är inte okej utan lov.

### Uppgift 9: HTTP med socket

`http_get(vard, port, sokvag)` skickar en HTTP-förfrågan **för hand** med `socket`, precis som du gjorde med `nc` i övning 04,
och returnerar `(statuskod, innehåll)`. Statuskoden ska vara ett tal. Använd inte `urllib` här: poängen är att se att HTTP bara är text.

<details>
<summary>Ledtråd</summary>

```python
with socket.create_connection((vard, port), timeout=5) as s:
    s.sendall(f"GET {sokvag} HTTP/1.1\r\nHost: {vard}\r\nConnection: close\r\n\r\n".encode())
    svar = b""
    while True:
        bit = s.recv(4096)
        if not bit:            # servern har stängt: allt har kommit
            break
        svar += bit
huvud, _, kropp = svar.partition(b"\r\n\r\n")
forsta_raden = huvud.split(b"\r\n")[0]      # b"HTTP/1.1 200 OK"
```
</details>

---

## Del C: En egen server i en container (uppgift 10–11)

### Uppgift 10: Ekoservern

Skriv klart `eko/server.py`: en TCP-server på port 7000 som skickar tillbaka varje rad med **stora bokstäver**.

```powershell
cd eko
docker build -t eko .
docker run -d --name eko -p 7000:7000 eko
python -c "import socket; s=socket.create_connection(('localhost',7000)); s.sendall(b'hej\n'); print(s.recv(100))"
docker logs eko
```

Svaret ska vara `b'HEJ\n'`.

<details>
<summary>Ledtråd: läsa rader från en anslutning</summary>

```python
anslutning, adress = server.accept()
with anslutning, anslutning.makefile("rwb") as fil:
    for rad in fil:                         # en rad i taget, tills klienten stänger
        fil.write(rad.decode().upper().encode())
        fil.flush()
```
</details>

### Uppgift 11: Flera klienter samtidigt

Med en enda loop kan servern bara prata med **en** klient åt gången. Nästa får vänta tills den första stänger.
Prova: öppna två anslutningar, och skicka från den andra. Lös det med en **tråd** per klient:

```python
import threading
threading.Thread(target=hantera, args=(anslutning, adress), daemon=True).start()
```

Bygg om imagen och starta om containern efter varje ändring.

---

✅ **Klar när** Kursappen visar 11/11 för övning 17. Testa själv innan du pushar: `.\testa.cmd 17` Städa: `docker rm -f eko`

➡️ Nästa: [Övning 18: Automatisering med Python](../18-python-automatisering/)
