# Sous-titres pour Reel

Ce dossier sert a transformer une video en video verticale style Instagram/TikTok, avec sous-titres animes et emojis.

Tu peux choisir quelle video utiliser en tapant son nom dans le Terminal.

## 1. Mettre la video dans ce dossier

Place ta video dans ce dossier, au meme endroit que :

```text
make_reel_subtitles.py
```

Exemple :

```text
ma_video.mp4
```

## 2. Lancer le script avec le nom de la video

Dans le Terminal, lance :

```bash
python3.12 make_reel_subtitles.py "ma_video.mp4"
```

Si le nom contient des espaces, garde bien les guillemets :

```bash
python3.12 make_reel_subtitles.py "ma video de test.mp4"
```

## 3. Recuperer la video finale

Si tu lances :

```bash
python3.12 make_reel_subtitles.py "ma_video.mp4"
```

Le script cree :

```text
ma_video.subtitled.mp4
```

C'est la video finale avec les sous-titres et les emojis.

## Utiliser la video par defaut

Si tu ne tapes aucun nom, le script utilise automatiquement :

```text
video input.TS.mp4
```

Commande :

```bash
python3.12 make_reel_subtitles.py
```

La video finale sera :

```text
video input.TS.subtitled.mp4
```

## Refaire la transcription

Si tu veux forcer le script a reecouter la video et refaire les sous-titres :

```bash
python3.12 make_reel_subtitles.py "ma_video.mp4" --force-transcript
```

Tu peux aussi supprimer le fichier de transcription correspondant.

Exemple :

```text
ma_video.transcript.json
```

Puis relancer le script.

## Fichiers crees pour une video

Pour une video appelee :

```text
ma_video.mp4
```

Le script cree ces fichiers :

- `ma_video.subtitled.mp4`  
  La video finale avec sous-titres.

- `ma_video.reel_base.mp4`  
  La video verticale propre, sans sous-titres.

- `ma_video.reel_subtitles_after_effects.jsx`  
  Le fichier a ouvrir dans After Effects pour creer un projet modifiable.

- `ma_video.after_effects_caption_data.json`  
  Les donnees de timing et de placement.

- `ma_video.transcript.json`  
  La transcription de la video.

## Creer le projet After Effects modifiable

1. Ouvre After Effects.
2. Va dans `File > Scripts > Run Script File...`
3. Selectionne le fichier JSX cree par le script.

Exemple :

```text
ma_video.reel_subtitles_after_effects.jsx
```

After Effects va creer un projet avec des calques modifiables.

## Modifier dans After Effects

Dans le projet After Effects :

- Pour deplacer un bloc de sous-titre complet, utilise les calques `Caption XX CONTROL - move this block`.
- Pour deplacer un emoji, utilise les calques `Emoji XX CONTROL - move this sticker`.
- Pour modifier un mot, selectionne son calque texte.
- Les mots mis en avant sont des calques separes avec leur propre timing.
- La video propre s'appelle `BASE VIDEO`.

## Si After Effects ne trouve pas la video

Garde tous les fichiers crees dans le meme dossier que la video.

Puis relance le fichier JSX depuis After Effects.

## Aide rapide

Pour afficher l'aide du script :

```bash
python3.12 make_reel_subtitles.py --help
```

## Ne supprime pas ces fichiers

Sauf si tu sais exactement pourquoi, garde :

- `.deps`
- `make_reel_subtitles.py`
- ta video d'origine

Ils sont necessaires pour regenerer la video.
