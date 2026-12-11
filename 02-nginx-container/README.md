# Övning 02: Din första nginx-container

**Läs först:** [Guide: Docker-nätverk](../guider/docker-natverk.md)

[nginx](https://nginx.org/) är en snabb webbserver. Du kör den i en container utan att installera något på datorn.
Svaren skriver du i [`svar.txt`](svar.txt).

## Teori: portar

Containern har ett eget nätverk. nginx lyssnar på port **80** *inuti* containern.
För att nå den från webbläsaren måste du **publicera** porten:

```
Din dator :8080  ───►  Container :80 (nginx)
          -p 8080:80
         (dator:container)
```

---

## Uppgift 1: Starta nginx

```powershell
docker run -d --name webb -p 8080:80 nginx:alpine
```

| Del | Betydelse |
|---|---|
| `-d` | *detached*: kör i bakgrunden |
| `--name webb` | ge containern namnet webb |
| `-p 8080:80` | port 8080 på datorn → port 80 i containern |
| `nginx:alpine` | imagen `nginx` med taggen `alpine` (en liten variant) |

Öppna **http://localhost:8080**. Du ska se *Welcome to nginx!*

**Svara i svar.txt, Fråga 1:** Kommandot du startade nginx med (på en rad).
Kontrollen startar en egen kopia med ditt kommando och ser att nginx svarar.

## Uppgift 2: Kontrollera att den kör

```powershell
docker ps
```

**Svara i svar.txt, Fråga 2:** Vad står i kolumnen `PORTS`?

## Uppgift 3: Läs loggarna

Ladda om sidan några gånger och kör sedan:

```powershell
docker logs webb
```

Varje sidvisning syns som en rad.

**Svara i svar.txt, Fråga 3:** Kommandot som visar loggarna för `webb`.

## Uppgift 4: Stoppa och starta

```powershell
docker stop webb      # sidan slutar fungera
docker start webb     # sidan fungerar igen
```

## Uppgift 5: Två containrar och en upptagen port

1. Ta bort `webb`: `docker rm -f webb`
2. Starta två nginx-containrar samtidigt, `webb1` på port 8080 och `webb2` på port 8081.
3. Försök starta en tredje med `-p 8080:80`. Vad händer?

<details>
<summary>Ledtråd</summary>

Båda använder port 80 *inuti* sin container. Det går bra eftersom varje container har sitt eget nätverk.
Men två containrar kan inte dela på samma port på *din dator*.
</details>

**Svara i svar.txt:**
- **Fråga 4:** Felmeddelandet när porten redan är upptagen (den viktigaste delen).
- **Fråga 5:** Ett kommando som tar bort **både** `webb1` och `webb2` på en gång, även om de kör.

---

✅ **Klar när** Kursappen visar 6/6 för övning 02. Testa själv innan du pushar: `.\testa.cmd 02` Städa sedan: `docker rm -f webb1 webb2`

➡️ Nästa: [Övning 03: IP-adresser och subnät](../03-ip-och-subnat/)
