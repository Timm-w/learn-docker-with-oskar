# Övning 01: Hej Docker

**Läs först:** [Guide: Vad är Docker?](../guider/vad-ar-docker.md)

Du kör dina första containrar och lär dig skillnaden mellan en **image** och en **container**.
Svaren skriver du i [`svar.txt`](svar.txt).

| Uppgift | Vad du gör | Rättas |
|---|---|---|
| 1–5 | Kör kommandon och svara på frågor | Automatiskt (svar.txt) |

---

## Teori: image och container

- En **image** är en färdig mall: operativsystemsfiler, program och inställningar. Den ändras inte.
- En **container** är en *körande instans* av en image. Du kan starta många containrar från samma image.

> Liknelse: imagen är ett **recept**, containern är **kakan** du bakade från receptet.

```
   Image (nginx)  ──docker run──►  Container 1
                  ──docker run──►  Container 2
```

---

## Uppgift 1: Din första container

```powershell
docker run hello-world
```

Läs texten som skrivs ut. Den förklarar själv vad som hände i fyra steg.

**Svara i svar.txt, Fråga 1:** Vad står på den första raden med text som hello-world skriver ut?

## Uppgift 2: Lista containrar

```powershell
docker ps
docker ps -a
```

Varför syns `hello-world` bara i den ena listan?

<details>
<summary>Förklaring</summary>

Containern körde sitt program (skrev ut text) och avslutades direkt. En container lever bara så länge
dess huvudprocess kör. `docker ps` visar bara containrar som kör.
</details>

**Svara i svar.txt, Fråga 2:** Vilket kommando listar *alla* containrar, även stoppade?

## Uppgift 3: Lista images

```powershell
docker images
```

Imagen `hello-world` laddades ner första gången och finns nu på din dator.

**Svara i svar.txt, Fråga 3:** Varifrån hämtade Docker imagen? (Läs utskriften från uppgift 1.)

## Uppgift 4: Ett skal i en container

```powershell
docker run -it --rm alpine sh
```

Nu är du *inne i* en liten Linux-container. Prova:

```sh
cat /etc/os-release
ls /
whoami
exit
```

| Flagga | Betydelse |
|---|---|
| `-i` | interaktiv (håll inmatningen öppen) |
| `-t` | ge en terminal |
| `--rm` | ta bort containern när den avslutas |

**Svara i svar.txt:**
- **Fråga 4:** Vilken flagga gör att containern tas bort när den avslutas?
- **Fråga 5:** Vad står efter `ID=` i `/etc/os-release`?

## Uppgift 5: Städa

```powershell
docker ps -a
docker rm <CONTAINER-ID eller NAMN>
```

Du behöver bara skriva de första 2–3 tecknen av ID:t.

---

✅ **Klar när** Kursappen visar 5/5 för övning 01. Testa själv innan du pushar: `.\testa.cmd 01`

➡️ Nästa: [Övning 02: Din första nginx-container](../02-nginx-container/)
