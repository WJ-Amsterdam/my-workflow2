# Cursusmaterialen — Leergang Aanbestedingsrecht voor juristen (VU, najaar 2026)

Deze map bevat de cursusmaterialen in PDF-vorm waarover de `study-prep` workflow beschikt.

- `planning-leergang-aanbestedingsrecht-voor-juristen.pdf` — de planning van de 15 colleges, het examen (11 januari 2027) en de diploma-uitreiking.

## Materiaal toevoegen

Plaats de overige PDF's van de cursus in deze map, bijvoorbeeld:

```
materials/
  planning-leergang-aanbestedingsrecht-voor-juristen.pdf
  inhoudsopgave.pdf
  college-01-inleiding.pdf
  college-02-aanbestedingsplichtigen.pdf
  ...
  literatuur.pdf
  jurisprudentie.pdf
```

Roep de workflow `study-prep` vervolgens aan met `document_path` wijzend naar het gewenste PDF
(bijvoorbeeld `materials/college-06-uitsluitingsgronden.pdf`), of met `document_url` wijzend naar
een geüploade kopie. Zonder `document_path`/`document_url` gebruikt de workflow de planning als
standaardmateriaal.

## Modes

| Mode | Wat de agent genereert |
| --- | --- |
| `leerplan` | Week-voor-week studieplan tot het examen van 11 januari 2027 |
| `cuecards` | Cue cards (vraag/antwoord) uit het materiaal van een college |
| `drill` | Oefenvragen met modelantwoorden om de stof te drillen |
| `oefencasus` | Een open-boek oefencasus met subvragen en modeluitwerkingen |
| `paper` | Een opzet (rechtsvraag, hoofdstukken, bronnen) voor de paper |

Alle output is in het Nederlands.
