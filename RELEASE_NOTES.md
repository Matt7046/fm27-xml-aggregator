# FM27 XML Aggregator v0.1.1

## Italiano

Corretto il caricamento degli XML esportati dall'Editor con una lista vuota di modifiche al database (`<list id="db_changes"/>`). Questi file ora possono essere usati sia come fonte principale sia come fonte aggiuntiva. Nessun cambiamento alle regole o ai record aggregati.

## English

Fixed loading Editor XML exports with an empty database changes list (`<list id="db_changes"/>`). These files now work as either the primary or an additional source. Aggregated rules and records are unchanged.

---

# FM27 XML Aggregator v0.1.0

## Italiano

Prima versione pubblica dell'aggregatore di XML esportati dall'Editor di Football Manager 27.

- Unisce regole nazionali, continentali o internazionali e modifiche al database senza riscrivere i singoli record.
- Permette di scegliere il gruppo principale, che viene messo per primo nell'XML risultante.
- Blocca le collisioni rilevabili tra regole o campi del database.
- Include launcher Windows in italiano e inglese, guide bilingui e un modello di manifest JSON.

**Prima dell'unione, verifica ogni XML separatamente nell'Editor e controlla che non vi siano collisioni.** Nell'XML aggregato l'Editor verifica soltanto il gruppo principale; controlla le altre regole in una nuova partita. Il programma produce un XML: importa, salva, verifica il gruppo principale e risalva nell'Editor per ottenere il FMF.

## English

First public version of the aggregator for XML files exported from the Football Manager 27 Pre-Game Editor.

- Combines national, continental, or international rules and database changes without rewriting individual records.
- Lets you choose the primary rule group, which is placed first in the resulting XML.
- Stops on detectable rule or database-field collisions.
- Includes Italian and English Windows launchers, bilingual guides, and a JSON manifest template.

**Verify each XML separately in the Editor and check for collisions before merging.** The Editor verifies only the primary group in the merged XML; test the other rules in a new game. The tool creates XML. Import it, save, verify the primary group, and save again in the Editor to create the FMF.
