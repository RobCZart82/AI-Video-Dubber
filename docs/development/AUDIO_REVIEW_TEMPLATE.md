# Vak hangminőségi próba — értékelőlap

> Egy példányt használjunk mintánként és értékelőnként. A lap nem helyettesíti a jogtisztaság ellenőrzését, az automatikus mérést vagy a felhasználói elfogadást. Privát vagy jogvédett hangot, videót és a kitöltött lapot ne tegyük a repository-ba.

## Próba azonosítása

- Mintaazonosító:
- Felhasználási/értékelési jog ellenőrzése:
- Forrás időtartama és érintett időpontok:
- Minta esetei: beszédmentes hangszer / beszéd / beszéd és hangszer együtt / ének / átmenet / hosszabb anyag
- Forrás hash (ha biztonságosan rögzíthető):
- Repository commit és alkalmazásverzió:
- Operációs rendszer, gép és lejátszó:
- Modell- és eszközverziók/hash-ek:
- Beszédmaszk és fordítás felülvizsgálva: igen / nem

## Kiegészítés az önálló interjús próbához

- [Összehasonlítás](DUBBING_LAB_HU.md) típusa (a kulcs feloldása után) – alap és automatikus / automatikus és lektorált
- Korábban nem használt bemenet, kézi előkészítés nélkül mentett első kimenet – igen / nem
- Keverés módja és háttérszintek a kulcs feloldása után –
- Kézi javítások száma külön szöveg, kiejtés, időzítés és keverés szerint –
- Utómunka percben tíz percnyi forrásra, kihagyások és újragenerálások száma –

## Vak összehasonlítás előkészítése

- A és B ugyanabból a forrásból készült; a vizsgált változtatáson kívül a fordítás, narráció, időzítés és exportbeállítás azonos.
- A/B sorrend véletlenszerű; a változatok jelentését tartalmazó kulcs külön, az értékeléstől elzárva marad az eredmények lezárásáig.
- A lejátszási hangerő és eszköz azonos. Ne normalizáljuk a változatokat, ha a hangerő is a vizsgálat része; más célú szintillesztést és annak értékét külön jegyezzük fel.
- Az eredeti felvétel csak összehasonlítási referencia. Először az A és B változatot külön értékeljük, majd rögzítjük a páros választást.

Ha csak egy értékelő van, ezt önértékelésként jelöljük; ne nevezzük független, több értékelős vaktesztnek.

### Hallgatási csomag készítése

Két azonos időzítésű változatból és az eredeti referenciából a helyi eszköz
véletlen A/B sorrendű WAV-részleteket és kitölthető `review.csv` fájlt készít.
Az időablakokat SRT-ben jelöljük ki. Például a `windows.srt` tartalma

```text
1
00:00:09,000 --> 00:00:13,000
Beszéd és hangszer
```

Az audiofolyamok abszolút indexét az `ffprobe -show_streams input.mp4` mutatja.
Kétnyelvű MP4-ben a magyar sáv indexét külön válasszuk ki. A következő példában
a két változat magyar sávja a 2-es, az eredeti referencia hangsávja az 1-es.

```sh
python -m source.audio_blind_review windows.srt listening \
  --key answer.json --first first.mp4 --first-stream 2 \
  --second second.mp4 --second-stream 2 \
  --reference original.mp4 --reference-stream 1
```

A `listening` és az `answer.json` még nem létezhet. Csak a hallgatási mappát
adjuk át az értékelőnek; a kulcsot az értékelés végéig külön őrizzük. A kulcs
a bemenetek hash-ét, sávindexét és a véletlen sorrendet tartalmazza. A program
azonos kezdőpontot és elegendő időtartamot vár, de az anyagok tényleges
szinkronját előzetesen ellenőrizni kell. A részleteket 48 kHz-es, 16 bites
sztereó PCM-re alakítja, hangerő-normalizálás nélkül. Monó bemenetnél az
FFmpeg alapértelmezett sztereó leképezése érvényesül. Csak megfelelő joggal
használható felvételből készítsünk csomagot.

## Automatikus mérések

- VAD/átirat lefedettség és ellenőrzött hiányzó ablakok:
- Fordítási időlefedettség és beszédmaszkon kívüli idő:
- Forrásháttérhez viszonyított hiba és szintváltozás:
- Beszédmaradék vetülete (csak igazított, tiszta referencia-sáv esetén):
- Csatornánkénti eredmények:
- Csúcsszint/telített minták, szinkroneltolódás, futásidő, memória és tárhely:
- Mérőparancs és annak verziója:

Az automatikus vetület nem beszédérthetőségi pontszám. Kontrollált, igazított referencia-sáv nélkül ne közöljük beszédmaradék-mérésként.

## Hallásértékelés

Minden megfigyeléshez írjunk időpontot és külön A/B megjegyzést. A skála jelölései: **rendben**, **észrevehető hiba**, **súlyos hiba**, **bizonytalan**. A „súlyos hiba” nem átlagolható el.

| Időpont/eset | Eredeti összehasonlítás | A megfigyelés | B megfigyelés | Súlyos hiba? |
|---|---|---|---|---|
| Beszédmentes hangszer | | | | |
| Beszéd hangszer/zene felett | | | | |
| Beszédhatár és átmenet | | | | |
| Csendes rész, sustain vagy zörej | | | | |
| Interjú – halk eredeti beszéd mellett érthető magyar hang | | | | |
| Interjú – szóvég, teremhang és taps két megszólalás között | | | | |
| Interjú – első pengetés és lecsengés | | | | |
| Ragozott név, dalcím és szakkifejezés | | | | |
| Hosszabb vagy összetett mondat | | | | |

Külön ellenőrizzük a következő fordítási hibákat; hiba esetén idézzük az időpontot és a jelentésváltozást:

- Tagadás vagy műveleti irány megfordítása:
- Szám, ár, mértékegység vagy hangmagasság:
- Név vagy szakterminus:
- Kihagyott vagy hozzáadott állítás:
- Magyar érthetőség, természetesség és kiejtés:
- Angol beszédmaradék, zene/hangszer sérülése, kattogás vagy pumpálás:
- Túl halk/hangos narráció, clipping vagy szinkroneltolódás:

## Döntés

- A/B választás: A jobb / B jobb / érdemi különbség nincs / mindkettő hibás
- Kritikus vagy súlyos hiba, amely önmagában kizárja az elfogadást:
- Javítandó időpontok és reprodukciós lépések:
- Értékelő, dátum és eszköz:
- Korlátok, bizonytalanság és további szükséges értékelők:
- A változatokat feloldó kulcs rögzítve az értékelés lezárása után: igen / nem

Az elfogadási küszöböket a próba előtt, alapmintákon és a felülvizsgálókkal együtt kell rögzíteni. A lap nem ír elő kitalált numerikus minőségi határértéket.
