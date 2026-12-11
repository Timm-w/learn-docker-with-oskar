# Övning 05: Egen hemsida med volym

**Läs först:** [Guide: Volymer och bind mounts](../guider/volymer.md)

nginx visar filer från mappen `/usr/share/nginx/html` inuti containern.
Med en **bind mount** kopplar du en mapp på *din dator* till den mappen.

```
./html (din dator)  ◄──── samma filer ────►  /usr/share/nginx/html (container)
```

---

## Uppgift 1: Starta nginx med din mapp

Öppna PowerShell **i den här mappen** (`05-egen-hemsida-volym`) och kör:

```powershell
docker run -d --name minsida -p 8080:80 -v "${PWD}/html:/usr/share/nginx/html:ro" nginx:alpine
```

*(macOS/Linux/Git Bash: skriv `$(pwd)` i stället för `${PWD}`.)*

`:ro` betyder *read-only*: containern får läsa men inte ändra dina filer.

Öppna **http://localhost:8080**.

**Svara i svar.txt, Fråga 1:** Kommandot du körde (på en rad).

## Uppgift 2: Ändra live

Byt texten i `<h1>` i `html/index.html` mot en egen rubrik, spara och ladda om webbläsaren.
Ändringen syns direkt, **utan** att du startar om containern.

## Uppgift 3: Lägg till en sida

Skapa `html/om.html` med en egen rubrik (`<h1>`) och lite text. Besök **http://localhost:8080/om.html**.

## Uppgift 4: Ta bort containern

```powershell
docker rm -f minsida
```

Titta i mappen `html`. Finns dina filer kvar?

**Svara i svar.txt, Fråga 2:** Finns filerna kvar? Svara *ja* eller *nej* och förklara varför.

<details>
<summary>Förklaring</summary>

Filerna ligger i en mapp på din dator. Containern lånar dem bara. Det är huvudpoängen med volymer:
**data överlever containern**.
</details>

---

✅ **Klar när** Kursappen visar 6/6 för övning 05. Testa själv innan du pushar: `.\testa.cmd 05`

➡️ Nästa: [Övning 06: Bygg en egen image](../06-dockerfile/)
