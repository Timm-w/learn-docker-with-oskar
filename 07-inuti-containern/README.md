# Övning 07: Titta in i containern

**Läs först:** [Guide: Felsökning](../guider/felsokning.md)

Att kunna undersöka en container är den viktigaste felsökningsfärdigheten i Docker.

Starta en container att undersöka:

```powershell
docker run -d --name webb -p 8080:80 nginx:alpine
```

---

## Uppgift 1: Öppna ett skal i containern

```powershell
docker exec -it webb sh
```

Inne i containern:

```sh
ls /usr/share/nginx/html
cat /etc/nginx/conf.d/default.conf
ps
exit
```

> `docker run` startar en **ny** container. `docker exec` kör ett kommando i en container som **redan** kör.

**Svara i svar.txt, Fråga 1:** Kommandot som öppnar ett skal i containern `webb`.

## Uppgift 2: Följ loggarna i realtid

```powershell
docker logs -f webb
```

Ladda om sidan några gånger och se raderna dyka upp. Avsluta med `Ctrl+C`.

**Svara i svar.txt, Fråga 2:** Kommandot som följer loggarna i realtid.

## Uppgift 3: Ändra en fil inuti containern

```powershell
docker exec webb sh -c "echo '<h1>Ändrad inifrån!</h1>' > /usr/share/nginx/html/index.html"
```

Ladda om **http://localhost:8080**.

## Uppgift 4: ...och se den försvinna

```powershell
docker rm -f webb
docker run -d --name webb -p 8080:80 nginx:alpine
```

Ladda om sidan.

**Svara i svar.txt, Fråga 3:** Vad hände med din ändring, och varför?

## Uppgift 5: Inspektera

```powershell
docker inspect webb
docker inspect --format "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}" webb
docker stats --no-stream
```

## Uppgift 6: Kopiera en fil ut ur containern

Kopiera nginx konfigurationsfil från containern till **den här mappen**:

```powershell
docker cp webb:/etc/nginx/conf.d/default.conf .
```

Nu ska filen `default.conf` ligga i mappen `07-inuti-containern`. Öppna den och läs.

**Svara i svar.txt, Fråga 4:** Kommandot du använde.

---

✅ **Klar när** Kursappen visar 5/5 för övning 07. Testa själv innan du pushar: `.\testa.cmd 07` Städa: `docker rm -f webb`

➡️ Nästa: [Övning 08: nginx-konfiguration](../08-nginx-config/)
