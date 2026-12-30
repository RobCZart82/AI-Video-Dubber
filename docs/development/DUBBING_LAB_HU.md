# Helyi szinkronpróbák megismétlése

A [kísérleti Python-modul](../../examples/dubbing_lab.py) a helyi próbákból kiemelt eljárásokat tartalmazza. A grafikus alkalmazás ezeket nem kapcsolja be. A géphez kötött útvonalakat, a felvételeket, a szövegkönyveket és az egyes videókhoz választott időpontokat helyben kell tartani.

A tároló gyökeréből a `python -m unittest -v tests.test_dubbing_lab` paranccsal futtathatók a [szintetikus próbák](../../tests/test_dubbing_lab.py). A videópróbához FFmpeg szükséges. A többi próba nem igényel modellt vagy hálózatot.

## Mit őriztünk meg?

| Helyi előzmény | Újrahasználható rész | Ellenőrzési szempont |
|---|---|---|
| Testing6, make és revision | prepare_clip, gain_db | A szélső csend rövidítése, jelszint és a hangszer belépése |
| Testing3, mix | mask_windows, render_bed | Az eredeti szóvég külön kezelhető a magyar mondat végétől |
| Testing7, make és mix | place_words, question_voice | Ütemre helyezett szavak és a kérdező külön hangváltozata |
| Testing8, convert és package | scripts, millimetres, package | Írott és kimondott alak, tört hüvelyk és magyar alapértelmezett hangsáv |
| December 18-i összehasonlítás | compare_lengths, place_words | Két változat azonos időablakban, javítás csak üres helyen |

## Eddie V2 · az önálló működés próbája

1. A kézzel javított interjú csak viszonyítási alap. Rögzítsük előre a beállításokat, majd válasszunk a hangoláshoz nem használt interjút, hangszeres bemutatót és közönségkérdéseket tartalmazó videót. A referencia névlistája, időpontjai és javított szövege ne kerüljenek a bemenetbe.
2. Ugyanazon új forráson, azonos gépen és hanggal készítsünk alapváltozatot és új automatikus változatot. Mindkettőt mentsük el az első kézi javítás előtt. Külön készítsünk lektorált változatot ugyanebből a forrásból.
3. Két külön, azonos hangosságú [vakpróbában](AUDIO_REVIEW_TEMPLATE.md) hasonlítsuk az automatikus eredményt előbb az alaphoz, majd a lektorált változathoz. Csak az értékelés után fedjük fel a sorrendet. A referencia és egy másik videó közvetlen összevetése félrevezető lehet.
4. Mérjük a lefedett beszédidőt, a kihagyott és levágott mondatokat, a tempót, az újragenerálásokat és az utómunka perceit tíz percnyi forrásra vetítve. A [teljesítményt](PIPELINE_BENCHMARK.md) külön rögzítsük Mac mini M1 és Windows x64 gépen, offline. Kritikus jelentéshiba, sérült hangszerbelépés vagy gyengébb érthetőség esetén vizsgáljuk ki az esetet a profil elfogadása előtt.

A tárolóba csak összesített eredmény és saját, szintetikus regressziós példa kerülhet. A helyi próba nem része a lenti példakódnak.

## Kis helyi próba

```python
from examples.dubbing_lab import scripts, millimetres, compare_lengths

rows = [(0, 900, "Player II"), (1000, 2100, "E-húr|é húr")]
display, speech = scripts(rows, {"Player II": "Pléjer kettő"})
assert "Player II" in display and "Pléjer kettő" in speech
assert millimetres(2, 1, 16) == "52,4 mm"
before, after = compare_lengths([1000], [bytes(121000)], [bytes(96000)])
assert before["over_limit"] == after["normal"] == 1
```

A kézi kiejtés elsőbbséget kap. A szótár kis- és nagybetűre érzékeny, a hosszabb kifejezést keresi először. A mértékegységet csak ellenőrzött számokra váltsuk át. A húrtáv és a rögzítőfuratok távolsága külön adat.

A beszéd 48 kHz-es, monó, előjeles 16 bites, kis bájtsorrendű PCM. Az időpontok egész ezredmásodpercek. A prepare_clip egyetlen mondathoz készült. A place_words megtartja a sáv hosszát, és hibát ad foglalt vagy rövid helyen. A question_voice 6,5 százalékkal emeli a sebességet és a hangmagasságot együtt. Ez kísérlet, a kérdező továbbra is ugyanaz a hang. A compare_lengths csak hosszbecslés, a ténylegesen elkészült hang illeszkedését külön mérjük. A tempóhatár 1,25× marad.

A render_bed bemenete az elkülönített háttér WAV-ja. A music és tails listák kezdő és záró időpárokat kapnak. A próbában a háttér −24 dB-ről −8 dB-re emelkedik a hangszer alatt. Az angol szóvég elsőbbséget kap, ott −27 dB-ig csökken a szint. A kész hátteret csak az eredeti beszéd ablakain belül használjuk a source.dub.preserved_bed függvénnyel. A küszöböket meghallgatással kell ellenőrizni.

A package az angol, majd magyar hangsávos motor-exportból és egy magyar SRT-ből új MP4-et készít. A bemeneti sorrendet előre ellenőrizzük. A függvény összeveti a kép és az eredeti hang tömörített adatait, majd végigdekódolja a kimenetet.

## Összehasonlítás és adatvédelem

Ugyanazokon az ablakokon mérjük a két változatot. A rövidítés és a gyorsítás hatását külön jegyezzük fel. A [vakpróbán](AUDIO_REVIEW_TEMPLATE.md) a válaszkulcsot tartsuk külön a bírálói laptól. A fordításhoz a meglévő [értékelési eljárást](TRANSLATION_EVAL.md) használjuk. A beszéd után megismételt mondatot hallgassuk vissza az eredetiben is. A nyilvános naplóba csak összesített mérés és saját készítésű tesztpélda kerüljön.
