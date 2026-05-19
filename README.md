# Sous-titres pour Reel

Ce dossier transforme la video `video input.TS.mp4` en video verticale style Instagram/TikTok, avec sous-titres animes et emojis.

Il cree aussi un fichier pour After Effects, afin de pouvoir deplacer ou modifier chaque sous-titre et chaque emoji separement.

## Ce que tu obtiens

Apres avoir lance le script, les fichiers importants sont :

- `video input.TS.subtitled.mp4`  
  La video finale avec les sous-titres et les emojis.

- `video input.TS.reel_base.mp4`  
  La video verticale propre, sans sous-titres.

- `reel_subtitles_after_effects.jsx`  
  Le fichier a ouvrir dans After Effects pour creer un projet modifiable.

- `video input.TS.editable_subtitles.aep`  
  Ce fichier est cree apres avoir lance le fichier JSX dans After Effects.

## Creer la video avec sous-titres

Ouvre le Terminal dans ce dossier, puis lance :

```bash
python3.12 make_reel_subtitles.py
```

Attends que le script soit termine. La video finale sera :

```text
video input.TS.subtitled.mp4
```

Tu peux envoyer ou publier directement ce fichier.

## Creer le projet After Effects modifiable

1. Ouvre After Effects.
2. Va dans `File > Scripts > Run Script File...`
3. Selectionne `reel_subtitles_after_effects.jsx`.
4. Attends qu'After Effects cree le projet.

Le projet sera sauvegarde ici :

```text
video input.TS.editable_subtitles.aep
```

## Modifier dans After Effects

Dans le projet After Effects :

- Pour deplacer un bloc de sous-titre complet, utilise les calques `Caption XX CONTROL - move this block`.
- Pour deplacer un emoji, utilise les calques `Emoji XX CONTROL - move this sticker`.
- Pour modifier un mot, selectionne son calque texte.
- Les mots en jaune sont des calques separes, avec leur propre timing.
- La video propre s'appelle `BASE VIDEO`.

## Si les sous-titres sont faux

Ouvre :

```text
transcript.json
```

Ce fichier contient les mots detectes et leur timing.

Pour refaire completement la transcription :

1. Supprime `transcript.json`.
2. Relance :

```bash
python3.12 make_reel_subtitles.py
```

## Si After Effects ne trouve pas la video

Garde ces fichiers dans le meme dossier :

- `video input.TS.reel_base.mp4`
- `reel_subtitles_after_effects.jsx`
- `after_effects_caption_data.json`

Puis relance le fichier JSX depuis After Effects.

## Ne supprime pas ces fichiers

Sauf si tu sais exactement pourquoi, garde :

- `.deps`
- `make_reel_subtitles.py`
- `transcript.json`
- `video input.TS.mp4`

Ils sont necessaires pour regenerer la video.
