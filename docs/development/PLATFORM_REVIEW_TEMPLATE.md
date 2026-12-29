# Tiszta telepítési és videós próba — értékelőlap

> Egy példányt töltsünk ki minden operációs rendszerhez és minden tiszta gépes próbához. A GitHub Actions telepítési/smoke tesztje önmagában nem helyettesíti ezt a teljes folyamatot. A kitöltött lapba ne kerüljön privát videó, hang, felhasználónév vagy teljes helyi elérési út.

A Windows CI valódi médiaeszközökkel és egy rövid, generált képű
beszédmintával a telepített motor teljes feldolgozását is ellenőrzi. Ez a
teszt mindkét kimeneti hangsávot dekódolja, ellenőrzi a hosszukat, a magyar
sáv jelszintjét és kiszűri az azonos dekódolt hangot. Nem mér hangszeres minőséget, és nem igazolja a fizikai Windows gép
telepítési folyamatát.

Az opcionális [erőforrásmérő](PIPELINE_BENCHMARK.md) a teljes futás idő- és mintavételezett erőforrásadatait külön JSON-ba írja. A jelentés hivatkozását és mérési korlátait itt rögzítsük.

## Próba azonosítása

- Eredmény: **sikeres / sikertelen / blokkolt / nem futott**
- Platform és kiadás (macOS Apple Silicon / Windows x64):
- Operációs rendszer pontos verziója és buildje:
- Gép modellje, memória, szabad tárhely:
- Alkalmazásverzió és Git commit; telepítő neve és SHA-256:
- Tesztelő, dátum:
- Bemeneti minta azonosítója és felhasználási jogának ellenőrzése:
- Modellek, Python, Whisper, Piper, FFmpeg/ffprobe verziója és hash-e:
- Bizonyítékok hivatkozása (lokális útvonal helyett biztonságos artifact/azonosító):

## 1. Tiszta telepítés és indítás

- [ ] Tiszta tesztgépen/felhasználói fiókban indult; korábbi fejlesztői runtime nem segítette a próbát.
- [ ] A letöltött telepítő ellenőrzőösszege megfelel a közzétett értéknek.
- [ ] Telepítés érthető visszajelzéssel befejeződött; a Start menü/Dock és az alkalmazás verziója helyes.
- [ ] Az alkalmazás első indításkor nem igényel hálózatot, ha az offline működés van vizsgálva.
- [ ] Aláírás, macOS Gatekeeper/notarizáció vagy Windows SmartScreen viselkedése feljegyezve; ismeretlen eset nem minősíthető sikeresnek.
- Megjegyzések, hibaüzenetek és időpontok:

## 2. Helyi motor és modellek

- [ ] A külön előkészített Python-környezet és a szükséges külső médiaeszközök a kézikönyv alapján csatlakoztak.
- [ ] A modell-előkészítés ellenőrizte a fájlokat és hash-eket; a hangpróba friss, megfelelő WAV-ot készített.
- [ ] A hálózat letiltása után az előkészített modellekkel végzett hangpróba sikeres.
- [ ] Újraindítás után a runtime csatlakozása és a modell-előkészítés állapota egyértelmű.
- Ellenőrzött futtatható fájlok és verziók:
- Hiányzó külső függőség, ha volt:

## 3. Teljes videós folyamat

Rögzítsük, melyik forrásmintán melyik szakaszt futtattuk. A privát/jogvédett mintát ne másoljuk ebbe a lapba vagy a repository-ba.

- [ ] Rövid angol oktatóvideó: a megfelelő bemenet, hangsáv és időtartam látható.
- [ ] Hangszeres/zenei szakasz: beszédmentes részen az eredeti hangszerhang megmarad.
- [ ] Beszéd és hangszer együtt: a magyar narráció érthető; beszédmaradék, hangszín- vagy tranzienstorzulás időponttal rögzítve.
- [ ] Angol átirat, magyar fordítás, név/szám/tagadás/szakterminusok lektorálva.
- [ ] Meghallgatva az elején, közepén és végén is magyar beszéd hallható a megfelelő helyeken. A jelszintpróba önmagában ezt nem igazolja.
- [ ] Magyar és eredeti angol hangsáv megvan; a kívánt alapértelmezett sáv helyes.
- [ ] Kép és eredeti kódolt hangfolyam egyezését ellenőriztük, ahol a konténer és export ezt támogatja.
- [ ] Kimenetet lejátszottuk az alkalmazástól független lejátszóban.
- [ ] Hosszabb videón a futásidő, memória, szabad tárhely, megszakítás és folytatás eredménye rögzítve.
- [ ] A teljes értékelés kitöltve az [A/B hangértékelő lapon](AUDIO_REVIEW_TEMPLATE.md).
- Futtatott mintaazonosítók, időtartamok, eredményfájlok hash-ei:
- Kihagyott vagy eredeti hangon maradt szakaszok és okuk:
- Hallható problémák időpontjai:

## 4. Hibautak, frissítés és eltávolítás

- [ ] Hiányzó/hibás modellnél a program megáll és érthető üzenetet ad; régi kész hangot nem használ fel tévesen.
- [ ] Nem támogatott hangsáv, hibás bemenet, kevés szabad hely és meglévő kimenet esetén a viselkedés biztonságos.
- [ ] Megszakítás után nincs késznek látszó részleges export; folytatásnál a bemenetet, hangsávot és runtime-ot újraellenőrzi.
- [ ] Frissítés után az alkalmazás és a korábban előkészített helyi motor működik.
- [ ] Eltávolítás eredménye rögzítve; felhasználói modell- és munkafájlokról a dokumentáció szerinti viselkedés igazolt.
- Részletek, logazonosítók és követendő hibák:

## Lezárás

- Blokkoló vagy súlyos hiba, amely önmagában kizárja a platform jóváhagyását:
- Javítandó lépések és újratesztelés felelőse:
- Nyitva maradt korlátozások:
- Tesztelői döntés: **platform igazolt / nem igazolt**

Csak a lefuttatott, bizonyítékkal alátámasztott tételeket jelöljük késznek. A képernyőkép vagy CI-artifact nem helyettesíti a valós videó végponttól végpontig tartó feldolgozását.
