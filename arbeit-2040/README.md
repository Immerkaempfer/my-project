# Arbeit 4.0 – „Human in the Loop“ (Zukunftsszene 2040)

Beitrag zur Aufgabe **4-2 „Arbeit 4.0. Blicken Sie in das Jahr 2040: Entwickeln Sie eine Zukunftsszene,
aus der hervorgeht, wie sich das Arbeitsleben verändert haben wird!“**

![Human in the Loop](Arbeit2040_HumanInTheLoop.jpg)

## Die Szene

Ein riesiges Großraumbüro im Jahr 2040. Hunderte Arbeitsplätze stehen in endlosen Reihen – alle verlassen.
Die Bildschirme sind schwarz, nur die orangen Standby-Lämpchen glimmen noch. Durch die hohen Fenster fällt
warmes Abendlicht in die staubige Halle.

In der Mitte sitzt **der letzte menschliche Mitarbeiter**. Er trägt ein Neuro-Headset und macht ganz
normale Büroarbeit – doch was auf seinen Bildschirmen steht, erzählt die Geschichte:

- **Links eine Tabelle „Personalplanung_2040“:** Standort für Standort, Abteilung für Abteilung –
  Stellen 2030: 54, 259, 184 … Stellen 2040: 0, 1, 0 … Veränderung: −100 %. Status: *automatisiert*.
- **Rechts sein E-Mail-Postfach:** „Kantine bleibt ab 01.12. geschlossen“ – adressiert an „Alle
  Mitarbeitenden“, obwohl nur noch einer da ist. Darunter: „Standort Süd: Umstellung abgeschlossen“,
  „Ihre Schicht wurde verlängert“, „Zugänge deaktiviert (412 Konten)“, „Abgesagt: Weihnachtsfeier 2040“
  und die Abschiedsmail einer Kollegin: „Mein letzter Tag“.

Vor ihm schwebt die **KI** als leuchtender Ring mit glühendem Kern, dahinter eine Wand aus Servern mit
tausenden Status-LEDs – dort wird die eigentliche Arbeit gemacht. Anzeigen an der Wand:
**„Automatisierungsgrad 99,98 %“** und **„Menschliche Mitarbeiter: 1“**.

## Aussage

Arbeit 4.0 heißt in dieser Zukunft nicht, dass Menschen gar nicht mehr gebraucht werden – sondern dass
nur noch ein einziger übrig ist. „Human in the Loop“ ist eigentlich ein Sicherheitsprinzip: Ein Mensch soll
die Entscheidungen der KI kontrollieren. Hier ist davon nur eine Fassade übrig. Der letzte Mitarbeiter
verwaltet in einer ganz gewöhnlichen Tabelle die Abschaffung aller anderen Arbeitsplätze – während die KI
und die Server die eigentliche Arbeit erledigen.

Die Szene ist bewusst **schön** gestaltet (Licht, Ruhe, Ordnung) und gerade dadurch beklemmend: Nichts ist
kaputt, niemand protestiert. Die Dystopie ist sauber, effizient und leise.

## Details zum Entdecken

- Hunderte leere Arbeitsplätze, einige Stühle noch verrückt, als wären die Menschen gerade erst gegangen
- Standby-LEDs an allen Monitoren
- Überwachungskameras mit roten LEDs an jeder Stütze
- Die Leitlinien im Boden führen vom Menschen direkt zur KI
- Die Bildschirme: eine normale Tabelle und ein normales Postfach – das Unheimliche steckt im Inhalt
- Die halb vertrocknete Pflanze – das einzige andere Lebewesen im Raum – und die Kaffeetasse
- Das Neuro-Headset: Der Mensch ist buchstäblich „angeschlossen“

## Technik

Komplett prozedural in **Blender 5.3** per Python aufgebaut und mit **Cycles** (physikalisch korrektes
Path-Tracing, volumetrischer Dunst, Tiefenschärfe) gerendert.

| Datei | Inhalt |
|---|---|
| `Arbeit2040_HumanInTheLoop.png / .jpg` | finales Bild (3840 × 2160) |
| `Arbeit2040_HumanInTheLoop.blend` | Blender-Szene (Texturen eingebettet) – zum Ansehen/Ändern in Blender 5.x |
| `build_scene.py` | baut die gesamte Szene auf und rendert sie |
| `make_textures.py` | erzeugt die Bildschirminhalte (Tabelle, Postfach), Serverwand und Schilder |
| `update_blend.py` | ergänzt eine bestehende .blend um Button, EU-Anzeige und Nahaufnahme-Kamera |
| `post.py` | Farbkorrektur, Vignette, Filmkorn |

Neu rendern:

```bash
pip install bpy==5.3.0 pillow numpy
python make_textures.py
python build_scene.py --res 3840 2160 --samples 160 --out render.png --blend szene.blend
python post.py render.png Arbeit2040_HumanInTheLoop.png --jpg Arbeit2040_HumanInTheLoop.jpg
```

Weitere Kameras: `--cam wide` (Totale der Halle), `--cam person` (Nahaufnahme des Arbeitsplatzes).

### Aktueller Stand der Szene

`Arbeit2040_HumanInTheLoop.blend` ist die **selbst überarbeitete Fassung** (u. a. KI als leuchtende Kugel
ohne Ring). Darauf wurde `update_blend.py` angewendet:

- linker Monitor: Hinweisleiste „KI-Vorschläge: 28 Stellenänderungen warten auf Ihre Freigabe“ mit
  Button **„Alle genehmigen“** und Mauszeiger
- EU-Anzeige an der Serverwand: Europaflagge + „KI-Verordnung (EU) · Art. 14 – KONFORM“
- neue Kamera `Kamera_Bildschirme`: Nahaufnahme über die linke Schulter, in der Tabelle und Postfach lesbar sind

```bash
python make_textures.py
python update_blend.py alte_szene.blend neue_szene.blend
```

`build_scene.py` erzeugt weiterhin die ursprüngliche Fassung mit Ring.
