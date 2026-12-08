# AI Video Dubber · első fejlesztői változat

A README parancsait a projekt mappájában futtasd, aktivált Python-környezetben.
A programhoz még nincs grafikus felület vagy telepítő. Az első kipróbáláshoz
elegendő a Piper, az FFmpeg és az Imre modell.

## Rövid próba

Csomagold ki az AVD-models.zip fájlt a projekt mappájába. A következő parancs
a két magyar példamondatból időzített WAV-ot készít. REAPER-ben is meghallgathatod.

```sh
python dub.py speak examples/hu.srt assets/imre/hu_HU-imre-medium.onnx proba.wav
```

Saját videónál kövesd a README négy feldolgozási lépését. A fordítás után
nyisd meg a hu.srt fájlt UTF-8 szövegszerkesztővel. Ellenőrizd a számokat,
mértékegységeket és a szakkifejezéseket. A példaszótár teljes mondatokat javít.
Ha a beszéd túl hosszú, rövidítsd a mondatot vagy adj több időt a következő
szünetből. A program szándékosan megáll, hogy ne vágja le a mondat végét.

A magyar sáv alapértelmezett. VLC-ben a Hang menüben válthatsz az eredetire.
Külön háttérsáv hiányában az eredeti gitárhang az angol sávon marad.

## Mentés a NAS-ra

A projekt mellé tedd el a két külön archívumot is. Az AVD-sources.zip három
külső projekt forrását tartalmazza, az AVD-models.zip a beszédfelismerő,
fordító és magyar beszédmodelleket. Kicsomagolás után a közös assets mappát
a python assets.py verify assets paranccsal ellenőrizheted. A mentés még nem
tartalmazza a teljes fordítókörnyezetet és az összes futtatási függőséget.
A modellcsomagot egyelőre saját mentésként kezeld.
