# Aggregatore XML FM27

**Italiano** · [English](README.en.md)

Programma locale per unire **regole avanzate e modifiche al database** esportate dall'Editor di Football Manager 27 in un solo XML. Accetta un numero arbitrario di fonti: nazioni, regole continentali o internazionali, purché siano esportate nel formato XML dell'Editor. Usa solo Python 3 e la libreria standard.

**Download:** [pacchetto ZIP v0.1.0](https://github.com/Matt7046/fm27-xml-aggregator/releases/download/v0.1.0/FM27-XML-Aggregator-v0.1.0.zip). Estrailo in una cartella prima di avviare il BAT. È necessario Python 3.

## Condizioni prima dell'unione

1. Importa **ogni XML separatamente** nell'Editor, partendo ogni volta da un database pulito. Salva il relativo FMF, verifica tutte le regole disponibili, poi risalva il FMF. Conserva l'XML esportato da quella prova.
2. Controlla che le fonti **non modifichino le stesse regole o gli stessi campi del database**. Il programma blocca le collisioni che riesce a identificare: stesso ID competizione o nazione tra fonti, stesso campo dello stesso record del database, oppure record identici senza un ID riconoscibile. Per le regole aggregate e i riferimenti indiretti serve comunque una revisione manuale.
3. Usa copie sperimentali. L'aggregatore non modifica gli XML sorgente e rifiuta di sovrascriverli come output.

La verifica dell'XML **aggregato** nell'Editor riguarda soltanto il gruppo delle regole principale scelto nel manifest (nazione, continente o gruppo internazionale). Un esito positivo non verifica le altre nazioni. Nel gioco va avviata una nuova carriera per controllare che le regole delle altre fonti vengano applicate. La prova Italia–Spagna ha confermato il funzionamento dell'aggregazione: con l'Italia davanti, le regole italiane sono passate 7/7 e C.D. Fortuna è comparso nella massima divisione spagnola nella prova in gioco riferita dall'autore.

## Uso

Su Windows puoi fare doppio clic su [Avvia aggregatore.bat](Avvia%20aggregatore.bat) per scegliere il manifest con una finestra in italiano. [Launch aggregator.bat](Launch%20aggregator.bat) offre la stessa finestra in inglese. Puoi anche trascinare un manifest su uno dei due BAT. È necessario Python 3; i launcher cercano `py -3` e poi `python`.

Per iniziare, copia [il modello di manifest](examples/manifest.template.json), modifica i nomi e i percorsi degli XML verificati e poi scegli il manifest con il BAT. I percorsi relativi sono risolti rispetto alla cartella del manifest. L'[esempio Italia–Spagna](examples/italy_spain_fortuna.json) richiede anche il repository della mod nella cartella accanto a questo progetto.

```powershell
cd fm27-xml-aggregator
python -m fm27_xml_aggregator examples\italy_spain_fortuna.json
```

Il programma crea l'XML e un file `.report.json` con hash SHA-256, ordine delle fonti e conteggi. Per rigenerare un output esistente, aggiungi `--overwrite`.

```powershell
python -m fm27_xml_aggregator examples\italy_spain_fortuna.json --overwrite
```

Importa l'XML risultante nell'Editor dopo **Carica database**. Salva il FMF, verifica il gruppo principale e salva di nuovo. Il programma produce XML, non FMF: il FMF lo genera l'Editor.

## Manifest

```json
{
  "format": 1,
  "primary": "italia",
  "output": "../output/unione.xml",
  "sources": [
    {"name": "italia", "path": "italia.xml", "rules": "all", "db_changes": true},
    {"name": "spagna", "path": "spagna.xml", "rules": "all", "db_changes": true},
    {"name": "europa", "path": "europa.xml", "rules": "all", "db_changes": true}
  ]
}
```

`primary` indica la fonte da usare come radice del file aggregato; i suoi blocchi di regole vengono messi per primi. Seguono le altre fonti nell'ordine del manifest. `rules` può essere `"all"`, una lista di indici da zero (per esempio `[0, 3, 5]`) o un intervallo `{"start": 0, "stop": 14}` con `stop` escluso. `db_changes: false` evita di copiare le modifiche al database da una fonte che le contiene già in un'altra. Questa opzione è utile per gli XML già aggregati, come nell'esempio Fortuna; per nuovi lavori è meglio partire da esportazioni separate e verificate.

L'aggregatore conserva i record originali senza riscriverli, mantiene i metadati e il gruppo principale della fonte `primary` ed elimina l'eventuale vecchio marcatore di verifica. Blocca collisioni tra fonti, ma **non risolve** da solo dipendenze tra competizioni, ID creati nell'Editor, riferimenti incrociati, versioni di database incompatibili o errori che emergono solo nella simulazione. La verifica indipendente e il test nel gioco restano necessari.

## Test del programma

```powershell
python -m unittest discover -s tests -v
```

Il progetto è separato dalla mod `fm27-italian-youth-revolution`: l'esempio legge i suoi XML ma non li modifica e non pubblica nulla.
