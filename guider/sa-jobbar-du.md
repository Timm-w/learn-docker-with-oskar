# Så jobbar du i kursen

Den här guiden beskriver **hur det är tänkt att du ska arbeta**, från första lektionen till sista.
Läs den först och kom tillbaka hit när du är osäker på vad nästa steg är.

---

## Helheten

Det finns **tre platser** där kursens filer finns:

```
 ┌─────────────────────────┐
 │  LÄRARENS REPO          │   Här lägger läraren ut nya övningar.
 │  (på GitHub)            │   Du kan läsa, men inte ändra.
 └───────────┬─────────────┘
             │  1. Fork (en gång)
             │  5. Hämta uppdateringar (ibland)
             ▼
 ┌─────────────────────────┐
 │  DIN FORK               │   Din egen kopia. Här rättas ditt arbete
 │  (på GitHub)            │   automatiskt, och läraren kan se hur långt du har kommit.
 └───────────┬─────────────┘
       ▲     │  2. Clone (en gång)
       │     ▼
       │ ┌─────────────────────────┐
       │ │  DIN DATOR              │   Här kör du Docker, skriver filer och svar.
       │ │  (lokal klon)           │   Kursappen visar resultatet direkt.
       │ └───────────┬─────────────┘
       │             │  3. Commit (spara en version)
       └─────────────┘  4. Push (skicka upp till din fork)
```

Mer om varför: [Git och GitHub](git-och-github.md).

---

## Kursappen

**Kursappen** är din dashboard. Den:

- **kontrollerar dina övningar varje gång du sparar en fil**, och visar vad som är klart och vad som är kvar
- visar en förklaring när något inte är rätt än
- visar **all läsning**: README, guider och övningar, med en meny och sökning, så att du hittar rätt
- sparar och pushar ditt arbete av sig själv några minuter efter att du har sparat

Kursappen är **din egen**. Den skickar ingenting till läraren. Läraren ser bara det som är pushat till GitHub.

Installera den en gång med **`installera.cmd`** i repomappen. Sedan startar du **Kursappen Docker** från Start-menyn,
och den öppnas på **http://localhost:5283**. Den körs i Docker, så den behöver bara Docker Desktop.
När läraren uppdaterar Kursappen (och du har hämtat med `git pull`) startar den om av sig själv.

> När Kursappen kontrollerar en övning startar den **egna, tillfälliga kopior** av dina containrar, utan portar och med andra namn.
> Dina egna containrar rörs aldrig. Kopiorna tas bort direkt efteråt.

Första gången en övning med en ny image kontrolleras tar det längre tid, eftersom imagen laddas ner.

---

## Varje lektion

1. Starta **Docker Desktop** och **Kursappen Docker** från Start-menyn.
2. Öppna PowerShell i repomappen: `cd C:\github-repos\learn-docker-with-oskar`
3. Hämta nytt från läraren: `.\uppdatera.cmd` (använd inte Sync fork på GitHub)
4. Läs **guiden** som övningen hänvisar till, sedan övningens **README**.
5. Gör uppgifterna. Spara. Titta i Kursappen.
6. Testa själv: `.\testa.cmd 05` (byt 05 mot övningens nummer). Samma kontroller som autorättningen.
7. Spara en version och skicka in:
   ```powershell
   git add .
   git commit -m "Gjort övning 05 uppgift 1-4"
   git push
   ```

## Två sorters uppgifter

| Sort | Så gör du | Exempel |
|---|---|---|
| **Svar** | Skriv svaret i övningens `svar.txt`, efter `Fråga N:` på samma rad | `Fråga 3: 255.255.255.192` |
| **Filer** | Skriv eller ändra filerna som README säger | `Dockerfile`, `compose.yaml`, `chatt/server/server.js` |
| **Python-funktioner** | Skriv koden i funktionerna, kör `python prova.py` och se `RÄTT` | `natverk.py` i övning 17 |
| **Bilder** | Ta ett skärmklipp och spara det i övningens mapp `bilder`, med exakt det namn som README säger | `11-chatten/bilder/chattovning-02-websocket.png` |

Kommandon i `svar.txt` skrivs på **en** rad. Räknefrågor: skriv **bara** svaret, utan förklaring.

## Bilder och skärmklipp

Vissa uppgifter ber om en bild: ett skärmklipp eller ett foto av en ritning. Kontrollen ser att bilden finns.

**Var:** i mappen `bilder` i **övningens** mapp, t.ex. `11-chatten/bilder/`. Där finns en `README.md` som listar exakt vilka bilder som ska finnas.

**Namn:** exakt det namn som står i övningen, med **små bokstäver**, **bindestreck** och **utan å, ä, ö och mellanslag**.
Slutet ska vara `.png` eller `.jpg`.

| Rätt | Fel |
|---|---|
| `chattovning-02-websocket.png` | `Skärmbild 2026-12-04 141233.png` |
| `scenario-a.png` | `Scenario A.PNG` eller `scenario_a.png` |

**Så tar du ett skärmklipp i Windows:**

1. Tryck **Windows + Shift + S** och dra en ruta runt det du vill ha med.
2. Klicka på notisen som dyker upp nere till höger. **Klippverktyget** öppnas.
3. Klicka på **Spara** (eller Ctrl + S). Gå till övningens mapp `bilder`, skriv namnet, och välj **PNG**.

Har bilden redan sparats någon annanstans (t.ex. i *Bilder → Skärmbilder*), flytta den i Utforskaren och byt namn med **F2**.

**Foto av en ritning:** fotografera med mobilen, skicka bilden till datorn och spara den som `.jpg` med rätt namn.
Bilder får vara högst 5 MB.

**Skicka in:** bilderna följer med som vanligt: `git add .`, `git commit` och `git push`.

> Kontrollera i Kursappen att bilden blev grön. Står det *Spara bilden som …*: jämför namnet tecken för tecken.

## Rättningen

| Var | När | Visar |
|---|---|---|
| **Kursappen** | Varje gång du sparar | Alla uppgifter, med förklaring när något inte är rätt |
| **`.\testa.cmd 05`** | När du kör det | Samma sak i terminalen. Bra innan du pushar |
| **GitHub Actions** | Varje gång du pushar | Samma kontroller. Fliken **Actions** i din fork |
| **Läraren** | När du (eller Kursappen) har pushat | Hur långt du har kommit på GitHub |

Du kan pusha hur ofta du vill. Varje push rättas på nytt.

---

## När något går fel

1. **Läs felmeddelandet.** Den sista raden med `error` är oftast viktigast.
2. Läs [Felsökning](felsokning.md) och gå igenom stegen i ordning.
3. Titta i Kursappen: förklaringen under uppgiften säger ofta vad som saknas.
4. Fråga en kompis.
5. Räck upp handen. Visa vad du har provat.

| Problem | Lösning |
|---|---|
| Kursappen öppnas inte | Starta den med `.\dashboard.cmd`, så syns felet i fönstret |
| Kursappen säger *Docker svarar inte* | Starta Docker Desktop och vänta tills valen i aktivitetsfältet slutar röra sig |
| *Kunde inte hämta en image från Docker Hub* | Internet? Skolans nät kan stoppa Docker Hub. Visa läraren |
| `git push` ger `403` | Du har klonat lärarens repo i stället för din fork. Se README, *Om något strular* |
