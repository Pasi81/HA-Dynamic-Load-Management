# Konfiguration

Die Einrichtung erfolgt im eigenen Lastmanagement-Panel; JSON muss nicht eingegeben werden. Nach dem Hinzufügen der Integration erscheint das Panel in der Seitenleiste und öffnet zunächst eine Live-Übersicht. Sie zeigt für jede Verteilung die phasenweisen Messströme und Stromgrenzen sowie für jede Ladestation die Messströme der verwendeten Außenleiter und den vom Controller berechneten maximal zulässigen Ladestrom, jeweils in Ampere. Fehlende, ungültige oder gemäß `max_age` veraltete Verteilungsmesswerte verhindern die Berechnung. Für fehlende, ungültige oder veraltete Wallbox-Messwerte setzt der Regler bei gültigen Verteilungsmesswerten konservativ 0 A an; der Controllerstatus meldet diese Annahme. Der berechnete Sollwert ist keine Messung der tatsächlichen Wallbox-Stromaufnahme und bestätigt keine physische Umsetzung.

Über das Schieberegler-Symbol oben rechts öffnen Sie den Einrichtungseditor. Dieser zeigt die Stromverteilungen als Anlagenbaum und die zugehörigen Ladestationen direkt unter ihrer versorgenden Verteilung. Über die Plus-Schaltflächen an einer Verteilung lassen sich Unterverteilungen und Ladestationen genau dort ergänzen. Bearbeiten und Entfernen befinden sich an den jeweiligen Karten. Die allgemeinen Einstellungen sind separat am oberen Rand erreichbar. Das Panel kann jederzeit erneut geöffnet werden. Änderungen werden einzeln gespeichert und serverseitig validiert; Validierungsfehler erscheinen im geöffneten Dialog. Erfolgreich gespeicherte Änderungen werden anschließend durch Neuladen der Integration übernommen.

Die Grundeinstellungen umfassen freizuhaltende Stromreserve, Prüfintervall und maximales Messwertalter. Bei neuen Einrichtungen beträgt das Standard-Messwertalter 60 Sekunden; kürzere Werte können weiterhin eingestellt werden. Bereits gespeicherte Werte bleiben bei einem Update unverändert und lassen sich im Einstellungsdialog anpassen. Eine Stromverteilung enthält einen eindeutigen technischen Schlüssel, eine optionale übergeordnete Stromverteilung, Stromgrenzen für die Außenleiter L1–L3 und je einen Strommesssensor. Optional kann eine maximale Wirkleistung in Watt mit einem separaten Leistungssensor eingerichtet werden. Für jede Ladestation unter einer Verteilung mit Leistungsgrenze ist ebenfalls ein separater Leistungssensor erforderlich. Diese Entitäten werden unabhängig von den vorhandenen Strommesssensoren eingetragen. Ladestationen werden direkt unter ihrer Stromverteilung angezeigt. Beim Bearbeiten können Sie den Anzeigenamen ändern; der technische Schlüssel bleibt unverändert. So bleiben Verweise in der Topologie und Home-Assistant-Entitäts-IDs stabil. Bei Ladestationen legen Sie außerdem verwendete Außenleiter, Bedienreihenfolge, Mindest- und Maximalstrom sowie die Art der Stromvorgabe fest. Die Messsensoren werden passend zu den aktivierten Außenleitern eingeblendet. Entitätsfelder bieten nach Typ gefilterte Vorschläge; Sie können eine Entitäts-ID aber auch direkt eintippen oder einfügen. Ein bereits gespeicherter Wert bleibt bearbeitbar, auch wenn er aktuell nicht in Home Assistant verfügbar ist.

Ein neuer Eintrag beginnt mit einer leeren Topologie. Mindestens eine Stromverteilung muss gespeichert werden, bevor der Controller startet; Ladestationen können später ergänzt werden. Eine Verteilung ohne Ladestation ist zulässig.

Die folgende Topologie zeigt das gespeicherte Datenmodell als Referenz. Sie muss nicht in Home Assistant eingegeben werden:

```json
{
  "margin": 1,
  "interval": 5,
  "max_age": 60,
  "nodes": [
    {
      "id": "haus",
      "display_name": "Haus",
      "parent": null,
      "max_power_w": 11040,
      "power_sensor": "sensor.haus_wirkleistung",
      "limits": {"l1": 35, "l2": 35, "l3": 35},
      "sensors": {"l1": "sensor.haus_l1", "l2": "sensor.haus_l2", "l3": "sensor.haus_l3"}
    }
  ],
  "chargers": [
    {
      "id": "wb1",
      "display_name": "Wallbox 1",
      "node": "haus",
      "phases": ["l1", "l2", "l3"],
      "priority": 1,
      "min_amp": 6,
      "max_amp": 16,
      "sensors": {"l1": "sensor.wb1_l1", "l2": "sensor.wb1_l2", "l3": "sensor.wb1_l3"},
      "power_sensor": "sensor.wb1_wirkleistung",
      "mode": "forward",
      "output": "number.wb1_current",
      "enable": "switch.wb1_enable"
    }
  ]
}
```

`limits`, `min_amp`, `max_amp` und `margin` sind Ampere; `max_power_w` ist Watt; `interval` und `max_age` Sekunden. `max_power_w` und `power_sensor` können nur gemeinsam gesetzt werden. Für jede Wallbox unterhalb einer Verteilung mit Leistungsgrenze ist `power_sensor` ebenfalls erforderlich. Der Verteilungs-W-Sensor muss die Gesamtwirkleistung aller angeschlossenen Verbraucher einschließlich Wallboxen messen; die Wallbox-W-Sensoren messen jeweils die Gesamtwirkleistung der betreffenden Wallbox. `max_age` beträgt bei neuen Einrichtungen standardmäßig 60 Sekunden und kann bis auf 1 Sekunde reduziert werden. `parent` verweist auf eine andere Verteilung oder ist `null`. Einphasige Wallboxen erhalten z. B. `["l1"]` und nur einen passenden Stromsensor. Niedrigere ganzzahlige `priority`-Werte werden zuerst bedient, bei Gleichstand entscheidet die ID. Die Zuteilung erfolgt in ganzen Ampere, höchstens bis zum Wunsch und `max_amp`; unter `min_amp` wird pausiert.

`display_name` ist optional und wird im Anlagenbaum angezeigt. Fehlt der Anzeigename oder ist er leer, wird `id` angezeigt. `id` bleibt der technische Schlüssel und darf nach dem Erstellen nicht geändert werden; bei Ladestationen ist er Teil der eindeutigen Home-Assistant-Entitäts-IDs.

Stromsensoren müssen endliche Werte mit Einheit `A` liefern. Verteilungssensoren dürfen signierte Netzströme melden: positive Werte bedeuten Netzbezug/Verbrauch, negative Werte Einspeisung. Fehlende, ungültige oder veraltete Verteilungsmesswerte führen zu Abschaltversuchen. Wallboxsensoren sollten ebenfalls endliche, nichtnegative Strombeträge in `A` liefern. Ist eine Wallbox-Strommessung nicht verfügbar, ungültig oder veraltet, setzt der Regler für diese Phase ausdrücklich und protokolliert 0 A an. Dadurch wird der gesamte gemessene Verteilungsstrom als Grundlast beibehalten; dies kann die berechnete Freigabe verringern, aber nicht erhöhen. Knotenmessungen müssen alle angeschlossenen Wallboxen einschließen; Wallboxsensoren müssen dieselben physikalischen Phasen wie die Knoten abbilden. Die Werte werden nicht gleichzeitig erfasst. Die Vorzeichenrichtung und Phasenzuordnung müssen geprüft werden; eine umgekehrte Polarität kann die Berechnung verfälschen.

Leistungssensoren müssen endliche Werte mit Einheit `W` liefern. Ein Verteilungssensor darf negative Wirkleistung für Einspeisung melden; Wallbox-Leistungssensoren müssen nichtnegative Werte liefern. Jede Leistungssensor-Entität darf nur einmal verwendet werden. Eine konfigurierte Leistungsgrenze erfordert einen Leistungssensor an der jeweiligen Verteilung und für jede Wallbox, die dieser Grenze unterliegt. Fehlende, ungültige oder veraltete Verteilungsleistungsmessungen führen zum Abschaltversuch. Fehlende, ungültige oder veraltete Wallbox-Leistungsmessungen werden konservativ mit 0 W angesetzt und gemeldet; der gemessene Verteilungswert wird dann nicht um eine Wallboxleistung reduziert. Die Leistung der Wallboxen wird zur Lastabschätzung von der Verteilungsleistung abgezogen. Der Leistungsbedarf neuer Stromsollwerte wird mit 230 W je Ampere und aktivem Außenleiter angesetzt (z. B. 16 A dreiphasig ≈ 11.040 W). Das ist eine nominelle Umrechnung wie bei evcc, keine Messung der tatsächlichen Ladeleistung. Spannungsabweichungen, Leistungsfaktor, Phasenumschaltung und zeitversetzte Sensoren können zu Abweichungen führen; Leistungsgrenzen ersetzen keine unabhängige elektrische Schutzeinrichtung. `max_age` prüft, wann Home Assistant den Sensorzustand zuletzt geschrieben hat (`last_reported`), nicht wann sich sein Wert zuletzt geändert hat (`last_updated`). Ein regelmäßiges Schreiben desselben unveränderten Werts zählt damit als Lebenszeichen. Das Panel erhält diese Zeitstempel über den Controllerstatussensor. Schreibt eine Geräteintegration unveränderte Messwerte nicht erneut und stellt auch keine separate Verfügbarkeits- oder Lebenszeichen-Entität bereit, kann DLM einen unveränderten Wert nicht von einem ausgefallenen Sensor unterscheiden; dann bleibt er bewusst veraltet. Die Aktualisierungsintervalle und Zeitstempel aller Sensoren müssen vorab geprüft werden.

Die Verteilungswerte sind Nettoströme. Einspeisung kann daher dazu führen, dass der gemessene Verteilungsstrom kleiner als die Summe der Wallboxströme ist; das ist für sich allein kein Widerspruch. Der Regler schätzt daraus den sonstigen Nettoverbrauch und hält die Zuteilung weiterhin auf den externen Ladewunsch und die konfigurierten Grenzwerte begrenzt. Kurzzeitige Messabweichungen oder zeitversetzte Sensoren können dennoch zu falschen Ergebnissen führen.

Im Modus `forward` erhält `output` den angeforderten Strom, begrenzt durch die verfügbare Anlagenkapazität. Im Modus `separate_limit` ist zusätzlich `"requested_output": "number.wb1_request"` erforderlich: Dorthin wird der externe Wunsch (höchstens `max_amp`) geschrieben; `output` erhält unabhängig davon den von der Anlagenkapazität erlaubten Stromgrenzwert. Dieser Grenzwert darf größer als der aktuelle Wunsch sein, erhöht den Wunsch aber nicht. Die Grenzwerte werden in Prioritätsreihenfolge vergeben und gemeinsam innerhalb der Phasen- und Leistungslimits gehalten. Bei Wunsch 0 A bleibt die Wallbox deaktiviert, während der Grenzwert weiterhin die verfügbare Kapazität anzeigen kann. Die tatsächliche Bedeutung beider Ausgänge und des Schalters hängt von der jeweiligen Wallbox-Integration ab. Die Ausgänge dürfen keiner weiteren Wallbox zugeordnet sein. Bei einem Controllerfehler versucht er zuerst, alle Freigabeschalter auszuschalten. Zusätzlich versucht er, `output` auf `min_amp` zu setzen, aber nur wenn `min_amp` den aktuellen externen Ladewunsch nicht überschreitet. Liegt der Ladewunsch darunter, wird kein positiver Ersatzwert gesendet. Ungültige oder veraltete Eingangsmessungen machen den berechneten Grenzwert unbekannt. Ein Fehler beim Schreiben oder Stoppen der Aktoren wird separat im Controllerstatus gemeldet; ein aus gültigen Messungen berechneter Grenzwert bleibt sichtbar, ist aber nicht notwendigerweise an der Wallbox umgesetzt. Ein erfolgreicher Home-Assistant-Serviceaufruf beweist **nicht**, dass die Wallbox den Wert physisch übernommen hat. Beim normalen Ändern der Zuteilung sendet der Controller zunächst Ausschaltbefehle und danach neue Sollwerte und Einschaltbefehle; er wartet **nicht** auf eine bestätigte physische Stromabsenkung.
