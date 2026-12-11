# Övning 03: IP-adresser och subnät

**Läs först:** [Guide: IP-adresser och subnät](../guider/ip-adresser-och-subnat.md)

Containrar, servrar och din dator hittar varandra med **IP-adresser**. Docker delar ut adresser ur **subnät**
och du kommer att se adresser som `172.18.0.3` och `10.10.1.0/24` hela kursen. Här lär du dig läsa dem.

Alla svar skriver du i [`svar.txt`](svar.txt). Skriv **bara svaret**, utan förklaring.
Räkna med papper och penna. Kontrollera gärna med en kompis innan du sparar.

---

## Del A: Binära tal

En IPv4-adress består av fyra tal, **oktetter**, med punkter emellan. Varje oktett är 8 bitar och kan vara 0–255.

| Bit | 128 | 64 | 32 | 16 | 8 | 4 | 2 | 1 |
|---|---|---|---|---|---|---|---|---|
| Exempel: 200 | 1 | 1 | 0 | 0 | 1 | 0 | 0 | 0 |

200 = 128 + 64 + 8 → `11001000`

- **Fråga 1:** Skriv 192 binärt (8 bitar).
- **Fråga 2:** Vad är `10101100` decimalt?
- **Fråga 3:** Hur många bitar har en IPv4-adress totalt?

---

## Del B: Olika sorters adresser

| Adresser | Används till |
|---|---|
| `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` | **Privata** nät: hemma, i skolan, i Docker. Syns inte på internet |
| `127.0.0.0/8` (oftast `127.0.0.1`) | Den egna datorn |
| Allt annat (nästan) | **Publika** adresser på internet |

- **Fråga 4:** Är `10.4.17.200` privat eller publik? (svara *privat* eller *publik*)
- **Fråga 5:** Är `8.8.8.8` privat eller publik?
- **Fråga 6:** Vad kallas adressen `127.0.0.1` (namnet du skriver i webbläsaren)?

---

## Del C: Subnät och CIDR

`/26` efter en adress betyder att de **26 första bitarna** är nätdelen. Resten (32 − 26 = 6 bitar) är värddelen.

Räkna på adressen **`192.168.10.77/26`**:

- **Fråga 7:** Vad är nätmasken skriven som fyra tal (t.ex. `255.255.255.0`)?
- **Fråga 8:** Vad är **nätverksadressen** (den första adressen i subnätet)?
- **Fråga 9:** Vad är **broadcastadressen** (den sista)?
- **Fråga 10:** Hur många **användbara** värdadresser finns i subnätet?
- **Fråga 11:** Vilken är den **första** användbara adressen?
- **Fråga 12:** Vilken är den **sista** användbara adressen?
- **Fråga 13:** Ligger `192.168.10.130` i **samma** subnät? (svara *ja* eller *nej*)

<details>
<summary>Ledtråd: blockstorlek</summary>

Med 6 bitar i värddelen blir varje subnät 2⁶ = 64 adresser stort. Subnäten börjar alltså på 0, 64, 128 och 192
i sista oktetten. Vilket av dem ligger 77 i?
</details>

---

## Del D: Dela upp ett nät

Skolan har fått nätet **`10.20.0.0/24`** och vill dela det i **fyra lika stora** subnät.

- **Fråga 14:** Vilket prefix får varje subnät (t.ex. `/25`)?
- **Fråga 15:** Vad är nätverksadressen för det **tredje** subnätet?

---

## Del E: Din egen dator och Docker

1. Kör `ipconfig` i PowerShell (macOS/Linux: `ip addr` eller `ifconfig`). Leta upp din **IPv4-adress** och **nätmask**.

   **Fråga 16:** Skriv din adress med prefix, t.ex. `192.168.1.23/24`. (Nätmask `255.255.255.0` = `/24`.)

2. Docker har ett eget nät som heter `bridge`. Titta på det:
   ```powershell
   docker network inspect bridge
   ```
   Leta upp raden `"Subnet"`.

   **Fråga 17:** Vilket subnät har Dockers nät `bridge`? (t.ex. `172.17.0.0/16`)

**Fundera på:** din dators adress är privat. Hur kan du ändå surfa på internet? (Sök på *NAT*.)

---

✅ **Klar när** Kursappen visar 17/17 för övning 03. Testa själv innan du pushar: `.\testa.cmd 03`

➡️ Nästa: [Övning 04: Portar och protokoll](../04-portar-och-protokoll/)
