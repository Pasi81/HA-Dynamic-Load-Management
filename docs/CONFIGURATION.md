# Konfiguration

Die Einrichtung erfolgt im mehrstufigen Home-Assistant-Einrichtungsmanager; JSON muss nicht eingegeben werden. Bereits gespeicherte Topologien werden zum Bearbeiten übernommen. Im Hauptmenü können Controller-Einstellungen, Verteilungen und Ladestationen unabhängig voneinander hinzugefügt oder bearbeitet und anschließend gemeinsam gespeichert werden. Über **Konfigurieren** in den Integrationseinstellungen kann der Manager jederzeit wieder geöffnet werden. Änderungen werden erst nach „Einrichtung speichern“ übernommen und danach neu geladen.

Zuerst werden die Controller-Einstellungen (Sicherheitsreserve, Aktualisierungsintervall und maximales Sensordatenalter) festgelegt. Eine Verteilung enthält eine eindeutige ID, eine optionale übergeordnete Verteilung, Stromgrenzen für L1–L3 und je einen Stromsensor. Ladestationen werden einer Verteilung zugeordnet; der Assistent fragt Phasen, Priorität, Mindest- und Maximalstrom sowie Ausgabemodus ab. Anschließend werden abhängig von den ausgewählten Phasen die Stromsensoren und die `number`-/`switch`-Ausgänge ausgewählt. Entitätsauswahlen sind auf die passende Home-Assistant-Domäne begrenzt. IDs sind nach dem Erstellen stabil, damit Entitäts-IDs nicht durch Umbenennen verwaisen.

Die folgende Topologie zeigt das gespeicherte Datenmodell als Referenz. Sie muss nicht in Home Assistant eingegeben werden:

```json
{
  "margin": 1,
  "interval": 5,
  "max_age": 20,
  "nodes": [
    {
      "id": "haus",
      "parent": null,
      "limits": {"l1": 35, "l2": 35, "l3": 35},
      "sensors": {"l1": "sensor.haus_l1", "l2": "sensor.haus_l2", "l3": "sensor.haus_l3"}
    }
  ],
  "chargers": [
    {
      "id": "wb1",
      "node": "haus",
      "phases": ["l1", "l2", "l3"],
      "priority": 1,
      "min_amp": 6,
      "max_amp": 16,
      "sensors": {"l1": "sensor.wb1_l1", "l2": "sensor.wb1_l2", "l3": "sensor.wb1_l3"},
      "mode": "forward",
      "output": "number.wb1_current",
      "enable": "switch.wb1_enable"
    }
  ]
}
```

`limits`, `min_amp`, `max_amp` und `margin` sind Ampere; `interval` und `max_age` Sekunden. `parent` verweist auf eine andere Verteilung oder ist `null`. Einphasige Wallboxen erhalten z. B. `["l1"]` und nur einen passenden Stromsensor. Niedrigere ganzzahlige `priority`-Werte werden zuerst bedient, bei Gleichstand entscheidet die ID. Die Zuteilung erfolgt in ganzen Ampere, höchstens bis zum Wunsch und `max_amp`; unter `min_amp` wird pausiert.

Alle Sensoren müssen nichtnegative, endliche Werte mit Einheit `A` liefern. Knotenmessungen müssen die angeschlossenen Wallboxen einschließen; Wallboxsensoren müssen dieselben physikalischen Phasen wie die Knoten abbilden. Die Werte werden nicht gleichzeitig erfasst. Veraltete, fehlende oder ungültige Messwerte führen zu Abschaltversuchen. `max_age` prüft `last_updated` von Home Assistant: Manche Sensoren aktualisieren diesen Zeitstempel bei unverändertem Zustand nicht regelmäßig und werden deshalb als veraltet behandelt. Die Aktualisierungsintervalle und Zeitstempel aller Sensoren müssen vorab geprüft werden.

Übersteigt die Summe der gemessenen Wallboxströme den zugehörigen Verteilungsstrom, wird die Berechnung als widersprüchlich abgebrochen. Auch kurzzeitige Messabweichungen oder zeitversetzte Sensoren können diese Abschaltung auslösen; die Prüfung erkennt nicht alle falschen Messwerte.

Im Modus `forward` erhält `output` den begrenzten Wert. Im Modus `separate_limit` ist zusätzlich `"requested_output": "number.wb1_request"` erforderlich; dort wird der angeforderte, auf `max_amp` begrenzte Wert geschrieben und an `output` das berechnete Limit. Die tatsächliche Bedeutung beider Ausgänge und des Schalters hängt von der jeweiligen Wallbox-Integration ab. Die Ausgänge dürfen keiner weiteren Wallbox zugeordnet sein. Der Controller sendet beim Ändern der Zuteilung zunächst Ausschaltbefehle und danach neue Sollwerte und Einschaltbefehle. Er wartet **nicht** auf eine bestätigte physische Stromabsenkung.
