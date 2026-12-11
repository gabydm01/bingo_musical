# Bingo Musical: party guide

## What's in the folder
| File | What it is |
|---|---|
| `bingo_fiesta.py` | The only script. Downloads the songs and builds the PDF and the web page |
| `plantilla.html` | Template for the web page (the script fills it in) |
| `canciones.txt` | The song list, one per line. **The single source of truth**: edit it freely |
| `cartones_bingo.pdf` | Printed cards Nº 1–20 plus a DJ checklist page (generated) |
| `web/index.html` | The page players open on their phones (generated, all in one file) |

You only need `pip install reportlab` (plus `pip install spotifyscraper` if you download from Spotify).

## Before the party
1. **Songs.** `python bingo_fiesta.py descargar` downloads the playlist set in `PLAYLIST_URL` to `canciones.txt`.
   Delete or rename lines if you want. Titles are cleaned automatically ("(feat. …)", " - Remix" and so on).
2. **Settings** at the top of `bingo_fiesta.py`: `ID_PARTIDA`, `DIMENSION` (4 = 4×4), `NUM_CARTONES`.
3. **Build.** `python bingo_fiesta.py preparar` creates the PDF and `web/index.html`.
4. **Put the web page online** (choose one):
   - **Internet (easiest):** drag the `web` folder onto https://app.netlify.com/drop (or use GitHub Pages).
     You get a URL. Paste it into `URL_WEB` and run `preparar` again: the PDF gets a first page with a big QR
     code to print and stick on the wall. (The cards don't change.)
   - **Same wifi, no hosting:** `python bingo_fiesta.py servir` prints two addresses: one for players and one for you (`…/?dj`).
     Your computer has to stay on and on the same wifi as the phones.

> ⚠️ Cards are generated from `ID_PARTIDA` + the song list. If you change either one, **all** cards change:
> print the PDF and upload the web page again together. The code "lista xxxxxx" printed under each card and shown
> in the DJ panel must match.

## During the party
- **Players:** everyone scans **the same QR code**, and each phone gets its own card with a number (Nº 1000 and up).
  Refreshing keeps the same card. There's no "new card" button, so nobody can re-roll.
  Whoever has a paper card plays on paper (Nº 1–20). To use it on a phone instead: `…/index.html?carton=7`.
- **DJ:** open `…/index.html?dj`
  1. Show the QR (or project it).
  2. Press **🎲 Siguiente canción** to draw a random unplayed song, or tick off the songs you play from Spotify.
  3. When someone shouts "¡Línea!" or "¡Bingo!", type in their **card number** and press **Comprobar**: you see
     which songs have actually played and whether the line or bingo is valid. Works for paper and phone cards.
  4. **Nueva partida** clears the played list for another round (cards stay the same).

  The played list is saved in the DJ's browser: reloading doesn't lose it.

## Rules (suggestion)
- Línea = a full row or column. Bingo = the whole card.
- How long it lasts (simulation with 59 songs and 20 players, median):
  | Card | First line | First bingo |
  |---|---|---|
  | 3×3 | ~12 songs | ~42 songs |
  | 4×4 | ~17 songs | ~50 songs |
  | 5×5 | ~21 songs | ~54 songs |

  A full bingo needs most of the playlist, so at ~3 min per song, play short clips (30–60 s) or
  give prizes for lines too. More players make it a bit faster; more songs make it slower.
