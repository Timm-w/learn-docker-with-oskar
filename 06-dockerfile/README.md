# Övning 06: Bygg en egen image

**Läs först:** [Guide: Dockerfile](../guider/dockerfile.md)

I övning 05 lånade containern filer från din dator. Det är bra under utveckling, men när du vill
**leverera** din webbplats bygger du in filerna i en egen **image**. Receptet heter `Dockerfile`.

| Instruktion | Betydelse |
|---|---|
| `FROM` | Utgå från en befintlig image |
| `LABEL` | En etikett (metadata), t.ex. vem som har gjort imagen |
| `COPY` | Kopiera filer från din dator *in i imagen* |
| `EXPOSE` | Dokumentera vilken port containern lyssnar på |

---

## Uppgift 1: Skriv Dockerfile

Öppna `Dockerfile` i den här mappen och skriv en rad under varje kommentar:

1. Utgå från `nginx:alpine`.
2. `LABEL maintainer="Ditt Namn"`
3. Kopiera mappen `html/` till `/usr/share/nginx/html/`.
4. `EXPOSE 80`

<details>
<summary>Ledtråd: så ser en COPY-rad ut</summary>

```dockerfile
COPY mapp-på-datorn/ /mapp/i/imagen/
```
</details>

## Uppgift 2: Bygg och kör

Stå i mappen `06-dockerfile`:

```powershell
docker build -t min-webb:1.0 .
docker run -d --name minwebb -p 8080:80 min-webb:1.0
```

Öppna **http://localhost:8080**. Lägg märke till att du **inte** använder `-v`. Filerna finns i imagen.

**Svara i svar.txt, Fråga 1:** Vad betyder punkten sist i `docker build -t min-webb:1.0 .`?

## Uppgift 3: Version 2.0

1. Ändra `Version 1.0` till `Version 2.0` i `html/index.html`.
2. Ladda om webbläsaren. Syns ändringen? (Nej! Varför?)
3. Bygg och kör den nya versionen:

```powershell
docker build -t min-webb:2.0 .
docker rm -f minwebb
docker run -d --name minwebb -p 8080:80 min-webb:2.0
```

<details>
<summary>Varför syntes inte ändringen i steg 2?</summary>

Filerna kopierades in i imagen när den byggdes. Containern kör från imagen, inte från din mapp.
Du måste bygga en ny image för att få med ändringen.
</details>

## Uppgift 4: Lager och etiketter

```powershell
docker history min-webb:2.0
docker inspect --format "{{ .Config.Labels }}" min-webb:2.0
```

Varje instruktion i `Dockerfile` blir ett **lager**.

## Uppgift 5: .dockerignore

Skapa filen `.dockerignore` i den här mappen med raden `README.md`. Då skickas README.md inte med
till Docker när du bygger. Det gör bygget snabbare och hindrar att hemliga filer (t.ex. `.env`)
råkar hamna i imagen.

---

✅ **Klar när** Kursappen visar 7/7 för övning 06. Testa själv innan du pushar: `.\testa.cmd 06` Städa: `docker rm -f minwebb`

➡️ Nästa: [Övning 07: Titta in i containern](../07-inuti-containern/)
