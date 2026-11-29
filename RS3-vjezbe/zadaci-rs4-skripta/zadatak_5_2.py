
import asyncio
import sys
import aiohttp


async def dohvati_cinjenicu(klijent, broj_zahtjeva):
    async with klijent.get(
        "https://catfact.ninja/fact"
    ) as odgovor:
        odgovor.raise_for_status()
        podaci = await odgovor.json()

    fact = podaci["fact"]
    length = podaci["length"]

    print(f"Zahtjev {broj_zahtjeva} zavrsen.")

    return broj_zahtjeva, fact, length


async def main():
    async with aiohttp.ClientSession() as klijent:
        rezultati = await asyncio.gather(
            *(
                dohvati_cinjenicu(klijent, i)
                for i in range(1, 6)
            )
        )

    najdulja = max(rezultati, key=lambda x: x[2])

    broj, tekst, duljina = najdulja

    print("\nNajdulja cinjenica:")
    print(tekst)
    print(f"Duljina: {duljina}")
    print(f"Broj zahtjeva: {broj}")


asyncio.run(main())
