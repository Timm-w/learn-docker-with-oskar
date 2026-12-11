# Python för nätverk

Python är ett av de vanligaste språken för nätverk, drift och automatisering: det är kort att skriva, finns på nästan
alla servrar och har allt för nätverk i standardbiblioteket. Skriv `python --version` i PowerShell.
Saknas Python: `winget install -e --id Python.Python.3.13`, och öppna sedan ett nytt PowerShell-fönster.

```powershell
python --version        # eller: py --version
python                  # interaktivt läge: prova kod direkt (avsluta med exit())
python prova.py         # kör ett program
```

---

## 1. Python om du kan C#

| C# | Python |
|---|---|
| `int tal = 5;` | `tal = 5` (ingen typ behövs) |
| `string namn = "Anna";` | `namn = "Anna"` |
| `$"Hej {namn}"` | `f"Hej {namn}"` |
| `if (a > 5) { ... } else { ... }` | `if a > 5:` och indrag, `else:` |
| `for (int i = 0; i < 5; i++)` | `for i in range(5):` |
| `foreach (var x in lista)` | `for x in lista:` |
| `List<int> tal = new() { 1, 2 };` | `tal = [1, 2]` |
| `Dictionary<string, int>` | `{"a": 1, "b": 2}` |
| `static int Summa(int a, int b) { return a + b; }` | `def summa(a, b):` och `return a + b` |
| `null` / `true` / `false` | `None` / `True` / `False` |
| `&&` / `\|\|` / `!` | `and` / `or` / `not` |
| `try { } catch (Exception e) { }` | `try:` och `except Exception as e:` |
| `// kommentar` | `# kommentar` |

**Indrag är syntax.** Det som hör till en `if`, `for` eller `def` ska ha fyra mellanslag mer än raden ovanför.

```python
def hamta_storsta(tal):
    """Texten inom tre citattecken beskriver funktionen (docstring)."""
    storsta = tal[0]
    for t in tal:
        if t > storsta:
            storsta = t
    return storsta

print(hamta_storsta([3, 9, 4]))     # 9
```

### Bra att kunna

```python
lista = [1, 2, 3]
lista.append(4)                      # lägg till
len(lista)                           # 4
[x * 2 for x in lista]               # [2, 4, 6, 8]  (list comprehension)
"a.b.c".split(".")                   # ["a", "b", "c"]
".".join(["a", "b", "c"])            # "a.b.c"
int("42"), str(42), float("3.5")     # gör om mellan typer
a, b = "192.168", "10.77"            # flera variabler på en gång
"hej".upper()                        # "HEJ"
text.strip()                         # ta bort mellanslag och radslut i början och slutet
```

---

## 2. Bitar och adresser

Python räknar med **bitoperatorer** precis som C#:

| Operator | Betyder | Exempel |
|---|---|---|
| `&` | OCH: 1 där båda är 1 | `0b1100 & 0b1010 == 0b1000` |
| `\|` | ELLER: 1 där någon är 1 | `0b1100 \| 0b1010 == 0b1110` |
| `~` | INTE: vänd alla bitar | |
| `<<` / `>>` | flytta bitar åt vänster/höger | `1 << 8 == 256` |

```python
format(192, "08b")        # "11000000"
int("11000000", 2)        # 192
0xFFFFFFFF                # 32 ettor
```

**Nätverksadress** = adressen `&` nätmasken. **Broadcast** = adressen `|` de inverterade bitarna i masken.
Det är exakt samma sak som du räknade för hand i [övning 03](../03-ip-och-subnat/).

### Modulen ipaddress

```python
import ipaddress
nat = ipaddress.ip_network("192.168.10.77/26", strict=False)
nat.network_address        # 192.168.10.64
nat.broadcast_address      # 192.168.10.127
nat.netmask                # 255.255.255.192
list(nat.hosts())[:3]      # de tre första användbara adresserna
ipaddress.ip_address("10.4.17.200").is_private   # True
list(ipaddress.ip_network("10.20.0.0/24").subnets(new_prefix=26))   # dela i fyra
```

---

## 3. socket: prata direkt med TCP

`socket` är det lägsta lagret du kan använda: en anslutning som skickar och tar emot **bytes**.

### Klient

```python
import socket

with socket.create_connection(("localhost", 8080), timeout=5) as s:    # TCP-anslutning (handskakningen)
    s.sendall(b"GET / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n")
    data = s.recv(4096)                                                  # högst 4096 byte åt gången
print(data.decode())
```

- `b"..."` är **bytes**. Text blir bytes med `.encode()`, och tillbaka med `.decode()`.
- `recv` returnerar det som har kommit **hittills**. Ett svar kan komma i flera delar. Läs tills `recv` returnerar `b""`: då har servern stängt.
- `timeout` gör att programmet inte väntar för evigt.

### Server

```python
server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)   # IPv4 och TCP
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1) # porten kan användas direkt igen
server.bind(("0.0.0.0", 7000))                               # alla nätverkskort, port 7000
server.listen()
while True:
    anslutning, adress = server.accept()                     # väntar tills en klient ansluter
    print("Ansluten:", adress)
    data = anslutning.recv(1024)
    anslutning.sendall(data.upper())
    anslutning.close()
```

**`0.0.0.0` eller `127.0.0.1`?** I en container måste servern lyssna på `0.0.0.0`. Annars når bara containern själv den,
och `-p 7000:7000` fungerar inte.

### Flera klienter: trådar

`accept()` och `recv()` **väntar**. Medan servern väntar på en klient kan den inte svara någon annan.
En **tråd** per klient löser det:

```python
import threading

def hantera(anslutning, adress):
    ...

while True:
    anslutning, adress = server.accept()
    threading.Thread(target=hantera, args=(anslutning, adress), daemon=True).start()
```

### UDP

```python
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.sendto(b"hej", ("192.168.1.255", 5282))      # inget connect: skicka bara
data, avsandare = s.recvfrom(1024)
```

Så hittar Kursappen lärarpanelen: den skickar `LARARPANEL?` med UDP till alla i nätet (broadcast), och panelen svarar.

### DNS och felhantering

```python
socket.gethostbyname("example.com")            # "93.184.215.14"

try:
    socket.create_connection(("localhost", 9999), timeout=1)
except ConnectionRefusedError:
    print("Ingen lyssnar på porten")
except socket.timeout:
    print("Inget svar alls")
except OSError as fel:
    print("Annat nätverksfel:", fel)
```

---

## 4. HTTP med urllib

För vanliga HTTP-anrop finns `urllib` i standardbiblioteket. Den sköter headers, omdirigeringar och delade svar åt dig.

```python
import json
import urllib.request

with urllib.request.urlopen("http://localhost:9090/api/v1/query?query=up", timeout=5) as svar:
    print(svar.status)                 # 200
    data = json.load(svar)             # gör om JSON till dict och listor
print(data["data"]["result"][0]["value"])
```

Statuskoder 400 och uppåt blir ett undantag: `urllib.error.HTTPError` (med `.code`). Ingen svarar alls: `urllib.error.URLError`.

> Utanför kursen används ofta biblioteket `requests` (`pip install requests`). Det gör samma sak med kortare kod.

---

## 5. Python i en container

```dockerfile
FROM python:3.13-alpine
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt     # bibliotek, om programmet behöver några
COPY *.py .
CMD ["python", "-u", "server.py"]
```

`-u` gör att utskrifter syns direkt i `docker logs`. Utan den samlar Python ihop utskrifterna innan de skrivs.

## Säkerhet och vett

- Prova bara mot **egna** datorer och containrar. Att skanna andras portar är olagligt utan tillstånd.
- Lita aldrig på data som kommer över nätet: kontrollera längd och format, och kör den aldrig som kod.

➡️ Övning: [17 – Python och nätverk](../17-python-natverk/)
