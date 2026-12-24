# Konfiguration

Die Einrichtung erfolgt im eigenen Lastmanagement-Panel; JSON muss nicht eingegeben werden. Nach dem Hinzufügen der Integration erscheint das Panel in der Seitenleiste und öffnet zunächst eine Live-Übersicht. Sie zeigt für jede Verteilung die phasenweisen Messströme und harten Stromkreis-Sicherheitsgrenzen sowie für jede Ladestation die Messströme der verwendeten Außenleiter und zwei getrennte Werte: den maximal zulässigen Strom aus Anlagen-Headroom und den aktuell request-begrenzten Strom, jeweils in Ampere. Fehlende, ungültige oder gemäß `max_age` veraltete Verteilungsmesswerte verhindern die Berechnung. Für fehlende, ungültige oder veraltete Wallbox-Messwerte setzt der Regler bei gültigen Verteilungsmesswerten konservativ 0 A an; der Controllerstatus meldet diese Annahme. Die berechneten Werte sind keine Messungen der tatsächlichen Wallbox-Stromaufnahme und bestätigen keine physische Umsetzung.

Über das Schieberegler-Symbol oben rechts öffnen Sie den Einrichtungseditor. Dieser zeigt die Stromverteilungen als Anlagenbaum und die zugehörigen Ladestationen direkt unter ihrer versorgenden Verteilung. Über die Plus-Schaltflächen an einer Verteilung lassen sich Unterverteilungen und Ladestationen genau dort ergänzen. Bearbeiten und Entfernen befinden sich an den jeweiligen Karten. Die allgemeinen Einstellungen sind separat am oberen Rand erreichbar. Das Panel kann jederzeit erneut geöffnet werden. Änderungen werden einzeln gespeichert und serverseitig validiert; Validierungsfehler erscheinen im geöffneten Dialog. Erfolgreich gespeicherte Änderungen werden anschließend durch Neuladen der Integration übernommen.

Die Grundeinstellungen umfassen freizuhaltende Stromreserve, Prüfintervall und maximales Messwertalter. Bei neuen Einrichtungen beträgt das Standard-Messwertalter 60 Sekunden; kürzere Werte können weiterhin eingestellt werden. Bereits gespeicherte Werte bleiben bei einem Update unverändert und lassen sich im Einstellungsdialog anpassen. Zusätzlich konfigurieren Sie dort die Dauer, für die eine Stromsenkung physisch bestätigt sein muss (Standard 10 Sekunden), und das Zeitlimit dieser Bestätigung (Standard 120 Sekunden). Eine Stromverteilung enthält einen eindeutigen technischen Schlüssel, eine optionale übergeordnete Stromverteilung, harte Sicherheitsgrenzen für jeden Außenleiter L1–L3 und je einen Strommesssensor. Legen Sie für jeden unabhängig abgesicherten Stromkreis einen eigenen Verteilungsknoten an und tragen Sie dessen Grenzwerte pro Phase ein. DLM verwendet ausschließlich diese harten Grenzen; zeitweilige Überlasten aus einer Sicherungskennlinie werden nicht angenommen. Optional kann eine maximale Wirkleistung in Watt mit einem separaten Leistungssensor eingerichtet werden. Für jede Ladestation unter einer Verteilung mit Leistungsgrenze ist ebenfalls ein separater Leistungssensor erforderlich. Diese Entitäten werden unabhängig von den vorhandenen Strommesssensoren eingetragen. Ladestationen werden direkt unter ihrer Stromverteilung angezeigt. Beim Bearbeiten können Sie den Anzeigenamen ändern; der technische Schlüssel bleibt unverändert. So bleiben Verweise in der Topologie und Home-Assistant-Entitäts-IDs stabil. Bei Ladestationen legen Sie außerdem verwendete Außenleiter, Bedienreihenfolge, Mindest- und Maximalstrom sowie die Art der Stromvorgabe fest. Die Messsensoren werden passend zu den aktivierten Außenleitern eingeblendet. Wenn bei einer Wallbox kein Außenleiter angehakt ist, muss ein W-Leistungssensor eingetragen werden. DLM leitet daraus den Iststrom und die Phasen ab: Unter dem je Wallbox einstellbaren Schwellwert (Standard 4.000 W) wird einphasig auf L1 angenommen, ab dem Schwellwert dreiphasig auf L1–L3 mit gleicher Leistung je Phase. Der errechnete Phasenstrom wird zur konservativen Lastbilanz auf ganze Ampere aufgerundet. Bei 0 W ist der abgeleitete Strom 0 A auf L1. Das ist eine Schätzung, keine Phasenrückmeldung der Wallbox. Entitätsfelder bieten nach Typ gefilterte Vorschläge; Sie können eine Entitäts-ID aber auch direkt eintippen oder einfügen. Ein bereits gespeicherter Wert bleibt bearbeitbar, auch wenn er aktuell nicht in Home Assistant verfügbar ist.

Für die physische Rückmeldung wählen Sie je Wallbox vorhandene Strommesssensoren oder einen verfügbaren Leistungssensor. Stromfeedback prüft die Messwerte aller ausgewählten Phasen gegen den neuen Grenzwert plus Toleranz (Standard 0,5 A); Leistungsfeedback prüft gegen `Zielstrom × 230 W × Phasenanzahl` plus Toleranz (Standard 50 W). Messwerte müssen gemäß `max_age` frisch sein. Nach einer Absenkung wird frei gewordene Kapazität erst wieder verteilt, wenn das gewählte Feedback den neuen Grenzwert für die konfigurierte Dauer einhält. Fehlendes, ungültiges oder veraltetes Feedback sowie ein Timeout halten alle weiteren Erhöhungen gesperrt; der Status erscheint bei der Wallbox im Überblick. Das ist eine softwarebasierte Messprüfung und kein Nachweis einer zertifizierten Aktorrückmeldung.

Optional können Sie pro Wallbox vorhandene `button`, `select` oder `switch`-Entitäten als Pause- und Wiederaufnahme-Aktionen angeben. Für einen Select tragen Sie die exakten Optionen zum Pausieren und Wiederaufnehmen ein. DLM legt keine solchen Entitäten an und die Stromvorgabe über `number` bleibt erforderlich. Beim Wiederaufnehmen wird zuerst der Stromgrenzwert gesetzt und danach die konfigurierte Aktion ausgeführt; eine Wiederaufnahme erfolgt nur, wenn ein externer Ladewunsch mindestens den konfigurierten Mindeststrom erreicht. Bei 0 A wird die Pause-Aktion verwendet, falls konfiguriert. Ob die Wallbox den Serviceaufruf tatsächlich umsetzt, kann nur das frische Messfeedback anzeigen.

Ein neuer Eintrag beginnt mit einer leeren Topologie. Mindestens eine Stromverteilung muss gespeichert werden, bevor der Controller startet; Ladestationen können später ergänzt werden. Eine Verteilung ohne Ladestation ist zulässig.

Die folgende Topologie zeigt das gespeicherte Datenmodell als Referenz. Sie muss nicht in Home Assistant eingegeben werden:

```json
{
  "margin": 1,
  "interval": 5,
  "max_age": 60,
  "confirmation_duration_s": 10,
  "confirmation_timeout_s": 120,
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
      "feedback_source": "current",
      "feedback_tolerance_a": 0.5,
      "mode": "forward",
      "output": "number.wb1_current",
      "control_type": "button",
      "pause_entity": "button.wb1_pause",
      "resume_entity": "button.wb1_start"
    }
  ],
  "batteries": [
    {
      "id": "akku",
      "display_name": "Batterie",
      "node": "haus",
      "phases": ["l1", "l2", "l3"],
      "power_sensor": "sensor.akku_leistung",
      "charge_power_sign": 1,
      "min_charge_power_w": 690,
      "max_charge_power_w": 30720,
      "feedback_tolerance_w": 50,
      "priority": 1,
      "output": "number.akku_ladeleistungsgrenze"
    }
  ]
}
```

`limits`, `min_amp`, `max_amp`, `margin` und `feedback_tolerance_a` sind Ampere; `max_power_w`, `phase_switch_threshold_w`, `feedback_tolerance_w` und `power_sensor` sind Watt; `interval`, `max_age`, `confirmation_duration_s` und `confirmation_timeout_s` sind Sekunden. Die Bestätigungsdauer beträgt standardmäßig 10 Sekunden, das Zeitlimit 120 Sekunden; das Zeitlimit muss mindestens so groß wie die Bestätigungsdauer sein. `limits` sind harte Sicherheitsobergrenzen je Verteilung und Phase. DLM leitet keine zeitweilige Sicherungsüberlast ab. `max_power_w` und `power_sensor` können nur gemeinsam gesetzt werden. Für jede Wallbox unterhalb einer Verteilung mit Leistungsgrenze ist `power_sensor` ebenfalls erforderlich. Der Verteilungs-W-Sensor muss die Gesamtwirkleistung aller angeschlossenen Verbraucher einschließlich Wallboxen messen; die Wallbox-W-Sensoren messen jeweils die Gesamtwirkleistung der betreffenden Wallbox. Ohne angehakte Wallboxphasen ist ein W-Sensor immer erforderlich; `phase_switch_threshold_w` ist dann standardmäßig 4.000 W. Unter der Schwelle wird nur L1 angenommen, ab der Schwelle L1–L3. `max_age` beträgt bei neuen Einrichtungen standardmäßig 60 Sekunden und kann bis auf 1 Sekunde reduziert werden. `parent` verweist auf eine andere Verteilung oder ist `null`. Für fest angeschlossene Phasen erhält eine einphasige Wallbox z. B. `["l1"]` und einen passenden Stromsensor. Niedrigere ganzzahlige `priority`-Werte werden zuerst bedient, bei Gleichstand entscheidet die ID. DLM weist zunächst allen Wallboxen mit einem ausreichenden Stromwunsch ihren Mindeststrom zu, sofern alle Phasen- und Leistungsgrenzen dies zulassen. Reicht die Kapazität nicht für alle Mindestströme, werden vollständige Mindestströme in Prioritätsreihenfolge vergeben; nicht erfüllbare Mindestströme erhalten 0 A. Anschließend wird die verbleibende Kapazität nach Priorität verteilt. Im Modus `forward` ist der externe Wunsch maßgeblich; im Modus `separate_limit` werden die Stromgrenzen weiterhin unabhängig vom Wunsch berechnet. Die Zuteilung erfolgt in ganzen Ampere, höchstens bis zum Wunsch im Modus `forward` und `max_amp`.

`display_name` ist optional und wird im Anlagenbaum angezeigt. Fehlt der Anzeigename oder ist er leer, wird `id` angezeigt. `id` bleibt der technische Schlüssel und darf nach dem Erstellen nicht geändert werden; bei Ladestationen ist er Teil der eindeutigen Home-Assistant-Entitäts-IDs.

Stromsensoren müssen endliche Werte mit Einheit `A` liefern. Verteilungssensoren dürfen signierte Netzströme melden: positive Werte bedeuten Netzbezug/Verbrauch, negative Werte Einspeisung. Fehlende, ungültige oder veraltete Verteilungsmesswerte verhindern die Berechnung und lösen Best-Effort-Aufrufe aus, die Stromausgänge auf 0 A zu setzen. Wallboxsensoren sollten ebenfalls endliche, nichtnegative Strombeträge in `A` liefern. Ist eine Wallbox-Strommessung nicht verfügbar, ungültig oder veraltet, setzt der Regler für diese Phase ausdrücklich und protokolliert 0 A an. Dadurch wird der gesamte gemessene Verteilungsstrom als Grundlast beibehalten; dies kann die berechnete Freigabe verringern, aber nicht erhöhen. Bei leerer Phasenauswahl ersetzt der konfigurierte Leistungssensor die Stromsensoren: sein gültiger W-Wert wird mit 230 V je Phase in Strom umgerechnet und gemäß Schwellwert L1 oder gleichmäßig L1–L3 zugeordnet. Ein fehlender, ungültiger oder veralteter W-Wert verhindert in diesem Modus die Berechnung und löst ebenfalls Best-Effort-Aufrufe für 0 A aus. Knotenmessungen müssen alle angeschlossenen Wallboxen einschließen; Wallboxsensoren müssen dieselben physikalischen Phasen wie die Knoten abbilden. Die Werte werden nicht gleichzeitig erfasst. Die Vorzeichenrichtung und Phasenzuordnung müssen geprüft werden; eine umgekehrte Polarität kann die Berechnung verfälschen.

Leistungssensoren müssen endliche Werte mit Einheit `W` liefern. Ein Verteilungssensor darf negative Wirkleistung für Einspeisung melden; Wallbox-Leistungssensoren müssen nichtnegative Werte liefern. Jede Leistungssensor-Entität darf nur einmal verwendet werden. Eine konfigurierte Leistungsgrenze erfordert einen Leistungssensor an der jeweiligen Verteilung und für jede Wallbox, die dieser Grenze unterliegt. Fehlende, ungültige oder veraltete Verteilungsleistungsmessungen verhindern die Berechnung und lösen Best-Effort-Aufrufe aus, die Stromausgänge auf 0 A zu setzen. Fehlende, ungültige oder veraltete Wallbox-Leistungsmessungen werden konservativ mit 0 W angesetzt und gemeldet; der gemessene Verteilungswert wird dann nicht um eine Wallboxleistung reduziert. Die Leistung der Wallboxen wird zur Lastabschätzung von der Verteilungsleistung abgezogen. Der Leistungsbedarf neuer Stromsollwerte wird mit 230 W je Ampere und aktivem Außenleiter angesetzt (z. B. 16 A dreiphasig ≈ 11.040 W). Das ist eine nominelle Umrechnung wie bei evcc, keine Messung der tatsächlichen Ladeleistung. Spannungsabweichungen, Leistungsfaktor, Phasenumschaltung und zeitversetzte Sensoren können zu Abweichungen führen; Leistungsgrenzen ersetzen keine unabhängige elektrische Schutzeinrichtung. `max_age` prüft, wann Home Assistant den Sensorzustand zuletzt geschrieben hat (`last_reported`), nicht wann sich sein Wert zuletzt geändert hat (`last_updated`). Ein regelmäßiges Schreiben desselben unveränderten Werts zählt damit als Lebenszeichen. Das Panel erhält diese Zeitstempel über den Controllerstatussensor. Schreibt eine Geräteintegration unveränderte Messwerte nicht erneut und stellt auch keine separate Verfügbarkeits- oder Lebenszeichen-Entität bereit, kann DLM einen unveränderten Wert nicht von einem ausgefallenen Sensor unterscheiden; dann bleibt er bewusst veraltet. Die Aktualisierungsintervalle und Zeitstempel aller Sensoren müssen vorab geprüft werden.

Die Verteilungswerte sind Nettoströme. Einspeisung kann daher dazu führen, dass der gemessene Verteilungsstrom kleiner als die Summe der Wallboxströme ist; das ist für sich allein kein Widerspruch. Der Regler schätzt daraus den sonstigen Nettoverbrauch und hält die Zuteilung weiterhin auf den externen Ladewunsch und die konfigurierten Grenzwerte begrenzt. Kurzzeitige Messabweichungen oder zeitversetzte Sensoren können dennoch zu falschen Ergebnissen führen.

Im Modus `forward` erhält `output` den angeforderten Strom, begrenzt durch die verfügbare Anlagenkapazität. Im Modus `separate_limit` ist zusätzlich `"requested_output": "number.wb1_request"` erforderlich: Dorthin wird der externe Wunsch (höchstens `max_amp`) geschrieben; `output` erhält unabhängig davon den von der Anlagenkapazität erlaubten Stromgrenzwert. Dieser Grenzwert darf größer als der aktuelle Wunsch sein, erhöht den Wunsch aber nicht. Da die Grenzwerte im Modus `separate_limit` unabhängig vom Wunsch berechnet werden, nehmen alle Wallboxen an dieser Grenzwert-Zuteilung teil. Die Live-Übersicht zeigt sowohl den request-unabhängigen Maximalstrom aus verfügbarer Anlagenkapazität als auch den aktuell request-begrenzten Strom. Die konfigurierten Zahlen-Ausgänge sind für die Stromvorgabe erforderlich. Pause-/Wiederaufnahme-Aktionen sind optional und verwenden vorhandene Entitäten; es werden keine zusätzlichen Steuerungsentitäten angelegt. Bei einem Ziel von 0 A schreibt DLM 0 auf `output` (und im Modus `separate_limit` auf `requested_output`), sofern der Ausgang dies zulässt. Ist 0 A wegen einer Mindestgrenze, etwa 6 A, nicht setzbar, wird kein positiver Ersatzstrom gesendet; eine konfigurierte Pause-Aktion wird stattdessen aufgerufen. Ein erfolgreicher Serviceaufruf beweist **nicht**, dass die Wallbox den Wert physisch übernommen oder den Ladevorgang beendet hat. Das Messfeedback muss eine Senkung für die konfigurierte Dauer bestätigen, bevor Kapazität freigegeben wird. Die Ausgänge dürfen keiner weiteren Wallbox zugeordnet sein. Bei einem Controllerfehler versucht DLM eine konfigurierte Pause und 0 A für alle Wallboxen; schlägt dies fehl, wird der Fehler sichtbar gemeldet. Ungültige oder veraltete Verteilungsmessungen machen beide berechneten Ströme unbekannt. Fehler beim Schreiben bleiben getrennt von gültig berechneten Stromwerten sichtbar. Bei Änderungen werden niedrigere Stromvorgaben vor höheren gesendet.

## Batterie

Eine Batterie wird separat unter einer Stromverteilung ergänzt. Wählen Sie die tatsächlich angeschlossenen Außenleiter, den W-Leistungssensor der Batterie und ein Vorzeichen: `charge_power_sign: 1` bedeutet, der Sensorwert ist beim Laden positiv; `-1` bedeutet, er ist beim Laden negativ. Nach dieser Normalisierung muss Laden positiv und Entladen negativ sein. Prüfen Sie die Richtung anhand eines bekannten Lade- und Entladezustands. Die Batterie-Leistung muss frisch sein; fehlt sie, ist sie ungültig oder veraltet, wird die Berechnung fail-closed verworfen.

`min_charge_power_w` definiert die kleinste positive Zuteilung und muss mindestens `230 W × Anzahl aktiver Phasen` betragen. Der Regler rechnet die Batterieleistungsanforderung intern mit nominal 230 V in Ampere um; positive Vorgaben werden in ganzen Ampere pro ausgewählter Phase vergeben, d. h. in Leistungsschritten von `230 W × Anzahl aktiver Phasen`. Er rundet eine Zuteilung nach unten und erhöht nie den virtuellen externen Ladeleistungswunsch. `max_charge_power_w` ist eine zusätzliche harte Obergrenze; `priority` wird gemeinsam mit den Wallboxprioritäten ausgewertet.

Als `output` muss eine vorhandene, beschreibbare `number`-Entität in W gewählt werden, die 0 W akzeptiert. Diese Entität ist die reine Ladeleistungsgrenze. Als Anforderungsquelle wählen Sie entweder den manuellen DLM-W-Zahlenwert (Standard) oder Akkudoktor EOS. Im EOS-Modus geben Sie dessen Anweisungs-Entität `sensor.eos_<device_id>` und ein maximales Anweisungsalter in Sekunden an (Standard 3.600 Sekunden). Im manuellen Modus erzeugt DLM `number.dlm_<id>_charge_request`; im EOS-Modus wird diese manuelle Zahlen-Entität nicht erstellt. Beide Modi erzeugen Sensoren für maximal zulässige und aktuell begrenzte Ladeleistung. Der manuelle Wunsch startet nach jedem Home-Assistant-Neustart bzw. Neuladen bei 0 W. EOS-Anweisungen müssen verfügbar, unterstützt und innerhalb des konfigurierten Alters sein; andernfalls verwirft DLM den Lauf und versucht Best-Effort-Nullvorgaben.

EOS stellt Geräteanweisungen laut [Home-Assistant-Adapter-Dokumentation](https://akkudoktor-eos.readthedocs.io/en/stable/akkudoktoreos/adapter/adapterhomeassistant.html) als Sensoren mit dem Betriebsmodus im Zustand bereit. `FORCED_CHARGE` wird mit `operation_mode_factor` mal `max_charge_power_w` interpretiert; `NON_EXPORT` und `SELF_CONSUMPTION` erlauben bis zu `max_charge_power_w`. Falls EOS `pv_charge_limit_w` bereitstellt, begrenzt dieses Attribut den Wunsch zusätzlich. Bei `SELF_CONSUMPTION` wird der `operation_mode_factor` nicht als Ladeleistung verwendet, da er eine Entladegrenze beschreibt. `IDLE` und `GRID_SUPPORT_EXPORT` ergeben einen Ladeleistungswunsch von 0 W. Unbekannte Modi und fehlende/ungültige Pflichtwerte werden nicht geraten. Die Übersicht zeigt akzeptierten Modus, abgeleitete Ladeleistung und Alter der Anweisung. EOS-Entitäten sind nur Sollwert-Eingänge; sie bestätigen keine physische Umsetzung.

Deaktivierte oder nur lesbare Batterie-Entitäten sind keine geeigneten Ausgänge. In Home Assistant angezeigte Diagnosewerte wie maximale Ladeleistung oder Lade-/Entlade-Referenzleistung sind nicht automatisch schreibbare Sollwerte. Vor dem Speichern muss eine aktive, beschreibbare Leistungsgrenzen-`number` verfügbar sein. Der Vorzeichenmodus und die Ladephasen müssen an der realen Anlage geprüft werden; der Home-Assistant-Serviceaufruf allein beweist nicht, dass die Batterie den Sollwert umgesetzt hat. Eine frische Leistungsrückmeldung bestätigt eine Absenkung erst nach der konfigurierten Stabilitätsdauer; bis dahin bleibt die frei gewordene Anlagenkapazität gesperrt.

Die EOS-Prüfung verwendet neben dem letzten HA-Bericht das Attribut `generated_at` (ISO 8601 mit Zeitzone), falls vorhanden. Ohne dieses Attribut zählt die letzte Zustands- oder Attributänderung (`last_updated`). Identische Wiederholungen verlängern die Gültigkeit dann nicht. Auch ein gültiger, gleichbleibender Befehl kann so ablaufen. Das tatsächliche Planalter ist ohne Zeitstempel nicht nachweisbar. Bei einem Fehler versucht DLM **alle** Teilnehmer auf null zu setzen. Für Überschussmodi muss der Wechselrichter selbst Netzladen verhindern; nur eine reine Ladegrenze verwenden, keinen erzwungenen Ladesollwert.

Referenz für den Batterieabschnitt der Topologie:

```json
{
  "id": "akku",
  "display_name": "Batterie",
  "node": "haus",
  "phases": ["l1", "l2", "l3"],
  "power_sensor": "sensor.akku_leistung",
  "charge_power_sign": 1,
  "min_charge_power_w": 690,
  "max_charge_power_w": 30720,
  "feedback_tolerance_w": 50,
  "priority": 1,
  "output": "number.akku_ladeleistungsgrenze"
}
```
