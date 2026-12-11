# Git och GitHub

**Git** är ett program som sparar **versioner** av dina filer. **GitHub** är en webbplats där git-repon kan ligga, så att
de kan delas. I kursen använder du båda.

## Ord du behöver kunna

| Ord | Betyder |
|---|---|
| **Repo** (repository) | En mapp som git håller koll på, med hela historiken |
| **Commit** | En sparad version, med ett meddelande om vad som ändrats |
| **Push** | Skicka dina commits från datorn till GitHub |
| **Pull** | Hämta nya commits från GitHub till datorn |
| **Fork** | En egen kopia av någon annans repo, på GitHub |
| **Clone** | En kopia av ett repo, på din dator |
| **Remote** | Ett smeknamn för ett repo på GitHub: `origin` (din fork), `upstream` (lärarens) |

## Varför fork?

```
 Lärarens repo ──fork──► Din fork ──clone──► Din dator
       │                    ▲                    │
       │ upstream           │ origin  ◄──push────┘
       └─────────pull───────────────────────────►
```

- **Alla har samma material**, och läraren kan lägga till och rätta övningar under kursen.
- **Du kan inte förstöra originalet.** Du arbetar i din egen kopia.
- **Ditt arbete sparas på GitHub**, som säkerhetskopia och portfolio.
- **Din fork rättas automatiskt**, och läraren ser hur långt du har kommit.
- Det är så man arbetar i öppen källkod och på många företag.

## De vanligaste kommandona

```powershell
git status                          # vad har ändrats? kör den ofta
git add .                           # välj alla ändringar
git commit -m "Gjort övning 03"     # spara en version
git push                            # skicka till din fork
.\uppdatera.cmd                                # hämta nytt från läraren (se nedan)
git log --oneline                   # historiken
git diff                            # exakt vad du har ändrat
git restore fil.txt                 # ångra ändringar i en fil (som inte är committade)
git remote -v                       # vart origin och upstream pekar
```

## Bra commit-meddelanden

Skriv **vad** du gjorde, så att du hittar tillbaka: `Övning 09: två nätverk med egna subnät`,
inte `fix` eller `asdf`.

## Filer som inte ska till GitHub

Filen `.gitignore` listar filer som git inte ska ta med, t.ex. `node_modules/` och `.env`. Lägg aldrig lösenord
eller nycklar i ett repo, inte ens ett privat.

## Hämta lärarens uppdateringar

```powershell
.\uppdatera.cmd
```

Skriptet gör samma sak som de här kommandona:

```powershell
git add .
git commit -m "Mitt arbete"                               # 1. spara ditt arbete först
git pull --no-rebase --no-edit -X ours upstream main      # 2. hämta och slå ihop
git push                                                  # 3. skicka till din fork
```

**Merge-konflikt** (`CONFLICT`) betyder att både du och läraren har ändrat samma rader i samma fil. Git vet inte vilka
rader som ska stå kvar. `-X ours` säger: *välj mina rader vid krock*. Allt annat från läraren kommer med.
Skriptet avbryter också en gammal konflikt som har fastnat (`git merge --abort`).

> ⚠️ **Använd inte knappen Sync fork på GitHub.** Har både du och läraren ändrat samma fil erbjuder den
> *Discard commits* (raderar ditt arbete) eller *Open pull request* (skickar dina svar till läraren). Tryck på ingen av dem.
> Kör `.\uppdatera.cmd` i stället.
