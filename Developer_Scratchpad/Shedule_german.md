<!-- AI helped creating the file -->
<!-- Author: Johannes Kalliauer, Copilot -->
<!-- Created: 2026-11-22 -->
<!-- Last Changes:
YYYY-MM-DD HH:mm CET: Author: Changes
2026-11-22 19:55 CET: Copilot: Converted the ODT notes to Markdown without content edits
2026-11-22 19:58 CET: Copilot: Added current implementation status
2026-12-25 07:50 CET: Claude Opus 5.6: Writes Ⅱ as one character
2026-12-27 10:35 CET: Claude Opus 5.6: Beschreibt den Stand vom 2026-12-27 und kennzeichnet, was erledigt ist
2026-12-27 11:20 CET: Claude Opus 5.6: Absturz-Wiederherstellung, Zoom Fenster und Taschenrechner sind erledigt
2026-12-27 11:20 CET: Claude Opus 5.6: Verschiebt erledigte Ziele zum aktuellen Stand
2026-12-27 14:50 CET: Claude Opus 5.6: Abaqus-Dateien lassen sich exportieren und importieren
-->

# Ziel von „MyFEM“:

## Aktueller Stand (2026-12-27)

- MyFEM ist eine einfache GUI für ebene Rahmen, Balken und Fachwerke; räumliche Rahmen gehen auch. Knoten und Stäbe zeichnet man mit der Maus, auch als Stabzug. Ohne Material und Querschnitt nimmt MyFEM für alle Stäbe die gleichen an, wie in der ursprünglichen RatzFatz-Idee.
- Das `.mfs`-Skript ist das Modell; daraus entsteht JSON. **Calculate** speichert `.mfs`, `.json`, `.py` und `.out`. Nach einem Absturz bietet der nächste Start an, ungespeicherte Änderungen wiederherzustellen. YAML gibt es nicht.
- Solver: PyNite (Standard), der eigene analytische Solver und IQ 100 über eine Erweiterung.
- Berechnung: Theorie I., Ⅱ. und III. Ordnung, Knicken, Eigenfrequenzen, Fließgelenke, Einflusslinien, Imperfektionen, Bauzustände, Umhüllende, Wanderlasten und Kombinationen nach EN 1990.
- Austausch mit SOFiSTiK, ConDim, INCA2, RuckZuck (nur Knoten und Stäbe), IQ 100, STIFF und Abaqus (auch Import). Knoten und Stäbe lassen sich aus CSV- und Textdateien einlesen. Bemessung nach EC2 bis EC5 nur über Erweiterungen.
- Einheiten in Dateien sind SI (m, N, Pa, rad); die Ergebnisse stehen in kN, kNm und mm.

### Erledigte Ziele

Ursprünglich „Nice-to-have but out-of-scope“:

1. [x] Eigener Solver
1. [x] IQ100 als analystischen Solver (nicht numerisch) implementieren [Inputdaten übergeben, solver laufen lassen, Ergebnisse betrachten]
1. [x] Dateikonvertierung von Program X in Program Y (von opensouce-textbasierten), seperates Programm: abgeschlossen mit den vorhandenen Formaten, mehr ist nicht sinnvoll umsetzbar
1. [x] Abaqus-Dateien (`.inp`) exportieren und importieren: Stäbe, Fachwerke und Federn in SI-Einheiten, mit Abaqus Learning Edition 2025 verglichen

Ursprünglich „weitere Schritte mit Status ‚stalled‘“ (eigener Solver und IQ100 stehen schon oben):

1. [x] GUI: Wenn das System instabil ist und min 1 Auflager im System ist, sieht man die kinematatische Kette.
1. [x] Präprozessor: Exzentrizitäten
1. [x] Präprozessor: Man kann Rückgängig gemachte Optionen nicht mit ausgeben, so dass die fertige Struktur ohne nachträgliche Bearbeitungen gleich richtig erzeugt wird
1. [x] Stabsysteme in 3D in MyFEM implementieren

### Noch offen

- Wählbare Einheiten; nur für Winkel gibt es sie
- Icons für Theorie I./Ⅱ. Ordnung, Gelenke und einzelne Lastarten (derzeit in Menüs und Dialogen)
- Wählbare Anordnung der GUI wie in RuckZuck, SOFiSTiK oder RFEM (nur `model RuckZuck` und `model IQ100` übernehmen Vorzeichen)
- Einlesen von SOFiSTiK TEDDY und BIM (`.ifc`)
- Bericht als `.odt`, Querschnittsberechnung als `.ods`
- Flächen- und Volumenelemente
- Optimierung des Querschnitts, Parallelisierung des Solvers

Die folgenden Abschnitte sind die ursprüngliche Planung. **[x]** ist erledigt, **[~]** teilweise.

## Ursprüngliche Idee

1. [x] Ein einfaches Programm „RatzFatz“ mit GUI bei dem man eine Last eintippt, ein Momentenlinie bekommt, ohne dass man ein Querschnitt/Material definiert (EA=∞,GA=∞,EI=const). Zum schnellen Plausibiliseren, ob die Großenordnung von Berechnungsergebnissen passt.
1. [x] Abspeichern der Eingaben in \*.dat, dass man in Sofistik-Teddy damit weiterarbeiten kann.

## Ziele: Nice-to-have but out-of-scope

1. [~] Wählbare GUI, sodass jemand der RuckZuck, Sofistik, RFEM oder Abaqus sich zurechtfindet (Urheberrechte beachten), analog zu LibreOffice/Intellicad, die GUI soll die Namen „RatzFatz“ (sehr schnell), „Sofifem“ (sofia grichisch für Weisheit) und „QFEM“ (Quick-FEM) und „Rechenschieber“ (Deutsch für calculating aid) und soll als solche auch separat Downloadbar sein [wobei man die anderen nachladen kann]. Es geht hier nicht um implementierte Features, sondern nur die Anordnung der Buttons, so wie Libre-office mehrere Themes [Ribbons vs no-Ribbons] hat.
1. Einlesen von Sofistik-Teddy-Daten
1. Join ArcCraft (https://github.com/storytold https://getartcraft.com/) as FEM-Craft
1. [~] Implementierung von Inca2 und ConDim
1. Einlesen von BIM.ifc-Modellen
1. Modellvereinfachungen
1. Erstellen eines Berichtes als bearbeitbares Office-Writer.odt
1. Parallelisierung des Solvers
1. [~] Bemessungsmodule
1. Optimierung des Querschnittes (wie mit OptiSLang)

## Schritte für MyFEM

1. [x] Lizenzen und Urheberrechte berücksichtigen
   1. GPLv3 wenn möglich
   1. externe Icons unter CC-BY-SA 4.0 oder CC-BY-SA 3.0 oder MIT
   1. eigene Icons wenn möglich Doppellizenz GPLv3 & CC-BY-SA 4.0
   1. solver PyNite unter MIT
1. basic GUI für PyNite für 2D-Stabwerke
   1. Einheiten: m,kN
   1. [x] Präprozessor: Punkte, Auflager, Stäbe(ein konstanter linear elastischer Rechtecks-Querschnitt für alle), Gelenke
   1. [x] Präprozessor: Punktlast, Stabeinzellast, Trapezlast für Stababschnitte (nur orthogonal oder parallel zur Stabachse) 
   1. [x] Präprozessor: Löschen/Bearbeiten von Eingaben
   1. [x] Präprozessor: Neue Datei, öffnen
   1. [x] PyNite-File schreiben und starten und Ergebnisse auslesen
   1. [x] Postprozessor: Biegemoment, Querkraft, Normalkraft, Durchbiegung, Auflagerkräfte
   1. Progamm testen
   1. [~] Einheiten Nutzer wählt zwischen:
      1. Einheitliches Einheitensystem Nutzerdefiniert wie in Abaqus
      1. beliebiges Einheitensystem das in Meter[m], bzw. [kg/s²] umgerechnet wird.
         1. Längen: mm,cm,m,km,in,ft,yd oder nl für Nutzerdefinierte Länge inkl. Umrechnung in m
         1. Kraft: N,kN oder nf für nutzerdefinierte Force inkl. Umrechnung in m
   1. [x] Präprozessor: Eigengewicht, Stablasten (in globale Richtung, bezogen auf stablänge [Eigengewicht] vs orthongale Länge[Schnee]), Temperatur [Dehnungen/Stauchungen und Krümmungen], Auflagerverschiebung/drehung
   1. [x] Präprozessor: Querschnitte: Rechteck, Rund, selbst definiert
   1. [~] Icons
      1. Neue Datei, Öffnen, Rückgängig, Widerherstellen, Rechner [z.B.Qualculate!],Theorie I oder Theorie Ⅱ Ordnung, Normalkraft anzeigen,Querkraft anzeigen,Moment anzeigen,Durchbiegung anzeigen,Auflagerkräfte anzeigen, Maus (aktuelle Auswahl beenden), Punkt erstellen, Stab zwischen bestehenden Punkten erstellen, Stab mit neuen Punkten erstellen, Momentengelenk an Knoten [alle Stäbe gelenkig], Momentengelenk an Stabende [nur der Stab hat ein Momentengelenk], Einzelkraft, Stabeinzellast, orthongale trapezlast, Last mit globalen Komponenten bezogen auf Stabachse, Trapezlast in globalen Komponenten bezogen auf ortogonal-länge, temperatur, Auflagerverschiebung, Pan, Zoom+-, Zoom Fenster, Zoom all
      1. Quellen: (hierarchisch geordnet)
         1. CC-BY-SA 4.0 https://commons.wikimedia.org/wiki/File:RFEM-6-Scaled-Sums-Envelope.png
         1. CC-BY-SA 3.0 https://commons.wikimedia.org/wiki/File:Screenshot_von_RFEM.png
         1. MIT  
            https://github.com/febiosoftware/FEBio
         1. neue svgs erstellen und als png einbinden (unter Doppellizenz CC-BY-SA 4.0 und GPLv3)
   1. [x] Menüleiste:
      1. Datei: Öffnen, Speichern
      1. Optionen: Optionen
      1. ?: Lizenzinformationen
   1. [x] Präprozessor: Modellbefehle werden in einem `.mfs`-Skript gesammelt, gespeichert und wieder eingelesen. Im Fall eines Absturzes ist der letzte ausgeführte Befehl mitgeschrieben und gespeichert.

## weitere Schritte mit Status „stalled“

1. weitere GUI für PyNite für 2D-Stabwerke
   1. Präprozessor: Man kann optional auch Zoomeinstellungen mitprotokollieren, also man sieht wenn man einen Knoten hin und hinauszoomt
1. nachvollziehbare Querschnittsberechnung (in Tabellenkalkulation.ods, die von MyFEM geschrieben werden kann)
1. Flächensysteme in MyFEM implementieren
1. [~] Funktionen von ConDIM und Inka implementieren
1. Volums-elemente in MyFEM implementieren
1. [~] eingeschränkte Kompatibilät mit anderen GUIs/Solvern

# Iconleiste

Zweizeilige Icon-Leiste.
1 Zeile: Präpozessor
  a. [x] neue Datei (*.mfs und *.json)
  b. [x] öffnen (*.mfs)
  c. [x] speichern (*.mfs und *.json)
  d [x] Markiertes Element löschen (mitdokumentieren in *.mfs)
  e. [x] Rückgänig (mitdokumentieren in *.mfs)
  f. [x] Wiederherstellen
  g [x] Rechner starten (wenn installiert in dieser Reihenfolge: "Qalculate!" "gnome-calculator" "KCalc" "galculator" "xfe4-calc" "calc.exe", wenn keiner dann ausgegraut)
  h [~] Theorie I-Ordnung (vorausgewählt bei Neuer Datei)
  i [~] Theorie Ⅱ-Ordnung
  j [x] Material & Querschnitt
  k [x] Mauszeiger zum anklicken (vorausgewählt beim öffnen/erstellen einer Datei)
  l. [x] neuer Knoten erstellen
  m. [x] Auflagerbedigungen an Knoten
  n [x] Stab zwischen bestehenden Knoten
  o. [x] Stab samt Anfangs- und End-Knoten erstellen
  p [~] Knoten zu einem Vollgelenk (Biegemoment) machen
  q [~] Stabende mit einem Gelenk (Biegemoment) ergänzen [nur sinnvoll ab 3 Stäbe die an dem Knoten anschließen]
  r. [x] Einzellast an Knoten
  s [x] Einzellast an Stab
  t. [x] Trapezlast orthongal zum Stab
  u [x] Zoom +/-
  v [x] Zoom Fenster
  w [x] Zoom Grenzen und Zentrieren
  x. [x] Berechnen (*.mfs => *.json => *.py => Pynite => *.out)
2. Zeile Postprocessor
  A [x] Normalkraft anzeigen
  B [x] Querkraft anzeigen
  C [x] Biegemoment anzeigen
  D [x] Durchbiegung anzeigen
