# Az első nyilvános béta ütemterve

2027. január 2. · [Fejlesztési napló](DEVELOPMENT.md) · [Motor és későbbi profilok](BETA_ENGINE_HU.md)

A cél egy új angol videó önálló magyar szinkronja helyi modellekkel. A kiadásról a mérések és a meghallgatás után külön döntünk. Privát média, átirat és hangminta helyben marad.

## Lezárt fejlesztések

| PR | Eredmény és ellenőrzés |
|---|---|
| [#248](https://github.com/RobCZart82/AI-Video-Dubber/pull/248) · AUDIT-01 | A közös PCM-dekódoló csenddel őrzi az időbélyeghiány helyét. A jel a rés után időben tér vissza 16 és 48 kHz-en. |
| [#249](https://github.com/RobCZart82/AI-Video-Dubber/pull/249) és [#254](https://github.com/RobCZart82/AI-Video-Dubber/pull/254) · AUDIT-02 | A dinamikus maszk megőrzi a kihagyott időablakot. A szintetikus próba közepén 68,8% helyett 100% az eredeti jel. A védett bemutató is teljes szinten marad. |
| [#250](https://github.com/RobCZart82/AI-Video-Dubber/pull/250) és [#251](https://github.com/RobCZart82/AI-Video-Dubber/pull/251) · AUDIT-03 és 03B | A lektori jelentés jelzi a felcserélt számpárokat és a támogatott ragos tartományokat. A jelentés helyességét összetett mondatokban ember ellenőrzi. |
| [#252](https://github.com/RobCZart82/AI-Video-Dubber/pull/252) · Testing14 | A [dinamikus keverés](AUDIO_PRESERVATION.md) a teljes eredeti sávból aktív narráció alatt 10–15% lineáris jelszintet tart meg. Azonos effektív szintnél a cél 12,5%. |
| [#253](https://github.com/RobCZart82/AI-Video-Dubber/pull/253) | A DX7 és a Volca FM2 támogatott alakjai csak felolvasáskor változnak. A #254 közös próbája az időzítést is ellenőrzi. |

## Ellenőrizendő eredmények

- Különböző rögzítőkkel készült MP4-eken ellenőrizzük a hang és a kép együttfutását a kihagyás előtt és után.
- Új videókon hallgassuk meg a nevek kiejtését, az eredeti beszéd visszatérését és a narráció alatt induló hangszerhangot. A hibákhoz rögzítsünk időpontot.
- **AVD-049** · A dokumentációs PR-ban egyeztetjük a súgót, a magyar útmutatót és a motor leírását. Lezárásához a dokumentációs és keverési próbák sikere és a beolvasztás szükséges.
- **AVD-054** · Ugyanebben a PR-ban a regressziós próba ellenőrzi a megjelenített súgót, a dokumentált szinteket és az ütemterv hivatkozásait. A korábbi tartományra visszaállítva hibát kell jeleznie.

## A bétát akadályozó nyitott feladatok

| Sorrend | Feladat | Elfogadási feltétel |
|---|---|---|
| 1 · AVD-050 | Helyi diagnosztika szakaszonként | Egy helyi jelentésben időpont alapján összerendelhető az átirat, a nyers fordítás, a felolvasott szöveg, az időkeret és a tényleges hanghossz. Folytatás után ugyanazok az adatok elérhetők. |
| 2 · AVD-051 | Eredeti nyelven maradt szakaszok | Külön próba az elmaradt felismerésre, üres fordításra, időtúllépésre, hanggenerálási hibára és tempótúllépésre. Minden esethez helyes ok és időablak tartozik. Az ismeretlen ok külön jelölést kap. |
| 3 · AVD-052 | Teljes helyi Whisper–OPUS–Piper próba kézi javítás nélkül | Az [AVD-022 mérésében](PIPELINE_BENCHMARK.md) rögzítsük a modellverziókat, a futásidőt, a memóriát, a narrált és kihagyott időt. A kimenet lejátszható, az eredeti hangsáv választható, a tempó legfeljebb 1,25×. |
| 4 · AVD-053 | Automatikus és lektorált változat összevetése | Az AVD-048 [vakpróbáján](AUDIO_REVIEW_TEMPLATE.md) azonos hangosság mellett, új mintákon külön értékeljük az érthetőséget, jelentéshűséget, kiejtést és háttérarányt. A hibákat és a kézi beavatkozásokat számoljuk össze. |
| 5 · AVD-026 | Telepítés és terjesztés | A [platformjegyzőkönyv](PLATFORM_REVIEW_TEMPLATE.md) mindkét fizikai gépen elkészül. Tiszta Windows x64 és macOS ARM64 telepítés, ékezetes és szóközös útvonal, offline export, megszakítás, folytatás és eltávolítás. A csomagok licenceit, forrásait és ellenőrzőösszegeit is ellenőrizni kell. |

## Későbbi fejlesztések

Az automatikus újrafordítást, a beszélőnkénti hangkaraktert és az alternatív beszédmotorokat a [motor tervében](BETA_ENGINE_HU.md) követjük. A béta alapja továbbra is Piper Imre.
