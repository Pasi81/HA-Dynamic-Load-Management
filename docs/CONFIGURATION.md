# Konfiguration

Die Einrichtung erfolgt im mehrstufigen Home-Assistant-Einrichtungsmanager; JSON muss nicht eingegeben werden. Jeder Schritt hat eine klare Überschrift, eine kurze Erläuterung und Hilfetexte zu den einzelnen Feldern. In der Einrichtungsübersicht und den Auswahlfeldern für Aktionen werden die Möglichkeiten direkt als Liste statt in einem kompakten Dropdown angezeigt. Bereits gespeicherte Topologien werden zum Bearbeiten übernommen. In der Einrichtungsübersicht können Controller-Einstellungen, Stromverteilungen und Ladestationen unabhängig voneinander hinzugefügt oder bearbeitet und anschließend gemeinsam gespeichert werden. Über **Konfigurieren** in den Integrationseinstellungen kann der Manager jederzeit wieder geöffnet werden. Änderungen werden erst nach „Alle Änderungen speichern“ übernommen und danach neu geladen.

Zuerst werden Controller-Einstellungen (freizuhaltende Stromreserve, Prüfintervall und maximales Messwertalter) festgelegt. Eine Stromverteilung enthält einen eindeutigen internen Namen, eine optionale übergeordnete Stromverteilung, Stromgrenzen für die Außenleiter L1–L3 und je einen Strommesssensor. Ladestationen werden einer Stromverteilung zugeordnet; der Assistent fragt verwendete Außenleiter, Bedienreihenfolge, Mindest- und Maximalstrom sowie die Art der Stromvorgabe ab. Anschließend werden abhängig von den gewählten Außenleitern die Messsensoren und Steuerelemente ausgewählt. Die Auswahllisten sind auf den passenden Home-Assistant-Entitätstyp begrenzt. Interne Namen bleiben nach dem Erstellen unverändert, damit die zugehörigen Entitäts-IDs stabil bleiben.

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
