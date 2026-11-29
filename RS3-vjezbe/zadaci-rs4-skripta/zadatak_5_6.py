
import asyncio
import aiohttp

URL = "https://catfact.ninja/fact"

# True = simulacija za provjeru zadatka
# False = stvarni HTTP API
SIMULACIJA = False

TIMEOUT = 2.0
MAX_POKUSAJA = 3

# Koristi se samo u simulaciji.
# Zahtjev 2 kasni u prvom pokusaju.
# Zahtjev 5 uvijek vraca status 503.
broj_pokusaja = {}


class ServiceUnavailableError(Exception):
    pass


async def dohvati_cinjenicu(klijent, broj_zahtjeva):
    if SIMULACIJA:
        pokusaj = broj_pokusaja[broj_zahtjeva]

        if broj_zahtjeva == 2 and pokusaj == 1:
            await asyncio.sleep(3)
            return "Simulirana cinjenica", 25

        if broj_zahtjeva == 5:
            raise ServiceUnavailableError(
                "HTTP 503 Service Unavailable"
            )

        await asyncio.sleep(0.2)

        return (
            f"Simulirana cinjenica za zahtjev {broj_zahtjeva}",
            40
        )

    async with klijent.get(URL) as odgovor:
        if odgovor.status == 503:
            raise ServiceUnavailableError(
                "HTTP 503 Service Unavailable"
            )

        odgovor.raise_for_status()
        podaci = await odgovor.json()

        return podaci["fact"], podaci["length"]


async def dohvati_s_ponavljanjem(
    klijent, broj_zahtjeva, semafor
):
    odgode = [0.5, 1.0]
    ukupno_pokusaja = 0

    for pokusaj in range(1, MAX_POKUSAJA + 1):
        ukupno_pokusaja += 1
        broj_pokusaja[broj_zahtjeva] = pokusaj

        try:
            # Svaki pokusaj mora dobiti mjesto na semaforu.
            async with semafor:
                fact, length = await asyncio.wait_for(
                    dohvati_cinjenicu(
                        klijent, broj_zahtjeva
                    ),
                    timeout=TIMEOUT
                )

            print(
                f"Zahtjev {broj_zahtjeva}: uspjeh "
                f"u pokusaju {pokusaj}."
            )

            return {
                "broj": broj_zahtjeva,
                "pokusaji": ukupno_pokusaja,
                "fact": fact,
                "length": length,
                "greska": None
            }

        except asyncio.TimeoutError:
            razlog = "Istek vremena"

        except ServiceUnavailableError:
            razlog = "HTTP 503 Service Unavailable"

        except aiohttp.ClientResponseError as e:
            return {
                "broj": broj_zahtjeva,
                "pokusaji": ukupno_pokusaja,
                "fact": None,
                "length": None,
                "greska": f"HTTP greska {e.status}"
            }

        except (aiohttp.ClientError, ValueError) as e:
            return {
                "broj": broj_zahtjeva,
                "pokusaji": ukupno_pokusaja,
                "fact": None,
                "length": None,
                "greska": f"Greska dohvata: {e}"
            }

        print(
            f"Zahtjev {broj_zahtjeva}: pokusaj "
            f"{pokusaj} - {razlog}."
        )

        if pokusaj == MAX_POKUSAJA:
            return {
                "broj": broj_zahtjeva,
                "pokusaji": ukupno_pokusaja,
                "fact": None,
                "length": None,
                "greska": razlog
            }

        # Semafor je vec osloboden prije ove odgode.
        await asyncio.sleep(odgode[pokusaj - 1])

    # Sigurnosni povratni rezultat.
    return {
        "broj": broj_zahtjeva,
        "pokusaji": ukupno_pokusaja,
        "fact": None,
        "length": None,
        "greska": "Nepoznat neuspjeh"
    }


async def main():
    semafor = asyncio.Semaphore(3)

    broj_pokusaja.clear()

    async with aiohttp.ClientSession() as klijent:
        rezultati = await asyncio.gather(
            *(
                dohvati_s_ponavljanjem(
                    klijent, i, semafor
                )
                for i in range(1, 9)
            )
        )

    uspjesni = [
        r for r in rezultati if r["greska"] is None
    ]

    neuspjesni = [
        r for r in rezultati if r["greska"] is not None
    ]

    ukupno_pokusaja = sum(
        r["pokusaji"] for r in rezultati
    )

    print("\n--- KONACNI REZULTATI ---")

    for r in rezultati:
        if r["greska"] is None:
            print(
                f"Zahtjev {r['broj']}: "
                f"{r['pokusaji']} pokusaja; "
                f"{r['fact']} (duljina {r['length']})"
            )
        else:
            print(
                f"Zahtjev {r['broj']}: "
                f"{r['pokusaji']} pokusaja; "
                f"NEUSPJEH - {r['greska']}"
            )

    print(f"\nDohvacene cinjenice: {len(uspjesni)}")
    print(f"Neuspjesni zahtjevi: {len(neuspjesni)}")
    print(f"Ukupno pokusaja: {ukupno_pokusaja}")


asyncio.run(main())
