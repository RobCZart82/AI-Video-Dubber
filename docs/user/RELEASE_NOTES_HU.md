# AI Video Dubber — 0.1.0-beta.1 kiadási jegyzetek

**Az első nyilvános béta tervezete. Nyilvános kiadás még nem történt.**

[English version](RELEASE_NOTES_EN.md) · [Felhasználói kézikönyv](USER_MANUAL_HU.md) · [Hibaelhárítás](TROUBLESHOOTING_HU.md)

Az MP4 metaadatainak beolvasása független a Windows kódlapjától. A program előre ellenőrzi a köztes WAV-fájlok méretét, exportkor pedig az alapértelmezett hangsávot. A rövid be- és kikapcsolási utasításoknál figyelmeztethet a fordított jelentésre.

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
- A beépített motorú jelölt a helyi feldolgozót és a médiaeszközöket is
  tartalmazza. Első indításkor válaszd az **AI-modellek előkészítése…**
  lehetőséget. A letöltés az eredeti forrásokból körülbelül 1 GB, amihez
  internet kell. A modellek elkészülte után a motor csatlakozik, a feldolgozás
  helyben fut.
- A külön mérnöki előzetes a vezetett csatlakoztatással külső, előkészített
  motorhoz kapcsolható.
- A külön fejlesztői munkafolyamatban a felolvasás előtt átnézhetők a feliratok.
- Az egyszerű mód az automatikus szinkron feliratait és ellenőrző jelentéseit is
  elmentheti. A `narration-fallback.json` felsorolja az eredeti hangon maradt
  időszakokat. Indítás előtt a fogaskerék menüben válassz új, privát mappát.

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
fizikai gépen még ellenőrizendő. Ellenőrizd a tényleges jelölt csomagjait és
építési adatlapjait. A natív motor CI-próbája Windows alatt valódi
médiaeszközökkel tesztel videót, a macOS-csomag elrendezési próbája helyettesítő
eszközöket használ. Közzététel előtt a tiszta gépes feldolgozás és a hallgatás
eredményét is át kell nézni.
