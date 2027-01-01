# Helyi fordítómodellek próbája · 0.1.6 · 2026-12-13

## Új, elkülönített szöveges próba · 2026-12-18

A [v1 próbaszöveg](../../examples/translation_holdout_v1.srt) húsz új, saját
példamondatot tartalmaz. Zenei és általános helyzetekben vizsgálható a tagadás,
az irány, a számok, a nevek, a szakkifejezések és az állítások megőrzése.
A mondatokat nem használtuk a korábbi szabályok hangolására. Az összehasonlítás
előtt rögzítsük az elfogadási feltételeket, és a próbához ne igazítsuk utólag
a szabályokat. Új hangoláshoz új próbakészlet kell. Ez szintetikus szövegminta,
független valós videós és halláspróba továbbra is szükséges.

Két helyi változat elkészítése és vak értékelőlap generálása a projekt gyökeréből

```sh
python -m source.translate examples/translation_holdout_v1.srt /path/to/opus base.srt --group-cues
python -m source.translate examples/translation_holdout_v1.srt /path/to/opus glossary.srt --group-cues --technical-glossary
python -m source.blind_review examples/translation_holdout_v1.srt review base.srt glossary.srt --key /path/to/answer.csv
```

A kimeneti fájlok és a `review` mappa még ne létezzenek. Az `answer.csv` fájlt
az értékelés végéig külön őrizzük. A bíráló csak a `review/review.csv` fájlt
kapja meg. A `meaning` és `naturalness` mezőbe külön 1–5 közötti egész pontszám
kerül. A `critical_errors` mezőbe `none` vagy `nincs` kerüljön, ha nincs súlyos
hiba. Egyébként az alábbi neveket használjuk, több hibát `|` jellel elválasztva

- `negation` — hiányzó vagy hozzáadott tagadás
- `direction` — megfordított művelet vagy irány
- `number` — téves szám vagy mértékegység
- `name` — téves név
- `omission` — kihagyott állítás
- `addition` — hozzáadott állítás
- `terminology` — jelentést módosító szakkifejezés
- `other` — más súlyos hiba, magyarázattal a `notes` mezőben

Az értékelés lezárása után a kulccsal készíthető összesítés

```sh
python -m source.translation_review_scores review/review.csv /path/to/answer.csv
```

Az összesítő változatonként közli a két átlagot, a súlyos hibás mondatok számát,
a kategóriákat és az érintett azonosítókat. Hiányos vagy ismételt soroknál leáll.
A pontszámok emberi értékelésből származnak. Az eszköz nem hoz automatikus
kiadási döntést. Több bíráló eredményét külön őrizzük meg.

## Korábbi modellpróba

A vizsgálat kérdése, hogy érdemes-e lecserélni az egyszerű mód fordítóját.
A [próbaszöveg](../../examples/translation_eval.srt) tíz angol feliratblokkjából
kilenc fordítási egység lett. Az első kettő ismert zenei eset. A további hét
új, köztük egy két részre bontott mondat. A vizsgálat csak szövegre vonatkozik.

## A próba megismétlése

A [fejlesztői környezetben](DEVELOPER_GUIDE.md) futtasd a projekt gyökeréből.
A két OPUS-futás között csak a szakmai szótár kapcsolója változik.
Az elsőben is megmarad a közös mondatkezelés. A Qwen közvetlenül fordít,
a magyar vázlat utólagos lektorálását külön kell vizsgálni.

```sh
python -m source.translate examples/translation_eval.srt assets/opus base.srt --group-cues
python -m source.translate examples/translation_eval.srt assets/opus simple.srt --group-cues --technical-glossary
python -m source.translation_eval /path/to/llama-completion /path/to/Qwen3-1.7B-Q8_0.gguf examples/translation_eval.srt small.srt
python -m source.translation_eval /path/to/llama-completion /path/to/Qwen3-4B-Q4_K_M.gguf examples/translation_eval.srt medium.srt
python -m source.blind_review examples/translation_eval.srt review base.srt simple.srt small.srt medium.srt
```

Új fájlneveket és még nem létező mappát válassz. A két Qwen-parancshoz
külön beszerzett, ellenőrzött helyi futtató és modell kell. Ezeket a program
nem tölti le, és a telepítőbe sem kerülnek. A próba rövid, saját tesztmondatokra
készült. A 160 tokenes határnál a válasz félbeszakadhat. A hibás kimenetet is
őrizd meg az értékeléshez.

A bíráló csak a `review/review.csv` fájlt kapja meg. A sorrend mondatonként
változik. A `meaning` és `naturalness` mezőket külön értékelje 1–5 között.
Az 1 hibás jelentést, illetve nehezen érthető szöveget jelöl, az 5 teljes
tartalmi egyezést, illetve élőbeszédben is természetes mondatot. A `notes`
mezőben külön jelölje a megfordított utasítást, kihagyást, téves számot
vagy kitalált tényt. Ezeket az átlagpontszám nem írhatja felül.
Csak ezután használjuk a `key.csv` fájlt az azonosításhoz az `id` és
`option` oszlopok alapján. Az első műszaki próba nem független vakteszt.

## Ellenőrzött bemenetek

- OPUS-MT en–hu, a [projekt modelljegyzéke](../../source/assets.json) szerint.
- [Qwen3 1.7B Q8_0](https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/tree/90862c4b9d2787eaed51d12237eafdfe7c5f6077), SHA-256 `061b54daade076b5d3362dac252678d17da8c68f07560be70818cace6590cb1a`.
- [Qwen3 4B Q4_K_M](https://huggingface.co/Qwen/Qwen3-4B-GGUF/tree/bc640142c66e1fdd12af0bd68f40445458f3869b), SHA-256 `7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5`.
- [llama.cpp b13171](https://github.com/ggml-org/llama.cpp/releases/tag/b13171), macOS ARM64 archívum SHA-256 `2aabc6be47f7287c30c734c6af2118a765b8e1db17bde84af3a34c134561d84b`.

Mindkét Qwen-modell adatlapján Apache-2.0 szerepel. Ez a próba nem változtat
a kiadási csomag tartalmán. A [terjesztési ellenőrzés](DEPENDENCIES.md) külön feladat.

## Eredmények és döntés

| Változat | Teljes idő | Jelzett csúcs-RSS | Modell a lemezen |
|---|---:|---:|---:|
| OPUS szótár nélkül | 6,70 s | 615 MiB | 296 MiB |
| OPUS szótárral | 5,76 s | 615 MiB | 296 MiB |
| Qwen3 1.7B Q8_0 | 37,06 s | 3778 MiB | 1749 MiB |
| Qwen3 4B Q4_K_M | 46,88 s | 5111 MiB | 2382 MiB |

Mac mini M1, CPU, négy szál. A Metal parancssor létrehozása ebben a környezetben
nem sikerült. Változatonként egy mért futás, a Python folyamat indításától
a kilépésig, monotón órával. A memória a külön mérőfolyamat által jelentett
`getrusage(RUSAGE_CHILDREN).ru_maxrss` értéke, nem a teljes rendszerigény.
A lemezméret az OPUS mappára, illetve a GGUF fájlokra vonatkozik. A Qwen
minden egységhez új folyamatot indított, az OPUS egyszer töltötte be a modellt.
Ebből nem lehet következtetni a folyamatosan betöltött modellek sebességére.
A két Qwen kvantálása is eltér. A kisebb OPUS-idő egyetlen futás eredménye.

Mind a négy változat időlefedettsége 100% volt. A kisebb Qwen ugyanakkor
megfordította a 6. mondat utasítását. A nagyobbik a 8. mondatból kihagyta
a leves hűlését. Az OPUS a 6. mondatban a gain szót nyereményként értette,
a 9. mondatban pedig takarításként fordította a gitárhang kitisztulását.

**Döntés:** marad a szótárral kiegészített OPUS. A következő kísérletben
az angol szöveg és a magyar vázlat együtt szolgáljon a lektor bemenetéül.
Külön mérjük az utasítás irányát, a tagadást és a hiányzó információkat.
Nyitott a Windows-mérés, a vak értékelés és a memóriában tartott modell próbája.

## Kimenetek az ellenőrzéshez

A két OPUS-változat csak az első három sorban tért el. Az ismétlődő első
Qwen-választ rövidítve közöljük.

### 1. A barrelhouse piano player.

- OPUS — Egy hordóházi zongorista.
- OPUS + szótár — Egy blueszongorista.
- Qwen 1.7B — Kövesztyűs kemenyfogású kemenyfogású kemenyfogású kemenyfogású ke…
- Qwen 4B — Egy kétajtós kávézó szívó.

### 2. So you're accompanying yourself.

- OPUS — Szóval elkíséred magad.
- OPUS + szótár — Így saját magadat kíséred.
- Qwen 1.7B — Ezért segítesz magadnak.
- Qwen 4B — Tehát magaddal szolgálod.

### 3. Don't raise the pickup by 2 mm. Lower it by 1 mm instead.

- OPUS — Ne emeld 2 mm-rel a pickupot. Inkább 1 mm-rel engedd le.
- OPUS + szótár — Ne emeld 2 mm-rel a hangszedőt. Inkább 1 mm-rel engedd le.
- Qwen 1.7B — Nem emelje meg a kiegészítőt 2 mm-rel. Szükség van 1 mm-re a lecsökkentésre.
- Qwen 4B — Ne emelj fel a kivesetőt 2 mm-rel. Csökkentsd 1 mm-rel.

### 4. The guitar sounds a little thin when I switch to the bridge pickup.

- OPUS — A gitár egy kicsit vékonynak tűnik, amikor átállok a hídra.
- Qwen 1.7B — A gitár kiszereléses, amikor a bridge kijelzőbe váltam.
- Qwen 4B — A gitár egy kicsit vékony hangot ad, amikor átmennek a híd kivevőre.

### 5. I didn't buy the first one, even though it was cheaper.

- OPUS — Nem én vettem az elsőt, még akkor sem, ha olcsóbb volt.
- Qwen 1.7B — Nem vásároltam a másodikat, mégis kevesebb volt.
- Qwen 4B — Nem vettem a第一个 egyet, bár olcsóbb volt.

### 6. Turn the gain down until the red light stops flashing.

- OPUS — Halkítsd le a nyereményt, amíg a piros fény el nem áll.
- Qwen 1.7B — Növelj a gain-t, amíg a piros fény nem látszik meg.
- Qwen 4B — Csökkentsd a kiegyensúlyozási értéket, amíg a piros fény nem fogy meg.

### 7. The train leaves at 7:15, but we need to be there by 7.

- OPUS — A vonat 7:15-kor indul, de 7-re ott kell lennünk.
- Qwen 1.7B — A vasút 7:15-ig indul, de meg kell várni, hogy 7 órakor érjen el.
- Qwen 4B — A vonat 7:15-kor indul, de ott kell lenni 7-re.

### 8. You can leave the lid on while the soup cools down.

- OPUS — Rajta hagyhatod a fedelet, amíg lehűl a leves.
- Qwen 1.7B — Az étel melegedéséig a tálalószelvényt ismerje le.
- Qwen 4B — Megmaradhat a fedél.

### 9. What I like about this amp is that it cleans up when you roll back the volume on your guitar.

- OPUS — Azt szeretem ebben az erősítőben, hogy feltakarít, ha visszatekered a gitár hangerőjét.
- Qwen 1.7B — Mi tetszik ezen az amp-ben, hogy amikor a gitárom szintjét leesedésre tennéd, az szépen kiszedi.
- Qwen 4B — Mi szeretem ezt a kivezetőben, hogy tisztává válik, ha visszanyúl a gitárhoz.

## Tagadások ellenőrzése · 2026-12-18

A `source.translation_review` a közös időablakokban jelzi a lehetséges
hiányzó vagy hozzáadott tagadást. Az angol összevonásokat és néhány magyar
tagadó alakot ismeri, a „not only” és „nem csak” szerkezetet külön kezeli.
A jelzés kézi ellenőrzésre szolgál, a feliratokat és a kilépési állapotot nem
módosítja. Átfogalmazás, kettős tagadás vagy több mondatot összekötő ablak
esetén téves vagy hiányzó jelzés is előfordulhat.

## Kétnyelvű lektorálási próba · 2026-12-13

A modell ugyanazt az angol szöveget és a 0.1.5-ös szótárral készített
OPUS-vázlatot kapja. A lektor feladata a hibák javítása a helyes részek
megőrzésével. A második körben a [szakmai szójegyzék](../../examples/audio_terms.json)
csak az angol szövegben szereplő kifejezésekhez ad útmutatást.
A szavakat az első mérés hibái alapján választottuk, ezért ez a kör
ismert példák ellenőrzésére szolgál. Az eredményből nem következik,
hogy más témákban is javul a fordítás.

A korábban elkészített `simple.srt` fájllal futtasd mindkét modellre,
külön kimeneti fájlokkal. Az alábbi példa a nagyobbik modellt használja.

```sh
python -m source.translation_eval /path/to/llama-completion /path/to/Qwen3-4B-Q4_K_M.gguf examples/translation_eval.srt edited.srt --draft simple.srt
python -m source.translation_eval /path/to/llama-completion /path/to/Qwen3-4B-Q4_K_M.gguf examples/translation_eval.srt guided.srt --draft simple.srt --terms examples/audio_terms.json
python -m source.translation_review examples/translation_eval.srt guided.srt --strict-timing
python -m source.blind_review examples/translation_eval.srt edit-review simple.srt edited.srt guided.srt
```

A vázlat időpontjainak pontosan egyezniük kell az összevont angol blokkokkal.
A kísérleti eszköz új SRT-t ír. A számok, tagadás, irány, ismétlés, idegen
írásrendszer vagy feltűnő rövidülés miatt jelzett részeket hallgatás előtt
ellenőrizni kell. Az ellenőrzés csak néhány mintát ismer fel. A jelzés hiánya
nem minősíti a fordítást. A fenti négy futás részben egyidejű volt, ezért
a sebességüket nem rangsoroljuk.

| Modell | Módosított egység szójegyzék nélkül | Szójegyzékkel | Megfigyelés |
|---|---:|---:|---|
| Qwen3 1.7B | 1/9 | 3/9 | A „feltakarít” helyére „kitisztul a hangja” került, de a hangerő visszavételéből „visszateszed” lett. |
| Qwen3 4B | 5/9 | 6/9 | A „hídra” helyére „hídhangszedőre” került. A 9. mondatba indokolatlanul bekerült a „valószínűleg”. |

A darabszám szövegeltérést mér, nem javulást. A 4B mindkét változata
a „7-re” határidőt „7-kor” időpontra változtatta. A számok megegyeztek.
A 6. mondatban a szójegyzékkel mindkét modell felismerte az erősítést,
de a villogás megszűnését továbbra sem adta vissza pontosan.
Ellenőrzött célmondat: „Vedd vissza az erősítést, amíg a piros jelzőfény
abba nem hagyja a villogást.”

**Döntés.** A lektor javaslatai nem kerülnek automatikusan a narrációba.
A következő próbához új, a szójegyzék összeállításakor nem használt
példák kellenek. Külön vizsgálandó a határidő és az időpont különbsége,
valamint az alaptalan bizonytalanság és a művelet irányának változása.

## 2026-12-18 — Gitáros szakkifejezések

Egy helyi oktatóvideó szöveges átnézése során a hangnem, a hammer-on,
a kettősfogás, a bund és a shuffle fordításában találtunk hibákat.
A szótár most a forráskifejezés és a gitáros környezet alapján javít néhány
jellegzetes magyar félrefordítást. A névvel jelölt hangnemet csak egyértelmű
szövegkörnyezetben őrzi meg. A példák a szabályok készítéséhez szolgáltak,
így független minőségméréshez új anyag és meghallgatás kell.

Az azonos helyi átirat 46 fordítási egységéből négy szövege változott.
Az időbélyegek mind a 46 egységnél megegyeztek. A módosított részeket
szövegesen átnéztük. A többi mondat jelentését és a hangot ez a próba
nem igazolja.

## Gitáros szaknyelv ellenőrzése · 2027-01-01 · PR #244

A helyi összehasonlításban ugyanaz a 30 előre kiválasztott angol fordítási egység és egy külön, gitáros témát jelző kontrollmondat szerepelt. Azonos OPUS-MT modellel, bekapcsolt szakszótárral futott a főág és a javított változat. A kontroll változatlan maradt. A 20 módosult egységben külön vizsgáltuk a szakszót és a megmaradt mondathibákat. A hangkitartás pontosabb megnevezése mellett például a sárgaréz megmunkálásáról szóló mondat még lektorálást igényel.

A következő vakpróba új mondatokon külön pontozza a tárgyat, a ragozást, a számok jelentését és a mondat természetességét. Ellenpéldaként szerepeljen konyhai edény, sportoló és ételátvétel is. A mostani részletek a szabályok kialakításához szolgáltak, ezért nem számítanak független mérésnek.
