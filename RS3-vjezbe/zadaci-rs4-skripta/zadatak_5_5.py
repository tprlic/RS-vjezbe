
import asyncio


TRAJANJA = [0.8, 0.6, 0.8]


async def dohvati_brzinu(pokusaj):
    trajanje = TRAJANJA[pokusaj - 1]

    await asyncio.sleep(trajanje)

    return 54


async def dohvati_s_ponavljanjem():
    odgoda = 0.5

    for pokusaj in range(1, 4):
        print(f"Pokusaj {pokusaj}: saljem zahtjev.")

        try:
            brzina = await asyncio.wait_for(
                dohvati_brzinu(pokusaj),
                timeout=0.3
            )

            print(
                f"Pokusaj {pokusaj}: uspjeh, "
                f"brzina {brzina} km/h."
            )
            return brzina

        except asyncio.TimeoutError:
            print(f"Pokusaj {pokusaj}: istekao timeout.")

            if pokusaj == 3:
                print("Neuspjeh: iscrpljena su sva 3 pokusaja.")
                return None

            print(f"Cekam {odgoda:.1f} s prije novog pokusaja.")
            await asyncio.sleep(odgoda)
            odgoda *= 2

    return None


async def main():
    rezultat = await dohvati_s_ponavljanjem()

    if rezultat is not None:
        print(f"Konacni rezultat: {rezultat} km/h")
    else:
        print("Dohvat brzine nije uspio.")


asyncio.run(main())
