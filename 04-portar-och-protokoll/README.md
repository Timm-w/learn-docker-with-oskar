# Övning 04: Portar och protokoll

**Läs först:** [Guide: Portar och protokoll](../guider/portar-och-protokoll.md)

En IP-adress talar om **vilken dator**. En **port** talar om **vilket program** på datorn.
Ett **protokoll** är reglerna för hur programmen pratar. Här tittar du på riktig trafik med `curl.exe`,
`nslookup` och en HTTP-förfrågan som du skriver för hand.

```
         IP-adress          port      protokoll
http://  93.184.215.14  :   80   →    HTTP över TCP
```

Svaren skriver du i [`svar.txt`](svar.txt). Skriv **bara svaret**.

> **PowerShell:** skriv alltid `curl.exe`, inte `curl`. I PowerShell är `curl` ett annat kommando.

---

## Del A: TCP och UDP

| | TCP | UDP |
|---|---|---|
| Anslutning | Ja, en "handskakning" först | Nej, skickar bara |
| Kommer allt fram, i rätt ordning? | Ja, annars skickas det om | Inte säkert |
| Används till | Webben, e-post, SSH, filöverföring | DNS, videosamtal, spel |

- **Fråga 1:** Vilket av dem använder HTTP? (svara *TCP* eller *UDP*)
- **Fråga 2:** Vilket använder DNS i vanliga fall?

## Del B: Välkända portar

- **Fråga 3:** Vilken port använder HTTP om man inte skriver någon port?
- **Fråga 4:** Vilken port använder HTTPS?
- **Fråga 5:** Vilken port använder SSH?
- **Fråga 6:** Vilket är det högsta portnumret som finns?

<details>
<summary>Ledtråd</summary>

Läs tabellen *Välkända portar* i guiden. Portnumret är ett 16-bitars tal.
</details>

---

## Del C: DNS: från namn till adress

```powershell
nslookup example.com
```

Datorn frågar en **DNS-server** vilken IP-adress namnet har.

- **Fråga 7:** Skriv en IPv4-adress som `nslookup` gav för `example.com`.

---

## Del D: En HTTP-förfrågan steg för steg

```powershell
curl.exe -v http://example.com
```

Rader som börjar med `>` skickade curl. Rader som börjar med `<` kom tillbaka från servern.

```
> GET / HTTP/1.1              ← metod, sökväg, version
> Host: example.com           ← headers
>
< HTTP/1.1 200 OK             ← statuskod
< Content-Type: text/html
```

- **Fråga 8:** Vilken **metod** använde curl?
- **Fråga 9:** Vilken statuskod betyder att sidan **inte finns**? (Prova `curl.exe -I http://example.com/finns-inte`.)

Starta nu en nginx-container (som i övning 02) och titta på dess headers:

```powershell
docker run -d --name webb -p 8080:80 nginx:alpine
curl.exe -I http://localhost:8080
```

- **Fråga 10:** Vilken header berättar vilket serverprogram som svarade? (Skriv headerns namn.)

## Del E: Skriv HTTP för hand

HTTP är bara text. Skicka en förfrågan med programmet `nc` från en liten container som delar nätverk med `webb`:

```powershell
docker run --rm --network container:webb alpine sh -c "printf 'GET / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n' | nc localhost 80"
```

`--network container:webb` betyder att den nya containern delar `webb`s nätverk, så `localhost` är nginx.
`\r\n` är radslut, och en tom rad avslutar förfrågan.

- **Fråga 11:** Vad står på den **första raden** i svaret?

## Del F: Lyssnande portar och WebSocket

Se vilka portar som tar emot anslutningar på din dator:

```powershell
Get-NetTCPConnection -LocalPort 8080
```

*(macOS/Linux: `netstat -an | grep 8080`.)*

- **Fråga 12:** Vilket tillstånd (*State*) har port 8080?

En WebSocket (som chatten använder i övning 11) börjar som en vanlig HTTP-förfrågan som ber om att få
**byta protokoll**. Läs avsnittet om WebSocket i guiden.

- **Fråga 13:** Vilken statuskod svarar servern när bytet till WebSocket lyckas?

Städa: `docker rm -f webb`

---

✅ **Klar när** Kursappen visar 13/13 för övning 04. Testa själv innan du pushar: `.\testa.cmd 04`

➡️ Nästa: [Övning 05: Egen hemsida med volym](../05-egen-hemsida-volym/)
