# Slutsatser: chatten under belastning

**Namn:**
**Datum:**

Skriv dina svar under varje fråga, med egna ord. Använd **siffror från dina egna mätningar** (Grafana,
Prometheus och belastningsverktygets utskrift). Varje svar ska vara minst 25 ord.
Raderna som börjar med `>` är instruktioner. Du kan låta dem stå kvar.

### Fråga 1: Scenario A, 10 klienter
> Vad visade Grafana för antal anslutna, meddelanden in per sekund och meddelanden ut per sekund?
> Räkna ut vad du förväntade dig (10 klienter × 6 meddelanden per minut) och jämför.



### Fråga 2: Scenario B, 100 klienter
> Samma siffror som i fråga 1. Hur många gånger fler meddelanden gick UT jämfört med IN, i A och i B?
> Förklara varför förhållandet ändras när antalet klienter ökar.



### Fråga 3: Minnet
> Hur mycket minne använde servern (process_resident_memory_bytes) i A och B? Vad tror du tar plats i minnet?



### Fråga 4: Scenario C, tills något går sönder
> Öka antalet klienter tills chatten slutar fungera. Vid ungefär hur många hände det, och vad hände?
> Vad visade docker compose ps, loggarna, Grafana och larmet ChattservernNere?



### Fråga 5: Svarstiden
> Belastningsverktyget skriver svarstiden (p50 och p95). Vad var den i A, B och C?
> Vad betyder p50 och p95, och vad märker användarna när de växer?



### Fråga 6: Emojierna
> Vilken emoji användes mest? Skriv PromQL-frågan du använde och förklara hur den fungerar.



### Fråga 7: Din slutsats
> Var går gränsen för chatten som den är byggd nu, och vad är flaskhalsen?
> Ge två förslag som skulle göra att chatten klarar fler användare, och motivera dem med dina mätvärden.


