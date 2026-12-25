# 🎬 Generateur de sous-titres pour Reels

Ce projet transforme automatiquement une video en format vertical style Instagram/TikTok, avec :

- des sous-titres animes,
- le mot prononce mis en avant,
- des emojis,
- et un projet After Effects modifiable.

Pas besoin d'etre developpeur : suis simplement les etapes ci-dessous.

---

## ✅ Ce que tu vas obtenir

Pour une video appelee :

```text
ma_video.mp4
```

Le script cree automatiquement :

```text
ma_video.subtitled.mp4
```

C'est la video finale, prete a publier.

Il cree aussi des fichiers pour After Effects si tu veux modifier les sous-titres manuellement.

---

## 🧰 Avant de commencer

Tu dois avoir sur ton ordinateur :

1. **Python 3.12**
2. **FFmpeg**
3. Le dossier du projet telecharge depuis GitHub

Si le projet a deja ete prepare sur ton ordinateur, tu peux directement passer a l'etape suivante.

---

## 📥 Etape 1 - Telecharger le projet depuis GitHub

Sur la page GitHub du projet :

1. Clique sur le bouton vert **Code**.
2. Clique sur **Download ZIP**.
3. Dezippe le fichier.
4. Ouvre le dossier obtenu.

Tu dois voir un fichier appele :

```text
make_reel_subtitles.py
```

---

## 🎥 Etape 2 - Ajouter ta video

Mets ta video dans le meme dossier que :

```text
make_reel_subtitles.py
```

Exemple :

```text
ma_video.mp4
```

Important : si le nom de ta video contient des espaces, ce n'est pas grave.

Exemple :

```text
ma video de test.mp4
```

---

## 💻 Etape 3 - Ouvrir le Terminal dans le dossier

Sur Mac :

1. Ouvre le dossier du projet dans Finder.
2. Fais un clic droit dans le dossier.
3. Clique sur **Nouveau terminal au dossier**.

Si tu ne vois pas cette option, ouvre Terminal puis glisse le dossier dans la fenetre du Terminal.

---

## ▶️ Etape 4 - Lancer le script

Dans le Terminal, tape cette commande en remplacant `ma_video.mp4` par le nom de ta video :

```bash
python3.12 make_reel_subtitles.py "ma_video.mp4"
```

Exemple avec un nom contenant des espaces :

```bash
python3.12 make_reel_subtitles.py "ma video de test.mp4"
```

Appuie sur **Entree**.

Le script peut prendre un peu de temps. Attends qu'il soit termine.

---

## 📤 Etape 5 - Recuperer la video finale

Quand le script est fini, cherche le fichier qui se termine par :

```text
.subtitled.mp4
```

Exemple :

```text
ma_video.subtitled.mp4
```

C'est la video finale avec les sous-titres et les emojis. Tu peux la publier directement.

---

## ✨ Exemple complet

Si ta video s'appelle :

```text
interview.mp4
```

Tu lances :

```bash
python3.12 make_reel_subtitles.py "interview.mp4"
```

Le resultat sera :

```text
interview.subtitled.mp4
```

---

## 🔁 Refaire les sous-titres

Si tu veux forcer le script a reecouter la video et refaire la transcription :

```bash
python3.12 make_reel_subtitles.py "ma_video.mp4" --force-transcript
```

Utilise cette option si :

- tu as change la video,
- les sous-titres sont mauvais,
- tu veux repartir de zero.

---

## 🎛️ Modifier dans After Effects

Le script cree aussi un fichier pour After Effects.

Pour une video appelee :

```text
ma_video.mp4
```

Le fichier After Effects sera :

```text
ma_video.reel_subtitles_after_effects.jsx
```

Pour l'utiliser :

1. Ouvre **After Effects**.
2. Va dans **File > Scripts > Run Script File...**
3. Selectionne le fichier `.jsx`.
4. After Effects cree un projet modifiable.

Dans After Effects, tu peux :

- deplacer les blocs de texte,
- modifier chaque mot,
- changer les emojis,
- deplacer les emojis,
- ajuster le timing.

Les calques importants :

- `Caption XX CONTROL - move this block` : deplace un bloc de sous-titres.
- `Emoji XX CONTROL - move this sticker` : deplace un emoji.
- `BASE VIDEO` : la video propre.

---

## 📁 Les fichiers crees

Pour une video appelee :

```text
ma_video.mp4
```

Le script peut creer :

- `ma_video.subtitled.mp4` : video finale.
- `ma_video.reel_base.mp4` : video verticale sans sous-titres.
- `ma_video.transcript.json` : texte detecte automatiquement.
- `ma_video.reel_subtitles_after_effects.jsx` : script After Effects.
- `ma_video.after_effects_caption_data.json` : donnees pour After Effects.

Le fichier le plus important est :

```text
ma_video.subtitled.mp4
```

---

## ❓ Si ca ne marche pas

### Le Terminal dit que la video est introuvable

Verifie que :

- la video est bien dans le meme dossier que `make_reel_subtitles.py`,
- le nom est exactement le meme,
- tu as bien mis les guillemets autour du nom.

Exemple :

```bash
python3.12 make_reel_subtitles.py "ma video.mp4"
```

### Je ne sais pas quoi taper

Tu peux afficher l'aide avec :

```bash
python3.12 make_reel_subtitles.py --help
```

### After Effects ne trouve pas la video

Garde tous les fichiers generes dans le meme dossier que la video, puis relance le fichier `.jsx`.

---

## ⚠️ Ne supprime pas ces fichiers

Garde toujours :

- `make_reel_subtitles.py`
- `.deps`
- ta video d'origine

Ils sont necessaires pour regenerer une video.

---

## 🔄 Maintenance et dependances

Les dependances Python (`faster-whisper`, `pillow`) sont listees dans `requirements.txt`. **Dependabot** est active sur ce depot pour surveiller les alertes de securite et proposer chaque semaine des mises a jour groupees.

