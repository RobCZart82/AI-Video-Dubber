# AI Video Dubber — 0.1.0-beta.1 kiadási jegyzetek

**Az első nyilvános béta tervezete. Nyilvános kiadás még nem történt.**

[English version](RELEASE_NOTES_EN.md) · [Felhasználói kézikönyv](USER_MANUAL_HU.md) · [Hibaelhárítás](TROUBLESHOOTING_HU.md)

## Tervezett felhasználás

Az egyszerű mód angol MP4-videókból készít magyar szinkront egy szintetikus
hanggal. A kimenet a magyar mellett a kiválasztott eredeti hangsávot is
megőrzi. Az eredeti fájl érintetlen marad. A jelenlegi exportban a magyar
hang az alapértelmezett, a lejátszó hangsávmenüjében összehasonlítható az
eredetivel.

## Mire számíthatsz?

- Válassz forrásvideót és új kimeneti fájlnevet, majd indítsd el a hat
  feldolgozási lépést. A leállítás az aktuális lépés után történik. Azonos
  bemenettel és még nem létező kimeneti útvonallal a kompatibilis megszakított
  munka folytatható.
- A felület angolul és magyarul használható. A felület nyelve független a
  támogatott szinkronnyelvpártól.
- A mérnöki előzetes külön előkészített helyi motorhoz csatlakozhat. Modellek
  és külső médiaeszközök továbbra is szükségesek. A modell-előkészítés
  körülbelül 1 GB-ot tölt le az eredeti forrásokból, amihez internet kell.
  Az előkészítés után a feldolgozás helyben fut.
- A vezetett csatlakoztatás az előkészített útvonalakból új
  local-runtime.json fájlt készít. A külső környezetet és médiaeszközöket
  továbbra is külön kell beállítani.
- A külön fejlesztői munkafolyamatban a felolvasás előtt átnézhetők a feliratok.

## Ismert korlátok

A felismerés és a fordítás kihagyhat beszédet, neveket, számokat és
szakkifejezéseket. Az ismeretlen vagy eredeti hangon maradt szakaszokat át
kell nézni. A beszéd alatti zene és hanghatások megváltozhatnak, az eredeti
beszéd hallható maradhat. A túl hosszú szakaszok eredeti hangon maradhatnak.
Az egyszerű módban nincs automatikus beszélőfelismerés és megbízható
átfedőbeszéd-kezelés. Megosztás előtt hallgasd meg a kimenetet, és hasonlítsd
össze az eredetivel.

## Kiadás előtti ellenőrzés

Ellenőrizd a tényleges kiadási címkét, a letölthető fájlokat és
ellenőrzőösszegeket, a támogatott platformokat, a telepítési útmutatót és
a licencértesítéseket a végleges csomagok alapján. A Windows-videófolyamat
fizikai gépen még ellenőrizendő. A mérnöki előzeteseket a megfelelő telepítési
és feldolgozási próbák sikeréig ne nevezd teljes önálló telepítőnek.
