import asyncio
import getpass
import json
import time
from collections import Counter

import aiohttp


BASE_URL = "https://fipubot.unipu.hr/rs3"

INTERVAL_PARAM = "interval"

TIMEOUT = 5
MAX_ATTEMPTS = 3
BURST_SIZE = 160


def ispisi_json(podaci):
    print(json.dumps(podaci, ensure_ascii=False, indent=2))


async def zahtjev(session, metoda, putanja, token=None, params=None, payload=None):
    """Šalje HTTP zahtjev i vraća status, odgovor i zaglavlja."""
    headers = {}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        async with session.request(
            metoda,
            f"{BASE_URL}{putanja}",
            headers=headers,
            params=params,
            json=payload,
        ) as response:
            try:
                podaci = await response.json(content_type=None)
            except (aiohttp.ContentTypeError, json.JSONDecodeError):
                podaci = await response.text()

            return response.status, podaci, dict(response.headers)

    except (asyncio.TimeoutError, aiohttp.ClientError) as greska:
        return None, {"greska": str(greska)}, {}


async def prijava(session, email, lozinka):
    status, odgovor, _ = await zahtjev(
        session,
        "POST",
        "/auth/login",
        payload={
            "unipu_email": email,
            "lozinka": lozinka,
        },
    )

    if status != 200:
        raise RuntimeError(
            f"Prijava nije uspjela. HTTP status: {status}; odgovor: {odgovor}"
        )

    token = odgovor.get("access_token") if isinstance(odgovor, dict) else None

    if not token:
        raise RuntimeError("Odgovor poslužitelja ne sadrži access_token.")

    return token


async def dohvati_kamere(session, token):
    status, odgovor, _ = await zahtjev(
        session, "GET", "/kamere", token=token
    )

    if status != 200:
        print(f"Greška pri dohvatu kamera: HTTP {status}")
        ispisi_json(odgovor)
        return []

    if isinstance(odgovor, list):
        kamere = odgovor
    elif isinstance(odgovor, dict):
        kamere = next(
            (
                odgovor[kljuc]
                for kljuc in ("kamere", "items", "data", "results")
                if isinstance(odgovor.get(kljuc), list)
            ),
            [],
        )
    else:
        kamere = []

    print("\nPOPIS KAMERA")

    for kamera in kamere:
        print(
            f"Oznaka: {kamera.get('kamera_id', '?')} | "
            f"Grad: {kamera.get('grad', '?')} | "
            f"Ulaz: {kamera.get('ulaz', '?')}"
        )

    if not kamere:
        print("Provjeri strukturu JSON odgovora u Swaggeru.")
        ispisi_json(odgovor)

    return kamere


def oznake_kamera(kamere):
    return [
        str(kamera["kamera_id"])
        for kamera in kamere
        if isinstance(kamera, dict) and kamera.get("kamera_id")
    ]



async def dohvati_ocitanje(
    session,
    token,
    kamera_id,
    interval="jutro",
    scenarij="normalno",
    pokusaj=None,
    timeout=TIMEOUT,
):
    params = {
        INTERVAL_PARAM: interval,
        "scenarij": scenarij,
    }

    if pokusaj is not None:
        params["pokusaj"] = pokusaj

    try:
        async with session.get(
            f"{BASE_URL}/kamere/{kamera_id}/ocitanje",
            params=params,
            headers={"Authorization": f"Bearer {token}"},
            timeout=aiohttp.ClientTimeout(total=timeout),
        ) as response:

            try:
                odgovor = await response.json(content_type=None)
            except (aiohttp.ContentTypeError, json.JSONDecodeError):
                odgovor = await response.text()

            return response.status, odgovor, dict(response.headers)

    except asyncio.TimeoutError:
        return None, {"greska": "Zahtjev je istekao (timeout)."}, {}

    except aiohttp.ClientError as greska:
        return None, {"greska": f"Mrežna pogreška: {greska!r}"}, {}



async def izmjeri_dohvat(session, token, kamera_id, interval, semafor=None):
    if semafor is None:
        return await dohvati_ocitanje(
            session, token, kamera_id, interval
        )

    async with semafor:
        return await dohvati_ocitanje(
            session, token, kamera_id, interval
        )


async def izmjeri_sve(session, token, kamere, interval, ogranicenje=None):
    semafor = (
        asyncio.Semaphore(ogranicenje)
        if ogranicenje is not None
        else None
    )

    pocetak = time.perf_counter()

    if ogranicenje is None:
        rezultati = []

        for kamera_id in kamere:
            rezultat = await izmjeri_dohvat(
                session, token, kamera_id, interval
            )
            rezultati.append(rezultat)

    else:
        rezultati = await asyncio.gather(
            *[
                izmjeri_dohvat(
                    session, token, kamera_id, interval, semafor
                )
                for kamera_id in kamere
            ]
        )

    trajanje = time.perf_counter() - pocetak
    uspjesni = sum(status == 200 for status, _, _ in rezultati)

    return trajanje, uspjesni


async def zadatak_1(session, token, kamere):
    interval = input("Interval (jutro/noć) [jutro]: ").strip() or "jutro"

    if interval == "noc":
        interval = "noć"

    if interval not in ("jutro", "noć"):
        print("Nepoznat interval. Koristit će se jutro.")
        interval = "jutro"

    print("\nZADATAK 1 – MJERENJE VREMENA")

    mjerenja = [
        ("Sekvencijalno", None),
        ("Konkurentno, najviše 2 zahtjeva", 2),
        ("Konkurentno, najviše 6 zahtjeva", 6),
    ]

    for naziv, ogranicenje in mjerenja:
        trajanje, uspjesni = await izmjeri_sve(
            session, token, kamere, interval, ogranicenje
        )

        print(f"\nNačin: {naziv}")
        print(f"Trajanje: {trajanje:.3f} s")
        print(f"Uspješna očitanja: {uspjesni}/{len(kamere)}")



async def dohvati_s_retryjem(
    session,
    token,
    kamera_id,
    interval="jutro",
    scenarij="normalno",
    timeout=TIMEOUT,
):
    """Najviše tri pokušaja; ponavlja nakon HTTP 503 ili timeouta."""

    for pokusaj in range(1, MAX_ATTEMPTS + 1):
        pocetak = time.perf_counter()

        status, odgovor, zaglavlja = await dohvati_ocitanje(
            session,
            token,
            kamera_id,
            interval=interval,
            scenarij=scenarij,
            pokusaj=pokusaj,
            timeout=timeout,
        )

        trajanje = time.perf_counter() - pocetak

        if status is None:
            print(
                f"Kamera {kamera_id} | pokušaj {pokusaj} | "
                f"TIMEOUT | trajanje {trajanje:.2f} s"
            )
        else:
            print(
                f"Kamera {kamera_id} | pokušaj {pokusaj} | "
                f"HTTP {status} | trajanje {trajanje:.2f} s"
            )

        if status == 200:
            return status, odgovor, zaglavlja

        if status != 503 and status is not None:
            return status, odgovor, zaglavlja

        if pokusaj < MAX_ATTEMPTS:
            cekanje = 0.5 * (2 ** (pokusaj - 1))
            print(f"Čekanje prije sljedećeg pokušaja: {cekanje:.1f} s")
            await asyncio.sleep(cekanje)

    return status, odgovor, zaglavlja



async def zadatak_2(session, token):
    print("\nZADATAK 2.1 – PU-02, NORMALNO")

    status, odgovor, _ = await dohvati_ocitanje(
        session, token, "PU-02", scenarij="normalno", pokusaj=1
    )
    print(f"HTTP status: {status}")
    ispisi_json(odgovor)

    print("\nZADATAK 2.1 – PU-02, POTESKOCE, POKUSAJ 1")

    status, odgovor, _ = await dohvati_ocitanje(
        session, token, "PU-02", scenarij="poteskoce", pokusaj=1
    )
    print(f"HTTP status: {status}")
    ispisi_json(odgovor)

    print("\nZADATAK 2.1 – PU-02, POTESKOCE, POKUSAJ 2")

    status, odgovor, _ = await dohvati_ocitanje(
        session, token, "PU-02", scenarij="poteskoce", pokusaj=2
    )
    print(f"HTTP status: {status}")
    ispisi_json(odgovor)

    print("\nZADATAK 2.2 – AUTOMATSKI RETRY ZA PU-02")

    status, odgovor, _ = await dohvati_s_retryjem(
        session,
        token,
        "PU-02",
        scenarij="poteskoce",
    )
    print(f"Konačni HTTP status: {status}")
    ispisi_json(odgovor)

    print("\nZADATAK 2.3 – RO-02, TIMEOUT 1 SEKUNDA")

    status, odgovor, _ = await dohvati_s_retryjem(
        session,
        token,
        "RO-02",
        scenarij="poteskoce",
        timeout=1,
    )
    print(f"Konačni HTTP status: {status}")
    ispisi_json(odgovor)


async def zadatak_3_i_4_i_5(token, kamere):
    """Šalje 160 zahtjeva i ponavlja samo one koji su dobili HTTP 429."""

    connector = aiohttp.TCPConnector(limit=160)
    timeout = aiohttp.ClientTimeout(total=10)

    async with aiohttp.ClientSession(
        connector=connector, timeout=timeout
    ) as session:

        async def jedan_zahtjev(indeks):
            kamera_id = kamere[indeks % len(kamere)]

            return await dohvati_ocitanje(
                session,
                token,
                kamera_id,
                interval="jutro",
                scenarij="normalno",
                pokusaj=1,
                timeout=10,
            )

        print("\nZADATAK 2.4 – 160 KONKURENTNIH ZAHTJEVA")
        pocetak = time.perf_counter()

        rezultati = await asyncio.gather(
            *[jedan_zahtjev(i) for i in range(BURST_SIZE)]
        )

        trajanje = time.perf_counter() - pocetak

        brojac = Counter(status for status, _, _ in rezultati)

        print(f"Ukupno trajanje: {trajanje:.2f} s")
        print(f"HTTP 200: {brojac.get(200, 0)}")
        print(f"HTTP 429: {brojac.get(429, 0)}")

        ostali = (
            BURST_SIZE
            - brojac.get(200, 0)
            - brojac.get(429, 0)
        )
        print(f"Ostali statusi ili timeouti: {ostali}")

        retry_after_vrijednosti = [
            zaglavlja.get("Retry-After")
            for status, _, zaglavlja in rezultati
            if status == 429
        ]

        print(
            "Retry-After: ",
            retry_after_vrijednosti
            if retry_after_vrijednosti
            else "Nije bilo odgovora 429",
        )

        print("\nZADATAK 2.5 – PONOVNI POKUŠAJ NAKON HTTP 429")

        broj_ponovljenih = 0
        broj_naknadno_uspjesnih = 0

        for indeks, (status, _, zaglavlja) in enumerate(rezultati):
            if status != 429:
                continue

            kamera_id = kamere[indeks % len(kamere)]

            for pokusaj in range(2, 4):
                vrijednost = zaglavlja.get("Retry-After", "1")

                try:
                    cekanje = max(0.0, float(vrijednost))
                except (TypeError, ValueError):
                    cekanje = 1.0

                print(
                    f"{kamera_id}: HTTP 429; "
                    f"čekanje {cekanje:g} s"
                )

                await asyncio.sleep(cekanje)
                broj_ponovljenih += 1

                novi_status, _, nova_zaglavlja = await dohvati_ocitanje(
                    session,
                    token,
                    kamera_id,
                    interval="jutro",
                    scenarij="normalno",
                    pokusaj=pokusaj,
                    timeout=10,
                )

                print(f"Ponovni pokušaj: HTTP {novi_status}")

                if novi_status == 200:
                    broj_naknadno_uspjesnih += 1
                    break

                if novi_status != 429:
                    break

                zaglavlja = nova_zaglavlja

        print(f"Broj ponovljenih zahtjeva: {broj_ponovljenih}")
        print(
            "Odbijeni zahtjevi koji su naknadno uspjeli: "
            f"{broj_naknadno_uspjesnih}"
        )


async def main():
    print("PROVJERA POSLUŽITELJA")

    async with aiohttp.ClientSession() as session:
        status, odgovor, _ = await zahtjev(
            session, "GET", "/health"
        )

        print(f"HTTP status: {status}")
        ispisi_json(odgovor)

        if status != 200:
            print("Poslužitelj nije dostupan. Provjeri vezu.")
            return

        email = input("\nStudentska adresa: ").strip()
        lozinka = getpass.getpass("Lozinka za vježbu: ")

        token = await prijava(session, email, lozinka)

        print("Prijava je uspjela. Token se neće ispisivati.")

        kamere_json = await dohvati_kamere(session, token)
        kamere = oznake_kamera(kamere_json)

        if not kamere:
            print(
                "Nije moguće pročitati oznake kamera. "
                "Provjeri JSON odgovor i naziv polja u Swaggeru."
            )
            return

        while True:
            print("\nIZBORNIK")
            print("1 – Sekvencijalni i konkurentni dohvat")
            print("2 – Testiranje scenarija, retry i backoff")
            print("3 – 160 zahtjeva i obrada HTTP 429")
            print("0 – Izlaz")

            izbor = input("Odabir: ").strip()

            if izbor == "1":
                await zadatak_1(session, token, kamere)

            elif izbor == "2":
                await zadatak_2(session, token)

            elif izbor == "3":
                potvrda = input(
                    "Pokrenuti 160 zahtjeva prema poslužitelju? (da/ne): "
                ).strip().lower()

                if potvrda == "da":
                    await zadatak_3_i_4_i_5(token, kamere)

            elif izbor == "0":
                print("Kraj programa.")
                break

            else:
                print("Nepoznat odabir.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nProgram je prekinut.")
    except Exception as greska:
        print(f"Greška: {type(greska).__name__}: {greska}")