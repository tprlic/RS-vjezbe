
import asyncio
import time


aktivni = 0
maksimalno_aktivnih = 0


async def obradi_zahtjev(broj_zahtjeva, semafor):
    global aktivni, maksimalno_aktivnih

    async with semafor:
        aktivni += 1
        maksimalno_aktivnih = max(
            maksimalno_aktivnih, aktivni
        )

        print(
            f"Zahtjev {broj_zahtjeva} poceo. "
            f"Aktivno: {aktivni}"
        )

        try:
            await asyncio.sleep(1)
        finally:
            aktivni -= 1

        print(
            f"Zahtjev {broj_zahtjeva} zavrsio. "
            f"Aktivno: {aktivni}"
        )


async def pokreni_test(ogranicenje):
    global aktivni, maksimalno_aktivnih

    aktivni = 0
    maksimalno_aktivnih = 0

    semafor = asyncio.Semaphore(ogranicenje)

    pocetak = time.perf_counter()

    await asyncio.gather(
        *(
            obradi_zahtjev(i, semafor)
            for i in range(1, 9)
        )
    )

    trajanje = time.perf_counter() - pocetak

    print(f"\nOgranicenje: {ogranicenje}")
    print(f"Najvise aktivnih: {maksimalno_aktivnih}")
    print(f"Ukupno trajanje: {trajanje:.2f} s")


async def main():
    await pokreni_test(3)
    await pokreni_test(4)


asyncio.run(main())
