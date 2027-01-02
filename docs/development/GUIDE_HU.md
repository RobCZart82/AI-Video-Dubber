# AI Video Dubber · 0.1.10-dev

A [technikai útmutató](DEVELOPER_GUIDE.md) parancsait a projekt mappájában futtasd, aktivált Python-környezetben.
A gyári mérnöki előzetes hangpróbát kínál. A teljes egyszerű mód beállított
forráskódból, vagy a külön előkészített helyi motort csatlakoztató Mac/Windows
előzetesben próbálható; a Windows-videós folyamatot fizikai gépen még nem
ellenőriztük.
A [kézikönyv](../user/USER_MANUAL_HU.md) leírja a két felület közötti különbséget.

A programkód a `source/` mappában, a letöltött modellek továbbra is a projekt gyökerében lévő, Git által figyelmen kívül hagyott `assets/` mappában találhatók. A korábbi gyökérszintű Python-fájlok helyett az új `python -m source.<modul>` parancsokat használd.

## Grafikus felület

Telepítsd az FFmpeg és ffprobe eszközöket. A teljes feldolgozáshoz a
`whisper-cli` és a `whisper-vad-speech-segments` is legyen elérhető a PATH-on.
Az első modellbeszerzés internetkapcsolatot igényel.

```sh
python -m pip install -r requirements.txt -r requirements-desktop.txt
python -m source.model_setup assets mrx
python -m source.simple
```

A helyi OPUS modellhez a `requirements.txt` PyTorch 2.8.0-t rögzít.
A 2.16.0 verzióval a régi modellfájl betöltése nem sikerült. A valódi
modell fordítási próbáját a [technikai útmutató](DEVELOPER_GUIDE.md) ismerteti.
Az automatikus feldolgozás az átirat előtt rövid helyi fordítási próbát futtat.
Lektorált feliratpár használatakor erre nincs szükség.

Opcionálisan helyi natív feldolgozócsomag is építhető a Python-függőségekkel.
A [technikai útmutató](DEVELOPER_GUIDE.md#local-native-worker-bundle-experimental)
leírja az építést és a valódi modellpróbát. A médiaeszközök és modellek külön
szükségesek. A csomag önmagában még nem teljes telepítő.

Helyi integrációs próbához az előnézetbe a natív feldolgozó és a négy
médiaeszköz is beépíthető. A buildet a célplatformon kell elkészíteni.
Az előnézet első indításkor felajánlja a külön letöltött modellek előkészítését.
A [technikai útmutató](DEVELOPER_GUIDE.md#optional-native-preview-with-a-bundled-worker)
ismerteti a lépéseket és a terjesztés előtti korlátokat.

A natív előnézet építésekor a `--build-version 0.1.0-beta.1` kapcsoló állítja
be a felületen látható verziót. A `python packaging/build_installer.py` az
elkészült build verzióadataiból készíti a telepítőt. A macOS csomagnyugta a
számrészt, a Windows telepítő a teljes verziót használja. A verzió megadása
önmagában nem hoz létre kiadási címkét.

A `--candidate` kapcsoló natív motorral és médiaeszközökkel kiadási jelöltet
épít. A verziózott telepítőt a `python packaging/build_installer.py` készíti.
A [technikai útmutató](DEVELOPER_GUIDE.md#native-release-candidate) leírja a
feltételeket és a közzététel előtti ellenőrzéseket.

A két natív telepítő mellé az építő ellenőrzőösszeget és építési adatlapot ír. A
`source.release_stage` a címkézett forráscsomaggal, a kézikönyvekkel és a kiadási
jegyzetekkel helyi kiadási mappát állít össze. A [technikai útmutató](DEVELOPER_GUIDE.md#assemble-release-files-locally)
ismerteti az ellenőrzéseket. A mappa összeállítása nem teszi közzé a kiadást.

A fizikai Windows-próbához a **Native worker smoke** munkafolyamat megőrizheti
a Windows-jelöltet. A tényleges összetevők terjesztési feltételeinek áttekintése
után indítsd kézzel a kívánt forráságról vagy címkéről, és jelöld be az
**Upload the Windows candidate for local testing after distribution review**
lehetőséget. A `windows-candidate-<commit>` csomag a telepítőt, az
ellenőrzőösszeget, az építési adatlapot és a leltárt tartalmazza. A repository
olvasói hozzáférhetnek, a megőrzési idő hét nap. A macOS CI-mintaeszközök
videófeldolgozásra alkalmatlanok, ezért azokat nem tölti fel. A feltöltés
alapértelmezésben ki van kapcsolva, GitHub-kiadás nem jön létre. A macOS-jelöltet
valódi eszközökkel, ugyanabból a commitból kell elkészíteni.

A fejlesztői, részletes munkafolyamat indítása: `python -m source.desktop`.

A Workflow menüben kiválaszthatod a kezdő lépést. A program a kész fájl nevét
átadja a következő lépésnek. A magyar feliratot a beszéd előállítása előtt
ellenőrizd szövegszerkesztőben. Új videónál ellenőrizd a korábbi fájlútvonalakat.
Minden mentéshez új fájlnevet válassz. A Névjegy az aktuális színsémához
illő világos vagy sötét SVG-arculatot jelenít meg.

## Rövid próba

A modellek előkészítése után ellenőrizd az Imre hangfájl elérési útját. A következő parancs
a két magyar példamondatból időzített WAV-ot készít. REAPER-ben is meghallgathatod.

```sh
python -m source.dub speak examples/hu.srt assets/imre/hu_HU-imre-medium.onnx proba.wav
```

Saját videónál kövesd a technikai útmutató négy feldolgozási lépését. A fordítás után
nyisd meg a hu.srt fájlt UTF-8 szövegszerkesztővel. Ellenőrizd a számokat,
mértékegységeket és a szakkifejezéseket. A példaszótár teljes mondatokat javít.
Ha a beszéd túl hosszú, rövidítsd a mondatot vagy adj több időt a következő
szünetből. A kézi parancs alapból megáll, ha túl hosszú a narráció.

Teljes szinkronnál a program a szétválasztás és az export becsült helyigénye
közül a nagyobbal számol. A célmappában ideiglenes fájlokkal ellenőrzi a
merev hivatkozások támogatását. Ha a próba sikertelen, a folytatási fájlok
és a végső MP4 másolatára is számít. A tényleges helyigény eltérhet.

Az egyszerű mód a közeli zenei kifejezéseket is vizsgálja. Rövidítés előtt kipróbálja a teljes
szöveget, ha legfeljebb 1,10-szeres tempóval elférhet. Szükség esetén
rövidíthet, a beszédablakok közötti szüneteket szabadon hagyja és legfeljebb
1,25-szörös tempót használhat. A továbbra is túl hosszú szakaszok eredeti
hangját megtartja. Az `AVD_ORIGINAL` sorokban láthatók az időpontok.
Ha egyetlen szakasz sem fér el, a feldolgozás leáll.

A magyar sáv alapértelmezett. VLC-ben a Hang menüben válthatsz az eredetire.
Külön háttérsáv hiányában az eredeti gitárhang az angol sávon marad.

## Mentés a NAS-ra

A korábbi privát mentések nem részei a telepítőnek. Az AVD-sources.zip három
külső projekt forrását tartalmazza, az AVD-models.zip a beszédfelismerő,
fordító és magyar beszédmodelleket. Kicsomagolás után a közös assets mappát
a python -m source.assets verify assets paranccsal ellenőrizheted. A mentés még nem
tartalmazza a teljes fordítókörnyezetet és az összes futtatási függőséget.
A modellcsomagot egyelőre saját mentésként kezeld.


### Eredeti bemutatóhangok megőrzése (kísérleti)

A forrásbeszéd ellenőrzött SRT-jével:
`python -m source.dub export input.mp4 hu.wav bilingual.mp4 --speech-mask en.srt`.
A maszkon kívüli eredeti PCM háttér változatlan, a beszédablakokon belül
rövid átmenettel némítás történik. A beszéd alatti zenéhez külön, pontosan
igazított háttér adható meg `--bed background.wav` kapcsolóval.
Az opcionális AI-szeparációt az alábbi rész ismerteti. A grafikus exportban is választható a
beszédmaszk. A magyar AAC export nem veszteségmentes.


### Automatikus háttérkeverés

Az egyszerű mód teljes szinkronja a magyar beszéd alatt az eredeti hang 10–15%-át tartja meg. Azonos jelszintnél 12,5% a cél. A [dinamikus keverés](AUDIO_PRESERVATION.md) a narráció és a forráshang arányát követi. A védett bemutatókhoz továbbra is használható a `--protected-srt`. Az eredeti hangsáv külön is választható marad.

```sh
python -m source.pipeline input.mp4 assets mrx output.mp4
python -m source.pipeline input.mp4 assets mrx separated.mp4 --separated-background
```

A második parancs a korábbi MRX-szétválasztást és −6 dB-es háttérbeállítást választja. Az első parancsnál az mrx útvonal a parancssor kompatibilitása miatt maradt meg, a keveréshez nem kell betölteni a súlyokat. A két mód külön ellenőrzőpontokat használ. A kézi export következő kapcsolója csak a rögzített szintű próbára vonatkozik.

Az automatikus mód a beszédszünetben induló, tartós hangnál gyorsabban visszaengedi az eredetit. Rövid pengetés, összetett akkord vagy mérési célú hangminta esetén ellenőrizd a belépést és a lecsengést. Ha pontosan meg kell tartani a határokat, jelöld meg őket a `--protected-srt` fájlban.

### Interjú háttérhanggal (kísérleti, parancssori export)

```sh
python -m source.dub export input.mp4 hu.wav interview.mp4 --speech-mask en.srt --interview-level 0.25
```

A videó kezdetéhez igazított, különálló magyar narrációt adj meg 16 bites mono vagy sztereó PCM WAV formában. A beszédszünetek legyenek csendesek. Az eredeti beszéd idejét az ellenőrzött angol SRT jelöli. A magyar hang alatt az eredeti jel 20–30%-a maradhat meg. A példában 25%. A kapcsoló nélkül az eddigi export működik.

A mód a teljes eredeti sávot használja. A külön háttér (`--bed`), annak erősítése és a védett bemutató (`--protected-srt`) ehhez a próbához nem választható. Gitáros bemutatón előbb hallgasd meg a [visszakeverést](AUDIO_PRESERVATION.md).

### Automatikus beszédmaszk

A rögzített whisper.cpp forrásból fordítsd le a
`whisper-vad-speech-segments` célt és tedd PATH-ra.
`python -m source.assets fetch assets --group vad`, majd
`python -m source.dub detect-speech input.mp4 assets/vad/ggml-silero-v5.1.2.bin speech.srt`.
A grafikus felületen is van külön választható lépés. Az eredmény ellenőrizendő:
a detektor nem különbözteti meg biztosan a zenében szereplő éneket a beszédtől.
A kész maszk az export beszédmaszk mezőjében használható.

A kihagyott és többlet beszédablakok méréséhez készíts kézzel jelölt, azonos
idővonalú `reference.srt` fájlt, majd hasonlítsd össze a detektor kimenetével:

```sh
python -m source.vad_eval reference.srt speech.srt
```

A JSON-jelentés megadja az időbeli visszahívást, pontosságot, F1-et, valamint
a pontosan kihagyott és többlet intervallumokat. Ez csak az időbeli átfedést
méri; nem bizonyítja, hogy a detektor megkülönbözteti a beszédet az énektől
vagy zenétől. A privát hangot és jelölését ne tedd a repository-ba.


### AI háttérszeparáció (kísérleti)

A mentett `cocktail-fork-separation.zip` kibontott mappáját add meg:
`python -m source.dub separate-background input.mp4 /elérési/út/MRX background.wav`.
Ezután a háttér-WAV és az ellenőrzött beszédmaszk együtt használható az exportnál.
A grafikus felületen is van opcionális háttérszeparációs lépés. Az eredmény
meghallgatandó; a modell nem garantálja a hangszerhangok hibátlan megőrzését.

### Helyi motor csatlakoztatása a Mac és Windows előzetesben

A Mac- és Windows-előzeteshez már nem kell egyedi csomagot fordítani.
A Beállítások **Kapcsolatfájl létrehozása…** lehetősége végigvezet a
Python, a modellek, az MRX és az eszközmappák kiválasztásán. Közös eszközmappa
kiválasztásakor a többi eszközmező is kitöltődik. Válassz helyet az új
`local-runtime.json` fájlnak, majd fogadd el a Beállításokat. Meglévő
fájlhoz a **Csatlakoztatás…** használható. A kapcsolat az alkalmazás
bezárásáig él, a létrehozás meglévő fájlt nem ír felül.

Az előkészített környezet saját `local-runtime.json` fájljában a `python`
a virtuális környezet Python programja (Windows alatt például `python.exe`),
az `assets` a modellek gyökérmappája,
az `mrx` a kicsomagolt MRX mappa, a `bins` pedig a whisper-cli,
whisper-vad-speech-segments, ffmpeg és ffprobe mappáinak listája.
Windows alatt a futtatható fájlok neve általában `.exe` végű. Minden útvonal
abszolút. A fájl kiválasztása csak az elérhetőséget vizsgálja. A modellek
hitelességét külön ellenőrizd. Ne ossz meg gépspecifikus fájlt.

A helyi környezetben telepítsd a `requirements.txt` csomagjait, és készítsd
elő a whisper-cli, whisper-vad-speech-segments, ffmpeg és ffprobe eszközöket.
Az előzetes **AI-modellek előkészítése…** gombja csak a rögzített modelleket és
az MRX forrást tölti le, a Python-környezetet és az eszközöket nem.
Windowsos `local-runtime.json` példa (a `bins` mappában mind a négy
`.exe` legyen):

```json
{
  "python": "C:/avd/.venv/Scripts/python.exe",
  "assets": "D:/avd/assets",
  "mrx": "D:/avd/mrx",
  "bins": ["C:/avd/tools/bin"]
}
```

### Helyi lektori vázlatok előkészítése

Az egyszerű módban válaszd ki a videót, majd a fogaskerék menüben a
**Feliratvázlatok előkészítése…** lehetőséget. Adj meg egy privát szülőmappát
és új mappanevet. A kétlépéses folyamat nem exportál videót, és nem használ
hang- vagy MRX-modellt. A **Lektori mappa megnyitása** gombbal nyisd meg a
vázlatokat, javítsd a csoportosított angol és magyar SRT-t, majd válaszd ki a
párt a **Lektorált feliratok kiválasztása…** menüponttal. A hangsávválasztás
a szinkronizálás szabályait követi. A leállítás a következő lépéshatáron történik.
A felületről minden előkészítés új futás, a parancssor ellenőrzőpontokat is használhat.

Az egyszerű mód **Védett időszakok szerkesztése…** és **Védett időszakok
kiválasztása…** menüpontja beszédmentes bemutatókat tartalmazó SRT-t fogad.
A kijelölés videóváltáskor törlődik. A lektorált feliratoknak szabadon kell
hagyniuk a jelölt időszakokat. Ha az automatikus felismerés átfedést talál,
a folyamat a narráció előtt leáll. Javítsd mindkét feliratot, majd próbáld újra.
A vázlatok előkészítésére a védelem beállítása nem hat.

Az automatikus átiratot és fordítást a hang előállítása előtt külön is
elmentheted. A projekt gyökeréből futtasd

```sh
python -m source.pipeline input.mp4 assets . unused-output.mp4 \
  --prepare-review-dir review-drafts --resume
```

A megadott MP4-útvonal legyen új. Ebben a módban nem készül videó, az MRX és
a hangmodell nem szükséges. A `review-drafts` új mappába kerül az angol és
a magyar SRT, valamint a fordítási és átirat-ellenőrző jelentés. Ha nincs pontosan egy angolként jelölt mono vagy sztereó sáv,
ellenőrizd a hangot, majd használd a `--audio-stream-index INDEX` kapcsolót. A feliratokat az eredeti
hanggal összevetve javítsd, majd add meg őket a `--reviewed-source` és
`--reviewed-target` kapcsolókkal. A szinkronhang időbeli illeszkedése csak a
későbbi narrációs próbán derül ki. Meglévő mappát a program nem ír felül.
Sikertelen mentés után maradhat hiányos mappa. A folytatásnál válassz új
mappanevet, és a privát feliratokat tartsd helyben.

A `source-en-grouped.srt` az angol szöveget a fordításhoz használt blokkokban
is megőrzi. A `grouped_source_matches_target` jelentésmező mutatja, hogy a
magyar felirat időzítése egyezik-e vele. Több beszélőnél ebből indulj ki,
és a beszélőváltásoknál mindkét feliratot együtt javítsd.

Automatikus szinkronnál a `--save-review-dir review-files` kapcsoló megőrzi az
adott futás feliratait, ellenőrző jelentéseit és a `narration-fallback.json`
fájlt. A mappa legyen új. A mentés a szinkronhang elkészülte után történik, így
egy későbbi hiba esetén is megmaradhat. Folytatáskor válassz új mappát. A kapcsoló
lektorált feliratokkal és a `--prepare-review-dir` móddal együtt nem használható.

Ha egyetlen mondat sem fér el, a feldolgozás hibával leáll. Bekapcsolt
lektori mentésnél a `translation-review.json` fájlban a `narration_status`
értéke `no_narration_fits`. Az időpontok és a szükséges tempók megmaradnak,
videó nem készül.

A `translation-review.json` fájl `narration_adjustments` listájában keresd a
gyorsított vagy rövidített, ténylegesen beillesztett részeket. A `tempo`
a beállított szorzó, a `shortened` a rövidítés jelzője. A hanghosszakat
48 kHz-es mintákban, az időpontokat ezredmásodpercben adjuk meg. Ha a
hangot mentésből állítjuk vissza, a lista hiányozhat.

Friss narrációnál a `translation-review.json` fájl `narration_fallback_details`
listája megadja az eredeti hangon maradt szakaszok időhatárait, a szükséges és
a megengedett tempószorzót. A `tempo_limit` a határ túllépését jelzi,
a `still_too_long` esetén a gyorsított hang sem fért el.

```sh
python -m source.pipeline input.mp4 assets mrx output.mp4 \
  --save-review-dir review-files --resume
python -m source.translation_review review-files/source-en-grouped.srt \
  review-files/target-hu.srt --narration-fallbacks review-files/narration-fallback.json
```

### Külső SRT javítása a videó végén

A forrásból futtatható segédparancs új fájlt készít. A példában az 1 a
kiválasztott hangsáv abszolút ffprobe-indexe. A saját fájlodhoz tartozó
indexet használd.

```sh
python -m source.dub fit-subtitles video.mp4 eredeti.srt javitott.srt --audio-stream-index 1
```

A határ a kép és a kiválasztott hang közös időtartamának vége, egész
ezredmásodpercre lefelé kerekítve. Csak az üres időblokkok maradnak ki.
A program újraszámozza a blokkokat és rövidíti az utolsó szöveg megjelenési
idejét, ha szükséges. A kezdet és a sorok változatlanok. A kihagyott
blokkok számát és a rövidítést kiírja. Ha egy szöveges rész teljesen
kívülre esne, vagy az időzítés hibás, a mentés leáll.

Lektorált anyagnál külön készíts javított másolatot mindkét nyelvhez.
Ellenőrizd az utolsó mondatot és az üresen maradt szüneteket. Ha a
beszédidő rövid, tömörítsd a mondatot. A lektorált pár időbeli egyezését
a program továbbra is ellenőrzi. Az automatikus munkafolyamat a felismerést
már a közös végpontra korlátozza. Az eredeti hangsávot ez nem rövidíti meg.

### Fordítási jelzések az egyszerű módban

A feldolgozás után a felület megmutatja a lehetséges szám-, nyelvi és
kiejtési problémák számát és első időpontját. A teljes `AVD_REVIEW` lista
a Műszaki részletek végén marad. A jelzések átfogalmazás miatt tévesek is
lehetnek, és nem igazolják a fordítás helyességét. A feliratok kézi javításához
használd az egyszerű mód lektori feliratválasztását vagy a fejlesztői munkafolyamatot.

### Beszédmentes részek összehasonlítása

A kész videó magyar hangsávja az eredetivel összevethető egy ellenőrzött
beszédmaszk alapján. Az FFmpeg és ffprobe legyen elérhető a PATH útvonalon.

```sh
python -m source.gap_quality input.mp4 bilingual.mp4 reviewed-speech.srt
```

Alapból az első eredeti és az egyetlen magyar hangsávot választja. Más
sávhoz a `--source-stream` és `--dub-stream` az ffprobe szerinti abszolút
indexet várja. Mindkét sáv nulláról induljon, azonos mono vagy sztereó
csatornaszámmal. A méréshez két ideiglenes WAV-fájlnak kell hely.

A JSON ablakonként és csatornánként normalizált mintakorrelációt,
szintváltozást és teljes skálájú mintaszámot ad. Alapból legalább 1,5 s-os
réseket vizsgál, a szélektől 250 ms kihagyással, legfeljebb 5 s-os ablakokban.
A beállításokat a `--guard-ms`, `--minimum-ms` és `--maximum-ms` kapcsolók
módosítják. A `no_eligible_gaps` állapotnál nincs mérhető rés. Csendben egyes
értékek nem értelmezhetők.

A mérés időben illesztett hangot feltételez, késleltetést és hangerőt nem
illeszt. Az újramintavételezés és az AAC módosíthatja a mintákat. A beszéd
alatti zenét, a fordítás jelentését és a hallható minőséget külön kell
ellenőrizni.

### Kézzel védett bemutatók

A beszédmentes gitár- vagy más bemutatókat külön SRT-ben jelölheted meg.
Az ellenőrzött angol és magyar feliratok egyik időablaka sem fedheti ezeket.

```sh
python -m source.pipeline input.mp4 assets /path/to/extracted-MRX bilingual.mp4 \
  --reviewed-source reviewed-en.srt --reviewed-target reviewed-hu.srt \
  --protected-srt demonstrations.srt --resume
```

Ütközésnél a narráció előtt megáll a feldolgozás. Ellenőrizd a feliratok
időzítését. Az export a jelölt részekben a narráció csendjét is ellenőrzi.
A védelmi fájl változása érvényteleníti a folytatáshoz mentett eredményeket.
Beszéddel egyidejű hangszerhangnál továbbra is szétválasztás és meghallgatás
szükséges.

### Több beszélő kézi lektorálással

A külön telepíthető, helyi eszköz névtelen beszélőcímkéket javasol. A
személyazonosságot nem állapítja meg. A [modell-előkészítés és a teljes
parancssor](DEVELOPER_GUIDE.md#reviewing-multiple-speakers) ismerteti a
szegmentáló és beszélőjellemző modellek kiválasztását. Feltételeiket
terjesztés előtt ellenőrizd. Az eszköz modelleket nem tölt le.

```sh
python -m pip install -r requirements-diarization.txt
python -m source.speaker_diarization analyze input.mp4 segmentation.onnx embedding.onnx review.json \
  --cues reviewed-en.srt
```

Ismert beszélőszámnál add meg például a `--num-speakers 2` kapcsolót.
Hallgasd meg a szakaszokat, majd minden feliratnál töltsd ki a `speaker`
mezőt. A javaslat tévedhet, különösen zenénél és átfedő beszédnél. Az angol
és magyar feliratok időhatárai egyezzenek. A kézikönyvben bemutatott
hangtérképpel készíthető `speakers.json` fájl átadható a teljes folyamatnak
a `--speaker-manifest` kapcsolóval. A többhangos futás megáll, ha egy
szakasz nem fér el az engedélyezett tempóval. Ilyenkor ellenőrizd és rövidítsd
a fordítást. Az egyszerű mód automatikus beszélőválasztása még nyitott.

### Kísérleti próba a szintetizált hang végével

A `source.dub speak` parancsnál a `--retry-quiet-tail` csak a
`--protect-gaps --fallback-report report.json --explain-fallbacks` kapcsolókkal
használható. A tempóhatáron túlcsúszó önálló mondat generált hangjának
végéből legfeljebb 150 ms halk részt hagy el. A jelentésben a
`quiet_tail_frames_removed` a kihagyott 48 kHz-es minták száma.
Ellenőrizd a szóvégeket meghallgatással. A halk hang is hordozhat beszédet.
Az egyszerű mód ezt a kísérletet nem használja.

### Kézzel jóváhagyott csend felhasználása (kísérleti)

```sh
python -m source.dub speak hu.srt assets/imre/hu_HU-imre-medium.onnx voice.wav \
  --protect-gaps --fallback-report timing.json --explain-fallbacks \
  --gap-audio original.wav --gap-labels labels.srt
```

Az eredeti hangsávot nulláról induló, a felirattal közös idővonalú 16 bites
PCM WAV-ként add meg. A címkéző SRT-ben a meghallgatott, felhasználható
szünet szövege `safe`, a védett részé `protected`. Csak a közvetlenül
szomszédos, jóváhagyott digitális csend használható. Ha az eredeti felirat
védett részbe ér, a program a felolvasás előtt leáll. A kész narrációban
is ellenőrzi a védett szakaszok csendjét.
A program nem ellenőrzi a WAV és a felirat közös eredetét. A jelentésben
az `approved_before_ms` és az `approved_after_ms` mutatja a bővítést.

### Ellenőrzött rövid változat időhiány esetén

A parancssori hangpróbához külön magyar SRT-ben add meg az angol eredetivel
összevetett rövid változatokat. Az időpontok pontosan egyezzenek a célfelirat
érintett soraival. A többi sort hagyd ki. Ellenőrizd a neveket, számokat,
tagadást és a beszélő szándékát is.

```sh
python -m source.dub speak target-hu.srt imre.onnx voice.wav \
  --fallback-report attempts.json --explain-fallbacks --protect-gaps \
  --max-tempo 1.25 --reuse-voice --reviewed-short alternatives.srt
```

Csak a túl hosszú sor kap új próbát. A rövid változat ugyanabba az időablakba,
azonos tempókorláttal kerülhet. A sikeres cserét a jelentésben a
`reviewed_alternative_frames_48k` mező jelöli. A néma vagy túl hosszú változat
helyén marad az eredeti hang. A próbát ne kombináld csendbővítéssel vagy
a halk szóvégek levágásával. Az egyszerű mód nem használja ezt a külön fájlt.
A `check_motivation` jelzésnél ellenőrizd, hogy a fordításban a szándék
helyére nem került-e puszta kötelezettség.
