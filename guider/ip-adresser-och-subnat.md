# IP-adresser och subnät

Varje enhet i ett nätverk, din dator, en server eller en container, har en **IP-adress**. Den fungerar som en
postadress: den talar om **vart** ett paket ska. Den här guiden handlar om IPv4, den vanligaste sortens adress.

---

## 1. En IPv4-adress består av 32 bitar

```
   192   .   168   .    10   .    77
11000000  10101000  00001010  01001101
 oktett 1  oktett 2  oktett 3  oktett 4
```

- En adress är **32 bitar** (ettor och nollor). Det är svårt att läsa, så vi delar upp den i fyra delar om 8 bitar,
  **oktetter**, och skriver varje del som ett vanligt tal.
- En oktett kan vara 0–255, eftersom 8 bitar ger 2⁸ = 256 olika värden.
- Totalt finns 2³² ≈ 4,3 miljarder IPv4-adresser. Det räcker inte till alla enheter i världen, och därför finns
  privata adresser och NAT (se nedan) och den nyare IPv6.

### Räkna mellan binärt och decimalt

Varje bit har ett värde. Lägg ihop värdena för de bitar som är 1:

| Bit | 128 | 64 | 32 | 16 | 8 | 4 | 2 | 1 | Summa |
|---|---|---|---|---|---|---|---|---|---|
| `10101000` | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 128 + 32 + 8 = **168** |
| `01001101` | 0 | 1 | 0 | 0 | 1 | 1 | 0 | 1 | 64 + 8 + 4 + 1 = **77** |

**Från decimalt till binärt:** börja från vänster. Får 128 plats? Skriv 1 och dra av. Får 64 plats i det som är kvar? Och så vidare.

77: 128 får inte plats (0). 64 får plats (1), kvar 13. 32 (0). 16 (0). 8 (1), kvar 5. 4 (1), kvar 1. 2 (0). 1 (1). → `01001101`

---

## 2. Nätdel och värddel

En adress har två delar: **vilket nät** och **vilken enhet i nätet**. Var gränsen går bestäms av **prefixet**:

```
192.168.10.77/24
              ^^^ de 24 första bitarna är nätdelen

11000000.10101000.00001010 . 01001101
└──────── nätdel (24) ────┘   └ värddel (8) ┘
```

Två enheter med **samma nätdel** ligger i samma **subnät** och kan prata direkt med varandra.
Vill de nå en adress i ett annat nät skickar de paketet till sin **gateway** (routern), som skickar det vidare.

### Nätmask

Prefixet kan också skrivas som en **nätmask**: ettor för nätdelen, nollor för värddelen.

| Prefix | Nätmask | Bitar i värddelen | Adresser | Användbara |
|---|---|---|---|---|
| /8 | 255.0.0.0 | 24 | 16 777 216 | 16 777 214 |
| /16 | 255.255.0.0 | 16 | 65 536 | 65 534 |
| /24 | 255.255.255.0 | 8 | 256 | 254 |
| /25 | 255.255.255.128 | 7 | 128 | 126 |
| /26 | 255.255.255.192 | 6 | 64 | 62 |
| /27 | 255.255.255.224 | 5 | 32 | 30 |
| /28 | 255.255.255.240 | 4 | 16 | 14 |
| /30 | 255.255.255.252 | 2 | 4 | 2 |

Den sista oktetten i nätmasken för /26: `11000000` = 128 + 64 = **192**.

---

## 3. Räkna på ett subnät

I varje subnät är två adresser reserverade:

- **Nätverksadressen**: den första, där alla värdbitar är 0. Den betecknar själva nätet.
- **Broadcastadressen**: den sista, där alla värdbitar är 1. Ett paket dit går till alla i nätet.

Resten är **användbara** adresser för enheter: 2^(värdbitar) − 2.

### Exempel: 172.20.5.200/27

1. Värdbitar: 32 − 27 = 5. Blockstorlek: 2⁵ = **32**.
2. Subnäten börjar på 0, 32, 64, 96, 128, 160, **192**, 224 i sista oktetten. 200 ligger i blocket som börjar på 192.
3. Nätverksadress: **172.20.5.192**
4. Broadcast: nästa block börjar på 224, så broadcast är **172.20.5.223**
5. Användbara: **172.20.5.193 – 172.20.5.222**, alltså 32 − 2 = **30** stycken.

> **Knep:** blockstorleken är 256 minus det sista talet i nätmasken. /27 → 255.255.255.224 → 256 − 224 = 32.

### Ligger två adresser i samma subnät?

Ta reda på nätverksadressen för båda. Är den samma ligger de i samma subnät.
`172.20.5.200/27` och `172.20.5.230/27`: den första ligger i blocket 192, den andra i blocket 224. **Olika subnät.**

---

## 4. Dela upp ett nät

Varje extra bit i prefixet **halverar** nätet och ger dubbelt så många subnät.

`192.168.0.0/24` delat i **två**: /25 → `192.168.0.0/25` och `192.168.0.128/25`.

`192.168.0.0/24` delat i **åtta**: 8 = 2³, alltså 3 bitar till → /27. Blockstorlek 32:
`.0`, `.32`, `.64`, `.96`, `.128`, `.160`, `.192`, `.224`.

---

## 5. Speciella adresser

| Adresser | Namn | Används till |
|---|---|---|
| `10.0.0.0/8` | privat | Stora företagsnät, molntjänster, ofta i Docker |
| `172.16.0.0/12` (172.16 – 172.31) | privat | Dockers standardnät (`172.17.0.0/16`, `172.18.0.0/16` …) |
| `192.168.0.0/16` | privat | Hemmanät, skolnät |
| `127.0.0.0/8` | loopback | Den egna datorn. `127.0.0.1` = `localhost` |
| `0.0.0.0` | alla | "Lyssna på alla nätverkskort" (syns i `docker ps`: `0.0.0.0:8080->80`) |
| `169.254.0.0/16` | link-local | Datorn fick ingen adress från DHCP |
| Allt annat | publikt | Adresser på internet |

**Privata adresser** kan användas av vem som helst, i hur många nät som helst, men syns inte på internet.

### NAT

Din dator har en privat adress, t.ex. `192.168.1.23`. När den hämtar en webbsida byter routern ut avsändaradressen
mot sin egen **publika** adress, och byter tillbaka när svaret kommer. Det kallas **NAT** (*Network Address Translation*).
Docker gör samma sak: containrarna har privata adresser, och `-p 8080:80` är en sorts NAT från din dator in till containern.

### DHCP

Oftast skriver ingen in adressen för hand. När datorn ansluter till nätet frågar den en **DHCP-server** (oftast routern),
som delar ut adress, nätmask, gateway och DNS-server. Docker gör samma sak för containrar i sina nät.

---

## 6. Se din egen adress

**Windows (PowerShell):**
```powershell
ipconfig
```
```
Wireless LAN adapter Wi-Fi:
   IPv4 Address. . . . . . . . . . . : 192.168.1.23
   Subnet Mask . . . . . . . . . . . : 255.255.255.0
   Default Gateway . . . . . . . . . : 192.168.1.1
```

**macOS/Linux:** `ip addr` eller `ifconfig`.

Här: adressen `192.168.1.23/24`, nätet `192.168.1.0/24`, gatewayen (routern) `192.168.1.1`.

---

## 7. IPv6, kort

IPv6-adresser är **128 bitar** och skrivs i hexadecimal form med kolon: `2001:db8:85a3::8a2e:370:7334`.
`::` betyder "nollor här". Loopback är `::1`. Det finns så många IPv6-adresser att varje enhet kan få en publik adress.
I kursen använder vi IPv4.

---

## Kontrollfrågor

1. Hur många användbara adresser finns i ett /28-nät?
2. Vad är nätverksadressen för `10.1.2.130/25`?
3. Ligger `192.168.1.10/24` och `192.168.2.10/24` i samma subnät?
4. Varför har containrar oftast adresser som börjar på `172.`?

<details>
<summary>Svar</summary>

1. 2⁴ − 2 = 14
2. Blockstorlek 128 → blocken börjar på 0 och 128 → `10.1.2.128`
3. Nej, den tredje oktetten skiljer sig och ingår i nätdelen (/24).
4. Docker väljer sina nät ur det privata området `172.16.0.0/12`.
</details>

➡️ Övning: [03 – IP-adresser och subnät](../03-ip-och-subnat/)
