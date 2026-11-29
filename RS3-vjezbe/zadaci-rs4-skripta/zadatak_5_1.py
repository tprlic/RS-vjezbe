
import asyncio
import time


async def posalji_zahtjev(kamera_id, trajanje):
    print(f"Saljem zahtjev kameri {kamera_id}")

    await asyncio.sleep(trajanje)

    print(f"Primljen odgovor kamere {kamera_id}")
    return kamera_id


async def main():
    kamere = [
        (1, 3),
        (2, 1),
        (3, 2)
    ]

    
    print("\n--- Sekvencijalno izvodenje ---")
    pocetak = time.perf_counter()

    rezultati = []
    for kamera_id, trajanje in kamere:
        rezultat = await posalji_zahtjev(kamera_id, trajanje)
        rezultati.append(rezultat)

    kraj = time.perf_counter()
    print("Rezultati:", rezultati)
    print(f"Trajanje: {kraj - pocetak:.2f} s")

    
    print("\n--- Konkurentno izvodenje ---")
    pocetak = time.perf_counter()

    rezultati = await asyncio.gather(
        *(posalji_zahtjev(kamera_id, trajanje)
          for kamera_id, trajanje in kamere)
    )

    kraj = time.perf_counter()
    print("Rezultati:", rezultati)
    print(f"Trajanje: {kraj - pocetak:.2f} s")


asyncio.run(main())
