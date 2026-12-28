# Teljes feldolgozás erőforrásmérése

Az opcionális mérő a valódi Simple Mode motorját futtatja, új MP4-et és külön JSON-jelentést készít. A hangminőséget és a fordítás helyességét nem minősíti; azokat az [A/B értékelőlapon](AUDIO_REVIEW_TEMPLATE.md) is vizsgáljuk. Csak megfelelő felhasználási joggal rendelkező mintán dolgozzunk.

## Futtatás

A projekt gyökeréből, a működő helyi szinkronkörnyezetben telepítsük az opcionális mérőfüggőséget:

```sh
python -m pip install -r requirements-benchmark.txt
python -m source.pipeline_benchmark input.mp4 assets mrx output.mp4 --report run.json
```

Az `assets` és `mrx` helyére a helyi modellek és az MRX könyvtárát írjuk. Az `output.mp4` és a `run.json` még nem létezhet. A `--audio-stream-index` az abszolút hangsávindexet választja; a `--resume` a motor folytatási mentéseit használja. A `--cancel-file` egy fájl megjelenésekor a következő lépéshatáron kér leállást. A megszakítás vagy hiba jelentése is megmarad; erőszakos folyamatleállításnál a JSON `running` állapotú maradhat. A jelentést ilyenkor ne tekintsük befejezett mérésnek.

A `--reviewed-source reviewed-en.srt --reviewed-target reviewed-hu.srt` pár
az átnézett feliratokkal futtatja a motort. A két SRT időzítésének pontosan
egyeznie kell a beszédablakok lefedésében. Ilyenkor a gépi átírás és fordítás
kimarad, ezért automatikus felismerési lefedettség nem mérhető. A JSON csak a
mód használatát jelzi, a feliratok útvonalát és szövegét nem rögzíti.

## Értelmezés

- A falióra szerinti teljes idő mellett a lépésjelzések közötti idő szerepel. Az automatikus fordítás előzetes modellpróbája a teljes idő része, a számozott lépések előtt fut. Az utolsó lépés az eltakarítást is tartalmazhatja; folytatásnál a visszaállítás ideje is része a mérésnek.
- A memória a folyamat és észlelt leszármazottai RSS-értékeinek mintavételezett összege. A megosztott lapok többször számíthatnak, rövid csúcsok kimaradhatnak; a `process_read_errors` jelzi a sikertelen olvasásokat. Ez nem pontos fizikai csúcsmemória.
- A szabad tárhely a kimeneti kötet egészére vonatkozik. Más folyamatok írásai is módosíthatják; a mintavételezés átmeneti csúcsokat kihagyhat. A `disk_read_errors` az olvasási hibák száma.
- A JSON nem tartalmaz bemeneti útvonalat vagy átiratot. A commitot, a bemenet azonosítóját és időtartamát, a modellek és eszközök verzióját, valamint a futás körülményeit külön rögzítsük a [platform értékelőlapon](PLATFORM_REVIEW_TEMPLATE.md). A jelentés önmagában nem igazol tiszta telepítést vagy hallható minőséget.

A `stages` lista minden lépéshez külön közli a minták számát, a legnagyobb
összesített RSS-t és a legkevesebb szabad helyet. A mérő lépésváltáskor
a régi lépés végén és az új elején is mintát vesz.
A `sampled_volume_drop_from_run_start_bytes` a teljes futás kezdetéhez képest
mért legnagyobb szabadhely-csökkenés az adott lépésben. Az előző lépések
megmaradt fájljai is beleszámítanak, ezért ezeket az értékeket ne adjuk össze.
Ha a kezdő mérés sikertelen, a különbség `null`.

## AVD-022 · Hosszú feliratok külön mérése

A projekt gyökeréből futtasd háromszor a `python3 -m source.subtitle_benchmark --cues 3600` parancsot. A mediánt hasonlítsd össze azonos gépen. Minden sor két másodperc. A 12 dB helyett 2 dB szándékos hiba, amelyet a teljes magyar sorhoz és az angol eredetihez viszonyítva is jelzünk. A mérés 7200 jelzést és 3600 jelentéssort vár. A JSON ideiglenes mappába kerül. Az időérték nem CI-küszöb. Nincs média, beszédszintézis vagy videóexport ebben a részpróbában.
