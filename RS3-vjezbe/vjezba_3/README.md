Za pokretanje programa potrebno je imati instaliranu biblioteku aiohttp.

Program se pokreće naredbom python klijent.py. Prikazuje izbornik iz kojeg se odabiru dostupni zadaci. Za pristup zaštićenim endpoint-evima potrebno je unijeti vlastite pristupne poidatke.

ZADATAK 1 – MJERENJE VREMENA

Način: Sekvencijalno
Trajanje: 2.170 s
Uspješna očitanja: 6/6

Način: Konkurentno, najviše 2 zahtjeva
Trajanje: 1.088 s
Uspješna očitanja: 6/6

Način: Konkurentno, najviše 6 zahtjeva
Trajanje: 0.465 s
Uspješna očitanja: 6/6

ZADATAK 2.1 - Obrada odgovora poslužitelja
Ispitani su normalan odgovor poslužitelja i simulacija privremene nedostupnosti kamere PU-02.
U normalnom načinu rada zahtjev prema kameri PU-02 završio je statusom HTTP 200.
Pri korištenjui scenarija poteškoće pvri pokušaj završio je statusom HTTP 503.
Drugi pokušaj završio je statusom HTTP 200.

ZADATAK 2.2 - Automatsko ponavljanje zahtjeva
Za kameru PU-02 ispitano je automatsko ponavljanje zahtjeva nakon odgovora HTTP 503.
Prvi pokušaj rezultira HTTP 503, trajanje je 0,04s.
Drugi pokušaj rezultira HTTP 200, trajanje 0,36s.

ZADATAK 2.3 - Timeout i ponavljanje zahtjeva
Prvi pokušaj rezultira timeoutom, trajanje 1s.
Drugi također,
Treći također.
Između prvog i drugog pokušaja klijent čeka 0,5s, između drugog i trećeg 1s. Nakon tri neuspješna pokušaja zahtjev je završio bez HTTP odgovora.

ZADATAK 2.4 i 2.5 – Konkurentni zahtjevi i HTTP 429
Poslano je 160 konkurentnih HTTP zahtjeva prema poslužitelju. Početna obrada trajala je 0,94 sekunde. Od ukupno 160 zahtjeva, 120 je završilo statusom HTTP 200, dok je 40 zahtjeva odbijeno statusom HTTP 429. Ostali statusi i timeouti nisu zabilježeni.

Poslužitelj je u zaglavlju Retry-After za odbijene zahtjeve naveo vrijednost od 30 sekundi. Klijent je za svaki zahtjev sa statusom HTTP 429 pričekao navedeno vrijeme i zatim ponovio zahtjev. Svih 40 ponovljenih zahtjeva završilo je statusom HTTP 200.

Rezultati pokazuju da poslužitelj ograničava broj zahtjeva kada se istodobno šalje velik broj zahtjeva te da klijent može obraditi takva ograničenja ponovnim pokušajem nakon vremena navedenog u zaglavlju Retry-After.