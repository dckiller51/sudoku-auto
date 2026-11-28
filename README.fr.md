# Sudoku Auto — solveur pour Microsoft Sudoku

[![Release](https://img.shields.io/github/v/release/dckiller51/sudoku-auto?label=version)](https://github.com/dckiller51/sudoku-auto/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/dckiller51/sudoku-auto/total?label=t%C3%A9l%C3%A9chargements&color=brightgreen)](https://github.com/dckiller51/sudoku-auto/releases)
[![Build](https://github.com/dckiller51/sudoku-auto/actions/workflows/build.yml/badge.svg)](https://github.com/dckiller51/sudoku-auto/actions/workflows/build.yml)
[![License: MIT](https://img.shields.io/github/license/dckiller51/sudoku-auto)](LICENSE)
![Windows](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6?logo=windows&logoColor=white)
![Languages](https://img.shields.io/badge/languages-EN%20%7C%20FR%20%7C%20ES%20%7C%20DE-blueviolet)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-Offrez--moi%20un%20caf%C3%A9-FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/dckiller)

[English](README.md)

Sudoku Auto lit la grille affichée dans **Microsoft Sudoku** (Windows) et vous
montre sa solution. Il lit aussi n'importe quelle image ou capture d'écran d'un
Sudoku. Un mode optionnel, verrouillé, peut remplir la grille dans le jeu à
votre place.

![Sudoku Auto](docs/screenshot.png)

Il gère **tous les modes et thèmes** du jeu, testés sur le vrai jeu :

| | |
|---|---|
| Classique, 6 niveaux (jusqu'à Grand maître) | ✅ |
| Irrégulier (boîtes de formes libres) | ✅ boîtes détectées automatiquement |
| Brise-glace | ✅ casse la glace en un minimum de coups |
| Thèmes Simple, Mosaïques, Noir et blanc | ✅ |
| Thème Symboles (icônes à la place des chiffres) | ✅ reconnues grâce au pavé du jeu |

L'application existe en **français, anglais, espagnol et allemand** (choisie
d'après la langue de Windows, modifiable dans *Réglages*).

## ⚠️ Usage conseillé

**Le mieux est d'utiliser Sudoku Auto pour afficher la solution et de jouer
vous-même** (quand vous bloquez, pour vérifier une grille, pour apprendre).

Le jeu automatique est **verrouillé** par défaut. Pour le déverrouiller, il faut
lire et accepter un avertissement, à chaque lancement :

- n'utilisez **pas** le jeu automatique pour les défis quotidiens, les
  classements, les événements ou les succès Xbox : cela peut être considéré
  comme de la triche et enfreindre les
  [conditions d'utilisation de Microsoft](https://www.microsoft.com/fr-fr/servicesagreement) ;
- vous l'utilisez **à vos propres risques** ; l'auteur décline toute
  responsabilité, notamment en cas de restriction de votre compte.

## Utilisation

1. Téléchargez **SudokuAuto.exe** depuis la page *Releases* et lancez-le
   (aucune installation).
2. Ouvrez **Microsoft Sudoku** et commencez une partie.
3. Cliquez **🔍 Lire le jeu et afficher la solution**.

Autres boutons :

- **Ouvrir une image… / Coller une image** : résout une photo ou une capture
  (Windows + Maj + S, puis « Coller une image »).
- Si un chiffre est mal lu (affiché en rouge s'il crée un doublon), cliquez la
  case dans la grille de l'appli et tapez le bon chiffre.
- **🔒 Jouer automatiquement…** : après acceptation de l'avertissement, l'appli
  se réduit, lit la grille et joue coup par coup. **Pour arrêter : touche
  Échap** (ou souris dans un coin de l'écran).

Réglages : **Vitesse** (Normale par défaut ; Prudente si le jeu rate des
saisies), **Remplir d'abord** lignes / colonnes / carrés, **Langue**.

> Windows SmartScreen peut avertir au premier lancement d'un .exe non signé :
> « Informations complémentaires » → « Exécuter quand même ». Le code source
> est public et l'exe est fabriqué à partir de lui par GitHub Actions.

## Comment ça marche

- **Lecture** : la grille est localisée dans la fenêtre du jeu, puis chaque case
  est comparée aux 9 boutons du pavé du jeu (même police, mêmes symboles,
  quel que soit le thème). Un second lecteur, entraîné sur les polices Windows,
  sert de contrôle et lit les images sans pavé.
- **Boîtes irrégulières** : déduites des traits épais (ou des couleurs).
- **Résolution** : algorithme X de Knuth (Dancing Links), comme le projet
  d'origine [mchung94/sudoku-solver](https://github.com/mchung94/sudoku-solver).
- **Jeu** : pour chaque coup, clic sur la case puis chiffre tapé au **pavé
  numérique du clavier** (fonctionne en AZERTY comme en QWERTY ; la rangée du
  haut d'un clavier AZERTY tape des symboles, que le jeu ignore). Le pavé 1-9
  affiché à l'écran n'est jamais cliqué ; s'il reste un chiffre « enfoncé »
  (qui ferait poser ce chiffre au clic), il est d'abord relâché.
- **Contrôles à chaque coup** : l'écran est relu avant et après chaque coup ;
  la case visée doit être sélectionnée avant de taper ; après le coup, toute
  la grille est comparée à la solution et l'appli s'arrête à la moindre
  différence (confirmée par une seconde lecture). Aucun clic n'est envoyé si
  une autre fenêtre recouvre le jeu.
- **Rechargements** : le jeu affiche parfois « Chargement… » en revenant au
  premier plan ; l'appli patiente jusqu'à ~12 s.
- **Brise-glace** : un chiffre correct envoie une onde de choc sur **sa ligne et
  sa colonne**. Chaque coup est choisi pour toucher le plus de glace possible.

## Soutenir le projet

Sudoku Auto est gratuit. S'il vous rend service, vous pouvez m'offrir un café,
du montant de votre choix, sur Ko-fi : **https://ko-fi.com/dckiller** ☕

## Fabriquer l'exe

- **Sur Windows** : installez Python 3.10+ (python.org ou Microsoft Store),
  puis double-cliquez `build.bat` → `dist\SudokuAuto.exe` (les tests sont
  lancés par GitHub ; en local : `python -m pytest tests`).
- **Sur GitHub** : le workflow `.github/workflows/build.yml` fabrique l'exe à
  chaque push (onglet *Actions*) et l'attache à une *Release* pour chaque tag
  `v*` (ex. `git tag v1.1.1 && git push --tags`).
- **Sans exe** : `Lancer sans exe.bat` (Python requis).

## Développement

```
pip install -r requirements.txt pytest
python -m pytest tests          # ~8 min
python -m sudoku_auto           # lance l'interface
```

Les tests couvrent de vraies captures de Microsoft Sudoku (`tests/data/`) dans
chaque mode et thème, des grilles générées, et des parties complètes contre un
simulateur du jeu (`tests/simulator.py`) qui reproduit ses règles observées
(pavé, clics perdus, glace et ondes de choc, limite de coups).

**Traductions** : tous les textes sont dans `sudoku_auto/i18n.py`. Pour ajouter
une langue, copiez le bloc `"en"`, traduisez les valeurs (sans toucher aux
`{repères}`) et ajoutez-la à `LANGUAGES`.

## Avertissement

Projet indépendant, **non affilié à Microsoft, ni approuvé ou sponsorisé par
Microsoft**. « Microsoft Sudoku » et « Xbox » sont des marques de Microsoft
Corporation, citées uniquement pour indiquer avec quel jeu l'application est
compatible.

Licence MIT — voir [LICENSE](LICENSE).
