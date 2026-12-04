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
git pull --no-rebase --no-edit upstream main   # hämta nytt från läraren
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
git add .
git commit -m "Mitt arbete"
git pull --no-rebase --no-edit upstream main
git push
```

Committa alltid ditt eget arbete **först**. Står det `CONFLICT` har både du och läraren ändrat samma rader. Räck upp handen,
eller öppna filen, välj vad som ska stå kvar, ta bort raderna `<<<<<<<`, `=======` och `>>>>>>>`, och kör
`git add .` och `git commit --no-edit`.

Alternativ utan terminal: klicka **Sync fork** på din fork på GitHub, och kör sedan `git pull`.
