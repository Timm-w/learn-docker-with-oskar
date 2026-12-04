# Dockerfile

En `Dockerfile` är receptet för en image. Docker läser den uppifrån och ned, och varje instruktion blir ett **lager**.

```dockerfile
FROM node:22-alpine              # 1. utgå från en färdig image
WORKDIR /app                     # 2. gå till mappen /app (skapas om den saknas)
COPY package.json .              # 3. kopiera in listan med beroenden
RUN npm install --omit=dev       # 4. installera dem (körs när imagen BYGGS)
COPY server.js .                 # 5. kopiera in programmet
EXPOSE 3000                      # 6. dokumentera porten
CMD ["node", "server.js"]        # 7. körs när en CONTAINER startar
```

```powershell
docker build -t chatt-server:1.0 ./server
```

`-t` ger imagen namn och tagg. Sista argumentet är **byggkontexten**: mappen vars filer skickas till Docker och som
`COPY` kan hämta från. Filer utanför den mappen går inte att kopiera in.

## Instruktionerna

| Instruktion | Gör |
|---|---|
| `FROM image:tagg` | Basimagen. Måste stå först |
| `WORKDIR /sökväg` | Arbetsmapp för resten av instruktionerna och för containern |
| `COPY källa mål` | Kopierar filer från byggkontexten in i imagen |
| `RUN kommando` | Kör ett kommando **när imagen byggs**, t.ex. installera något |
| `ENV NAMN=värde` | Miljövariabel |
| `EXPOSE 80` | Dokumenterar porten. Publicerar inget |
| `LABEL nyckel="värde"` | Metadata, t.ex. vem som har gjort imagen |
| `USER namn` | Kör som en vanlig användare i stället för root |
| `CMD ["program", "arg"]` | Kommandot som körs **när containern startar**. Kan bytas ut vid `docker run` |
| `ENTRYPOINT [...]` | Som CMD, men byts inte ut lika lätt |

**RUN eller CMD?** `RUN` körs en gång, när imagen byggs. `CMD` körs varje gång en container startar.

## Lager och cache

```powershell
docker history chatt-server:1.0
```

Docker sparar varje lager. Bygger du igen och inget har ändrats i ett steg (eller i stegen före), återanvänds lagret.
Därför kopierar man `package.json` **före** koden: ändrar du bara `server.js` behöver `npm install` inte köras om.

```
 COPY package.json .        ← oförändrad: återanvänds
 RUN npm install            ← återanvänds (det långsamma steget)
 COPY server.js .           ← ändrad: byggs om, och allt efter
```

## .dockerignore

Filer som inte ska skickas med i byggkontexten, t.ex.:

```
node_modules
.git
.env
README.md
```

Det gör bygget snabbare, och hindrar att hemligheter (`.env`) hamnar i imagen.

## Tips

- Välj små basimages: `nginx:alpine` är ungefär en tiondel så stor som `nginx`.
- Ange en tagg: `node:22-alpine`, inte bara `node`. Annars kan imagen ändras utan att du vet om det.
- Skriv `CMD` med hakparenteser, så att programmet får stoppsignaler direkt.
- Lägg det som ändras ofta sist.

➡️ Övningar: [06 – Bygg en egen image](../06-dockerfile/), [08 – nginx-konfiguration](../08-nginx-config/)
