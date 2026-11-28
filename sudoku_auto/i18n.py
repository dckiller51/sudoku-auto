"""Translations of every message shown to the user.

To add a language: copy the "en" block, translate the values (keep the
{placeholders} unchanged), add it to STRINGS and to LANGUAGES. A key missing
from a language falls back to English.
"""

from __future__ import annotations

import json
import locale
import os
import platform

LANGUAGES = {"fr": "Français", "en": "English", "es": "Español", "de": "Deutsch"}

STRINGS = {
    # ------------------------------------------------------------------ English
    "en": {
        "title": "Sudoku Auto {v} — compatible with Microsoft Sudoku",
        "not_windows": "Automatic play only works on Windows. You can still solve an image.",
        "hint_edit": "Click a cell and type a digit to fix the reading\n"
                     "(0 or Delete to clear). Black: read   Blue: solution   ❄: ice",
        "btn_solve": "🔍  Read the game and show the solution",
        "btn_play_locked": "🔒  Play automatically…",
        "btn_play": "▶  Play automatically in Microsoft Sudoku",
        "btn_stop": "■  Stop (Esc)",
        "btn_open": "Open an image…",
        "btn_paste": "Paste an image",
        "advice": "Recommended use: show the solution and play yourself.",
        "settings": "Settings",
        "speed": "Speed:",
        "speed_careful": "Careful",
        "speed_normal": "Normal",
        "order": "Fill first:",
        "order_rows": "Rows",
        "order_cols": "Columns",
        "order_boxes": "Boxes",
        "ice_hint": "Ice Breaker: moves that break the most ice always come first.",
        "language": "Language:",
        "log_title": "Log",
        "ready": "Ready.",
        "kofi_text": "Free app. If you like it, you can buy me a coffee!",
        "kofi_btn": "☕  Support me on Ko-fi",
        "disclaimer": "Independent project, not affiliated with Microsoft. "
                      "“Microsoft Sudoku” is a trademark of Microsoft Corporation.",
        "thanks": "Thanks for using Sudoku Auto! The ☕ Ko-fi button lets you support the project if you wish.",
        # lock dialog
        "lock_title": "Before playing automatically",
        "lock_text": "Automatic play takes control of the mouse and keyboard to fill the grid "
                     "in Microsoft Sudoku.\n\n"
                     "• It is better to use Sudoku Auto only to show the solution, and to play yourself.\n"
                     "• Do not use automatic play for daily challenges, leaderboards, events or Xbox "
                     "achievements: it may be considered cheating and break Microsoft's terms of use.\n"
                     "• You use it at your own risk. The author accepts no liability, in particular "
                     "if your account is restricted.\n"
                     "• During the game, do not touch the mouse. Press Esc to stop.",
        "lock_check": "I have read and accept these conditions",
        "lock_ok": "Unlock",
        "lock_cancel": "Cancel",
        "unlocked": "Automatic play unlocked for this session.",
        # statuses
        "dupes": "Duplicate digits (in red): fix the reading.",
        "no_solution": "No solution: a digit was probably misread. Fix it.",
        "multi": "Solved, but several solutions are possible (missing digit?).",
        "solved": "Solved.",
        "read_solved": "Grid read and solved.",
        "kind_ice": "Ice Breaker",
        "kind_irregular": "irregular",
        "kind_classic": "classic",
        "how_pad": "compared with the game's pad",
        "how_font": "digit recognition",
        "grid_read": "{kind} grid read ({how}), {n} given cells{ice}.",
        "ice_part": ", {n} iced cells",
        "open_title": "Image of a Sudoku",
        "images": "Images",
        "all_files": "All files",
        "clipboard_err": "Cannot read the clipboard: {e}",
        "paste_title": "Paste",
        "paste_none": "No image in the clipboard.\nTip: Windows + Shift + S to capture a grid.",
        "img_bad": "Unreadable image.",
        "img_nogrid": "No Sudoku grid found in the image.",
        "win_only_title": "Windows only",
        "win_only": "This feature drives Microsoft Sudoku on Windows.",
        "game_missing_title": "Microsoft Sudoku not found",
        "game_missing": "Open Microsoft Sudoku and start a game, then try again.",
        "reading": "Reading the grid…",
        "capture_log": "Capture {w}×{h} px at {o}.",
        "no_grid_game": "No grid found in the game window. Capture saved for diagnosis: {path}",
        "unsolved": "Grid not solved: fix the reading and try again.",
        "doubtful": "Doubtful reading (several solutions possible): nothing is played. "
                    "Check the grid; capture saved: {path}",
        "no_pad": "The game's 1-9 pad was not found: nothing is played.",
        "read_only_done": "Grid read and solved (no move played).",
        "playing": "Game in progress… (Esc to stop)",
        "err_capture": "Capture of the error ({what}): {path}",
        "done_moves": "{msg} {n} move(s) played.",
        "covered": "Safety stop: {e}. Close or move the window in the way, then try again.",
        "crash": "Stopped: {e}",
        "save_failed": "(could not save)",
        # game
        "cell": "R{r}C{c}",
        "covered_click": "another window covers the game; no click sent",
        "covered_key": "the game is no longer the active window; no key sent",
        "error_found": "Error detected at {cell} ({got} instead of {want}) after the move {move}; stopping now.",
        "error_what": "{cell}: {got} instead of {want}",
        "stopped": "Stopped.",
        "grid_closed": "Grid closed: game over.",
        "grid_missing": "Grid not found.",
        "pad_missing_end": "1-9 pad not found (end screen?).",
        "cell_refuses": "Cell {cell} refuses the digit; safety stop.",
        "grid_complete": "Grid complete.",
        "grid_complete_end": "Grid complete: game over.",
        "pad_stuck": "A pad button stays pressed; safety stop.",
        "pad_release": "Pad button {d} is pressed: releasing it.",
        "cant_select": "Cannot select {cell}; safety stop.",
        "move_log": "Move {n}: {cell} = {d}{extra}",
        "ice_extra": " (hits {n} ice)",
        "active_extra": "  [active button read: {a}]",
        "pad_wont": "Pad button {d} does not activate; safety stop.",
        "max_moves": "Maximum number of moves reached.",
    },
    # ------------------------------------------------------------------ Français
    "fr": {
        "title": "Sudoku Auto {v} — compatible avec Microsoft Sudoku",
        "not_windows": "Le jeu automatique ne fonctionne que sous Windows. "
                       "Vous pouvez tout de même résoudre une image.",
        "hint_edit": "Cliquez une case puis tapez un chiffre pour corriger la lecture\n"
                     "(0 ou Suppr pour vider). Noir : lu   Bleu : solution   ❄ : glace",
        "btn_solve": "🔍  Lire le jeu et afficher la solution",
        "btn_play_locked": "🔒  Jouer automatiquement…",
        "btn_play": "▶  Jouer automatiquement dans Microsoft Sudoku",
        "btn_stop": "■  Arrêter (Échap)",
        "btn_open": "Ouvrir une image…",
        "btn_paste": "Coller une image",
        "advice": "Usage conseillé : afficher la solution et jouer vous-même.",
        "settings": "Réglages",
        "speed": "Vitesse :",
        "speed_careful": "Prudente",
        "speed_normal": "Normale",
        "order": "Remplir d'abord :",
        "order_rows": "Lignes",
        "order_cols": "Colonnes",
        "order_boxes": "Carrés",
        "ice_hint": "Brise-glace : les coups qui cassent le plus de glace passent toujours en premier.",
        "language": "Langue :",
        "log_title": "Journal",
        "ready": "Prêt.",
        "kofi_text": "Application gratuite. Si elle vous plaît, offrez-moi un café !",
        "kofi_btn": "☕  Me soutenir sur Ko-fi",
        "disclaimer": "Projet indépendant, non affilié à Microsoft. "
                      "« Microsoft Sudoku » est une marque de Microsoft Corporation.",
        "thanks": "Merci d'utiliser Sudoku Auto ! Le bouton ☕ Ko-fi permet de soutenir le projet, "
                  "si vous le souhaitez.",
        "lock_title": "Avant de jouer automatiquement",
        "lock_text": "Le jeu automatique prend le contrôle de la souris et du clavier pour remplir "
                     "la grille dans Microsoft Sudoku.\n\n"
                     "• Il est préférable d'utiliser Sudoku Auto uniquement pour afficher la solution, "
                     "et de jouer vous-même.\n"
                     "• N'utilisez pas le jeu automatique pour les défis quotidiens, les classements, "
                     "les événements ou les succès Xbox : cela peut être considéré comme de la triche "
                     "et enfreindre les conditions d'utilisation de Microsoft.\n"
                     "• Vous l'utilisez à vos propres risques. L'auteur décline toute responsabilité, "
                     "notamment en cas de restriction de votre compte.\n"
                     "• Pendant la partie, ne touchez pas la souris. Appuyez sur Échap pour arrêter.",
        "lock_check": "J'ai lu et j'accepte ces conditions",
        "lock_ok": "Déverrouiller",
        "lock_cancel": "Annuler",
        "unlocked": "Jeu automatique déverrouillé pour cette session.",
        "dupes": "Chiffres en double (en rouge) : corrigez la lecture.",
        "no_solution": "Pas de solution : un chiffre a sans doute été mal lu. Corrigez-le.",
        "multi": "Résolu, mais plusieurs solutions possibles (chiffre manquant ?).",
        "solved": "Résolu.",
        "read_solved": "Grille lue et résolue.",
        "kind_ice": "Brise-glace",
        "kind_irregular": "irrégulière",
        "kind_classic": "classique",
        "how_pad": "comparaison au pavé du jeu",
        "how_font": "lecture des chiffres",
        "grid_read": "Grille {kind} lue ({how}), {n} cases données{ice}.",
        "ice_part": ", {n} cases glacées",
        "open_title": "Image d'un Sudoku",
        "images": "Images",
        "all_files": "Tous les fichiers",
        "clipboard_err": "Presse-papiers illisible : {e}",
        "paste_title": "Coller",
        "paste_none": "Aucune image dans le presse-papiers.\n"
                      "Astuce : Windows + Maj + S pour capturer une grille.",
        "img_bad": "Image illisible.",
        "img_nogrid": "Aucune grille de Sudoku trouvée dans l'image.",
        "win_only_title": "Windows uniquement",
        "win_only": "Cette fonction pilote Microsoft Sudoku sous Windows.",
        "game_missing_title": "Microsoft Sudoku introuvable",
        "game_missing": "Ouvrez Microsoft Sudoku et lancez une partie, puis réessayez.",
        "reading": "Lecture de la grille…",
        "capture_log": "Capture {w}×{h} px à {o}.",
        "no_grid_game": "Aucune grille trouvée dans la fenêtre du jeu. "
                        "Capture enregistrée pour diagnostic : {path}",
        "unsolved": "Grille non résolue : corrigez la lecture puis relancez.",
        "doubtful": "Lecture douteuse (plusieurs solutions possibles) : rien n'est joué. "
                    "Vérifiez la grille ; capture enregistrée : {path}",
        "no_pad": "Pavé 1-9 du jeu introuvable : rien n'est joué.",
        "read_only_done": "Grille lue et résolue (aucun coup joué).",
        "playing": "Partie en cours… (Échap pour arrêter)",
        "err_capture": "Capture de l'erreur ({what}) : {path}",
        "done_moves": "{msg} {n} coup(s) joué(s).",
        "covered": "Arrêt par sécurité : {e}. Fermez ou déplacez la fenêtre gênante puis relancez.",
        "crash": "Arrêt : {e}",
        "save_failed": "(échec de l'enregistrement)",
        "cell": "L{r}C{c}",
        "covered_click": "une autre fenêtre recouvre le jeu ; aucun clic envoyé",
        "covered_key": "le jeu n'est plus la fenêtre active ; aucune touche envoyée",
        "error_found": "Erreur détectée en {cell} ({got} au lieu de {want}) après le coup {move} ; "
                       "arrêt immédiat.",
        "error_what": "{cell} : {got} au lieu de {want}",
        "stopped": "Arrêté.",
        "grid_closed": "Grille fermée : partie terminée.",
        "grid_missing": "Grille introuvable.",
        "pad_missing_end": "Pavé 1-9 introuvable (écran de fin ?).",
        "cell_refuses": "La case {cell} refuse le chiffre ; arrêt par sécurité.",
        "grid_complete": "Grille complète.",
        "grid_complete_end": "Grille complète : partie terminée.",
        "pad_stuck": "Un bouton du pavé reste enfoncé ; arrêt par sécurité.",
        "pad_release": "Bouton {d} du pavé enfoncé : je le relâche.",
        "cant_select": "Impossible de sélectionner {cell} ; arrêt par sécurité.",
        "move_log": "Coup {n} : {cell} = {d}{extra}",
        "ice_extra": " (touche {n} glace(s))",
        "active_extra": "  [bouton actif lu : {a}]",
        "pad_wont": "Le bouton {d} du pavé ne s'active pas ; arrêt par sécurité.",
        "max_moves": "Nombre maximal de coups atteint.",
    },
    # ------------------------------------------------------------------ Español
    "es": {
        "title": "Sudoku Auto {v} — compatible con Microsoft Sudoku",
        "not_windows": "El juego automático solo funciona en Windows. Aun así puede resolver una imagen.",
        "hint_edit": "Haga clic en una casilla y escriba un número para corregir la lectura\n"
                     "(0 o Supr para borrar). Negro: leído   Azul: solución   ❄: hielo",
        "btn_solve": "🔍  Leer el juego y mostrar la solución",
        "btn_play_locked": "🔒  Jugar automáticamente…",
        "btn_play": "▶  Jugar automáticamente en Microsoft Sudoku",
        "btn_stop": "■  Detener (Esc)",
        "btn_open": "Abrir una imagen…",
        "btn_paste": "Pegar una imagen",
        "advice": "Uso recomendado: mostrar la solución y jugar usted mismo.",
        "settings": "Ajustes",
        "speed": "Velocidad:",
        "speed_careful": "Prudente",
        "speed_normal": "Normal",
        "order": "Rellenar primero:",
        "order_rows": "Filas",
        "order_cols": "Columnas",
        "order_boxes": "Cuadros",
        "ice_hint": "Rompehielos: las jugadas que rompen más hielo van siempre primero.",
        "language": "Idioma:",
        "log_title": "Registro",
        "ready": "Listo.",
        "kofi_text": "Aplicación gratuita. Si le gusta, ¡invíteme a un café!",
        "kofi_btn": "☕  Apóyame en Ko-fi",
        "disclaimer": "Proyecto independiente, no afiliado a Microsoft. "
                      "«Microsoft Sudoku» es una marca de Microsoft Corporation.",
        "thanks": "¡Gracias por usar Sudoku Auto! El botón ☕ Ko-fi permite apoyar el proyecto si lo desea.",
        "lock_title": "Antes de jugar automáticamente",
        "lock_text": "El juego automático toma el control del ratón y del teclado para rellenar "
                     "la cuadrícula en Microsoft Sudoku.\n\n"
                     "• Es preferible usar Sudoku Auto solo para mostrar la solución y jugar usted mismo.\n"
                     "• No use el juego automático en los desafíos diarios, clasificaciones, eventos ni "
                     "logros de Xbox: puede considerarse trampa e incumplir las condiciones de uso de "
                     "Microsoft.\n"
                     "• Lo usa bajo su propia responsabilidad. El autor no acepta ninguna "
                     "responsabilidad, en particular si su cuenta es restringida.\n"
                     "• Durante la partida no toque el ratón. Pulse Esc para detener.",
        "lock_check": "He leído y acepto estas condiciones",
        "lock_ok": "Desbloquear",
        "lock_cancel": "Cancelar",
        "unlocked": "Juego automático desbloqueado para esta sesión.",
        "dupes": "Números repetidos (en rojo): corrija la lectura.",
        "no_solution": "Sin solución: probablemente un número se leyó mal. Corríjalo.",
        "multi": "Resuelto, pero hay varias soluciones posibles (¿falta un número?).",
        "solved": "Resuelto.",
        "read_solved": "Cuadrícula leída y resuelta.",
        "kind_ice": "Rompehielos",
        "kind_irregular": "irregular",
        "kind_classic": "clásica",
        "how_pad": "comparación con el teclado del juego",
        "how_font": "lectura de los números",
        "grid_read": "Cuadrícula {kind} leída ({how}), {n} casillas dadas{ice}.",
        "ice_part": ", {n} casillas heladas",
        "open_title": "Imagen de un Sudoku",
        "images": "Imágenes",
        "all_files": "Todos los archivos",
        "clipboard_err": "No se puede leer el portapapeles: {e}",
        "paste_title": "Pegar",
        "paste_none": "No hay ninguna imagen en el portapapeles.\n"
                      "Consejo: Windows + Mayús + S para capturar una cuadrícula.",
        "img_bad": "Imagen ilegible.",
        "img_nogrid": "No se encontró ninguna cuadrícula de Sudoku en la imagen.",
        "win_only_title": "Solo Windows",
        "win_only": "Esta función controla Microsoft Sudoku en Windows.",
        "game_missing_title": "Microsoft Sudoku no encontrado",
        "game_missing": "Abra Microsoft Sudoku, empiece una partida y vuelva a intentarlo.",
        "reading": "Leyendo la cuadrícula…",
        "capture_log": "Captura {w}×{h} px en {o}.",
        "no_grid_game": "No se encontró ninguna cuadrícula en la ventana del juego. "
                        "Captura guardada para diagnóstico: {path}",
        "unsolved": "Cuadrícula sin resolver: corrija la lectura y vuelva a intentarlo.",
        "doubtful": "Lectura dudosa (varias soluciones posibles): no se juega nada. "
                    "Revise la cuadrícula; captura guardada: {path}",
        "no_pad": "No se encontró el teclado 1-9 del juego: no se juega nada.",
        "read_only_done": "Cuadrícula leída y resuelta (ninguna jugada).",
        "playing": "Partida en curso… (Esc para detener)",
        "err_capture": "Captura del error ({what}): {path}",
        "done_moves": "{msg} {n} jugada(s).",
        "covered": "Parada de seguridad: {e}. Cierre o mueva la ventana que molesta y vuelva a intentarlo.",
        "crash": "Detenido: {e}",
        "save_failed": "(no se pudo guardar)",
        "cell": "F{r}C{c}",
        "covered_click": "otra ventana cubre el juego; no se envió ningún clic",
        "covered_key": "el juego ya no es la ventana activa; no se envió ninguna tecla",
        "error_found": "Error detectado en {cell} ({got} en lugar de {want}) tras la jugada {move}; "
                       "parada inmediata.",
        "error_what": "{cell}: {got} en lugar de {want}",
        "stopped": "Detenido.",
        "grid_closed": "Cuadrícula cerrada: partida terminada.",
        "grid_missing": "Cuadrícula no encontrada.",
        "pad_missing_end": "Teclado 1-9 no encontrado (¿pantalla final?).",
        "cell_refuses": "La casilla {cell} rechaza el número; parada de seguridad.",
        "grid_complete": "Cuadrícula completa.",
        "grid_complete_end": "Cuadrícula completa: partida terminada.",
        "pad_stuck": "Un botón del teclado sigue pulsado; parada de seguridad.",
        "pad_release": "El botón {d} del teclado está pulsado: lo suelto.",
        "cant_select": "No se puede seleccionar {cell}; parada de seguridad.",
        "move_log": "Jugada {n}: {cell} = {d}{extra}",
        "ice_extra": " (toca {n} hielo(s))",
        "active_extra": "  [botón activo leído: {a}]",
        "pad_wont": "El botón {d} del teclado no se activa; parada de seguridad.",
        "max_moves": "Número máximo de jugadas alcanzado.",
    },
    # ------------------------------------------------------------------ Deutsch
    "de": {
        "title": "Sudoku Auto {v} — kompatibel mit Microsoft Sudoku",
        "not_windows": "Das automatische Spielen funktioniert nur unter Windows. "
                       "Sie können trotzdem ein Bild lösen.",
        "hint_edit": "Klicken Sie auf ein Feld und tippen Sie eine Ziffer, um die Erkennung zu korrigieren\n"
                     "(0 oder Entf zum Leeren). Schwarz: erkannt   Blau: Lösung   ❄: Eis",
        "btn_solve": "🔍  Spiel lesen und Lösung anzeigen",
        "btn_play_locked": "🔒  Automatisch spielen…",
        "btn_play": "▶  Automatisch in Microsoft Sudoku spielen",
        "btn_stop": "■  Stopp (Esc)",
        "btn_open": "Bild öffnen…",
        "btn_paste": "Bild einfügen",
        "advice": "Empfohlen: Lösung anzeigen und selbst spielen.",
        "settings": "Einstellungen",
        "speed": "Tempo:",
        "speed_careful": "Vorsichtig",
        "speed_normal": "Normal",
        "order": "Zuerst füllen:",
        "order_rows": "Zeilen",
        "order_cols": "Spalten",
        "order_boxes": "Blöcke",
        "ice_hint": "Eisbrecher: Züge, die am meisten Eis brechen, kommen immer zuerst.",
        "language": "Sprache:",
        "log_title": "Protokoll",
        "ready": "Bereit.",
        "kofi_text": "Kostenlose App. Wenn sie Ihnen gefällt, spendieren Sie mir einen Kaffee!",
        "kofi_btn": "☕  Unterstütze mich auf Ko-fi",
        "disclaimer": "Unabhängiges Projekt, nicht mit Microsoft verbunden. "
                      "„Microsoft Sudoku“ ist eine Marke der Microsoft Corporation.",
        "thanks": "Danke, dass Sie Sudoku Auto nutzen! Mit dem ☕ Ko-fi-Knopf können Sie das Projekt "
                  "unterstützen, wenn Sie möchten.",
        "lock_title": "Vor dem automatischen Spielen",
        "lock_text": "Das automatische Spielen übernimmt Maus und Tastatur, um das Gitter in "
                     "Microsoft Sudoku auszufüllen.\n\n"
                     "• Es ist besser, Sudoku Auto nur zum Anzeigen der Lösung zu nutzen und selbst "
                     "zu spielen.\n"
                     "• Nutzen Sie das automatische Spielen nicht für tägliche Herausforderungen, "
                     "Bestenlisten, Events oder Xbox-Erfolge: Das kann als Schummeln gelten und gegen "
                     "die Nutzungsbedingungen von Microsoft verstoßen.\n"
                     "• Die Nutzung erfolgt auf eigenes Risiko. Der Autor übernimmt keine Haftung, "
                     "insbesondere wenn Ihr Konto eingeschränkt wird.\n"
                     "• Berühren Sie während des Spiels die Maus nicht. Drücken Sie Esc zum Stoppen.",
        "lock_check": "Ich habe diese Bedingungen gelesen und akzeptiere sie",
        "lock_ok": "Entsperren",
        "lock_cancel": "Abbrechen",
        "unlocked": "Automatisches Spielen für diese Sitzung entsperrt.",
        "dupes": "Doppelte Ziffern (rot): Erkennung korrigieren.",
        "no_solution": "Keine Lösung: Eine Ziffer wurde wohl falsch erkannt. Bitte korrigieren.",
        "multi": "Gelöst, aber mehrere Lösungen möglich (fehlende Ziffer?).",
        "solved": "Gelöst.",
        "read_solved": "Gitter gelesen und gelöst.",
        "kind_ice": "Eisbrecher",
        "kind_irregular": "unregelmäßiges",
        "kind_classic": "klassisches",
        "how_pad": "Vergleich mit dem Ziffernfeld des Spiels",
        "how_font": "Ziffernerkennung",
        "grid_read": "{kind} Gitter gelesen ({how}), {n} vorgegebene Felder{ice}.",
        "ice_part": ", {n} vereiste Felder",
        "open_title": "Bild eines Sudokus",
        "images": "Bilder",
        "all_files": "Alle Dateien",
        "clipboard_err": "Zwischenablage nicht lesbar: {e}",
        "paste_title": "Einfügen",
        "paste_none": "Kein Bild in der Zwischenablage.\n"
                      "Tipp: Windows + Umschalt + S, um ein Gitter aufzunehmen.",
        "img_bad": "Bild nicht lesbar.",
        "img_nogrid": "Kein Sudoku-Gitter im Bild gefunden.",
        "win_only_title": "Nur Windows",
        "win_only": "Diese Funktion steuert Microsoft Sudoku unter Windows.",
        "game_missing_title": "Microsoft Sudoku nicht gefunden",
        "game_missing": "Öffnen Sie Microsoft Sudoku, starten Sie ein Spiel und versuchen Sie es erneut.",
        "reading": "Gitter wird gelesen…",
        "capture_log": "Aufnahme {w}×{h} px bei {o}.",
        "no_grid_game": "Kein Gitter im Spielfenster gefunden. Aufnahme zur Diagnose gespeichert: {path}",
        "unsolved": "Gitter nicht gelöst: Erkennung korrigieren und erneut versuchen.",
        "doubtful": "Unsichere Erkennung (mehrere Lösungen möglich): Es wird nichts gespielt. "
                    "Gitter prüfen; Aufnahme gespeichert: {path}",
        "no_pad": "Ziffernfeld 1-9 des Spiels nicht gefunden: Es wird nichts gespielt.",
        "read_only_done": "Gitter gelesen und gelöst (kein Zug gespielt).",
        "playing": "Spiel läuft… (Esc zum Stoppen)",
        "err_capture": "Aufnahme des Fehlers ({what}): {path}",
        "done_moves": "{msg} {n} Zug/Züge gespielt.",
        "covered": "Sicherheitsstopp: {e}. Störendes Fenster schließen oder verschieben und erneut versuchen.",
        "crash": "Gestoppt: {e}",
        "save_failed": "(Speichern fehlgeschlagen)",
        "cell": "Z{r}S{c}",
        "covered_click": "ein anderes Fenster verdeckt das Spiel; kein Klick gesendet",
        "covered_key": "das Spiel ist nicht mehr das aktive Fenster; keine Taste gesendet",
        "error_found": "Fehler in {cell} ({got} statt {want}) nach dem Zug {move}; sofortiger Stopp.",
        "error_what": "{cell}: {got} statt {want}",
        "stopped": "Gestoppt.",
        "grid_closed": "Gitter geschlossen: Spiel beendet.",
        "grid_missing": "Gitter nicht gefunden.",
        "pad_missing_end": "Ziffernfeld 1-9 nicht gefunden (Endbildschirm?).",
        "cell_refuses": "Feld {cell} nimmt die Ziffer nicht an; Sicherheitsstopp.",
        "grid_complete": "Gitter vollständig.",
        "grid_complete_end": "Gitter vollständig: Spiel beendet.",
        "pad_stuck": "Ein Knopf des Ziffernfelds bleibt gedrückt; Sicherheitsstopp.",
        "pad_release": "Knopf {d} des Ziffernfelds ist gedrückt: ich löse ihn.",
        "cant_select": "{cell} lässt sich nicht auswählen; Sicherheitsstopp.",
        "move_log": "Zug {n}: {cell} = {d}{extra}",
        "ice_extra": " (trifft {n} Eis)",
        "active_extra": "  [aktiver Knopf erkannt: {a}]",
        "pad_wont": "Knopf {d} des Ziffernfelds lässt sich nicht aktivieren; Sicherheitsstopp.",
        "max_moves": "Maximale Zahl an Zügen erreicht.",
    },
}

_current = "en"


def t(key: str, **kw) -> str:
    """The message `key` in the current language (English if missing)."""
    text = STRINGS.get(_current, {}).get(key) or STRINGS["en"].get(key, key)
    return text.format(**kw) if kw else text


def cell_name(r: int, c: int) -> str:
    """Cell (row, col), 0-based, in the current language: R1C1, L1C1…"""
    return t("cell", r=r + 1, c=c + 1)


def get_language() -> str:
    return _current


def set_language(code: str) -> None:
    global _current
    _current = code if code in STRINGS else "en"


def detect_language() -> str:
    """The language of the Windows interface (or of the system locale)."""
    code = None
    if platform.system() == "Windows":
        try:
            import ctypes
            code = locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage())
        except Exception:
            code = None
    if not code:
        code = os.environ.get("LANG") or (locale.getlocale()[0] or "")
    code = (code or "").split("_")[0].split(".")[0].lower()
    return code if code in STRINGS else "en"


# ------------------------------------------------------------- settings file

def settings_path() -> str:
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "SudokuAuto", "settings.json")


def load_settings() -> dict:
    try:
        with open(settings_path(), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_settings(data: dict) -> None:
    try:
        path = settings_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
