
import asyncio
import time


async def dohvati_brzinu(kamera_id):
    if kamera_id == 1:
        await asyncio.sleep(0.2)
        return 48

    elif kamera_id == 2:
        await asyncio.sleep(2)
        return 65

    elif kamera_id == 3:
        await asyncio.sleep(0.1)
        raise ConnectionError("Greska veze")

    elif kamera_id == 4:
        await asyncio.sleep(0.4)
        return 52


async def obradi_ocitanje(kamera_id):
    pocetak = time.perf_counter()

    try:
        brzina = await asyncio.wait_for(
            dohvati_brzinu(kamera_id),
            timeout=1.0
        )

        trajanje = time.perf_counter() - pocetak
        return kamera_id, brzina, trajanje, None

    except asyncio.TimeoutError:
        return kamera_id, None, None, "Istek vremena"

    except ConnectionError:
        return kamera_id, None, None, "Greska veze"


async def main():
    rezultati = await asyncio.gather(
        *(obradi_ocitanje(i) for i in range(1, 5))
    )

    uspjesne_brzine = []

    print("Rezultati ocitanja:")

    for kamera_id, brzina, trajanje, greska in rezultati:
        if greska is None:
            print(
                f"Kamera {kamera_id}: {brzina} km/h "
                f"(vrijeme: {trajanje:.2f} s)"
            )
            uspjesne_brzine.append(brzina)
        else:
            print(f"Kamera {kamera_id}: {greska}")

    if uspjesne_brzine:
        prosjek = sum(uspjesne_brzine) / len(uspjesne_brzine)
        print(f"Prosjecna brzina: {prosjek:.1f} km/h")
    else:
        print("Nema uspjesnih ocitanja; prosjek nije moguce izracunati.")


asyncio.run(main())
