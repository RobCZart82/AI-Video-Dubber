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

## Vak összehasonlítás előkészítése

- A és B ugyanabból a forrásból készült; a vizsgált változtatáson kívül a fordítás, narráció, időzítés és exportbeállítás azonos.
- A/B sorrend véletlenszerű; a változatok jelentését tartalmazó kulcs külön, az értékeléstől elzárva marad az eredmények lezárásáig.
- A lejátszási hangerő és eszköz azonos. Ne normalizáljuk a változatokat, ha a hangerő is a vizsgálat része; más célú szintillesztést és annak értékét külön jegyezzük fel.
- Az eredeti felvétel csak összehasonlítási referencia. Először az A és B változatot külön értékeljük, majd rögzítjük a páros választást.

Ha csak egy értékelő van, ezt önértékelésként jelöljük; ne nevezzük független, több értékelős vaktesztnek.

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
