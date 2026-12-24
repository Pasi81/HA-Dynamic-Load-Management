![Dynamic Load Management for Home Assistant](custom_components/dynamic_load_management/brand/logo.png)

# Dynamic Load Management

Version: V0.6.1

Herstellerunabhängiger, phasengenauer und kaskadierbarer Lastmanagement-Prototyp für Home Assistant. Er verteilt externe Ladewünsche nach dem Mindeststromprinzip: Zuerst erhalten alle anfordernden Ladestationen ihren Mindeststrom, danach wird verbleibende Kapazität nach Priorität verteilt. Reicht die Kapazität nicht für alle Mindestströme, entscheidet die Priorität über die vollständig gewährten Mindestströme.

> **Experimentell: nicht als alleiniger Überlastschutz verwenden.** Die Integration ist keine zertifizierte Schutzeinrichtung. Eine optionale physische Rückmeldung kann Stromsenkungen bestätigen, aber reale Wallboxen, vollständiger Hardware-Watchdog und sicheres Verhalten bei Home-Assistant-Ausfall wurden nicht validiert. Eine unabhängige elektrische Schutzeinrichtung ist erforderlich. Vor jedem praktischen Einsatz [Sicherheitshinweise](docs/SAFETY.md) beachten und eine Elektrofachkraft hinzuziehen.

## Installation

Die Integration kann manuell installiert oder über HACS als benutzerdefiniertes Repository vom Typ **Integration** hinzugefügt werden. Ab Home Assistant 2026.3 werden das mitgelieferte Icon und Logo auch in der Home-Assistant-Oberfläche angezeigt.

Für HACS muss es zusätzlich zum Manifest eine passende GitHub-Version geben: Ohne veröffentlichtes GitHub-Release zeigt HACS den Commit-Hash statt der semantischen Versionsnummer. Release-Tag und `version` in `manifest.json` müssen übereinstimmen. Das Release wird automatisch veröffentlicht, wenn ein Versions-Tag wie `0.0.6` gepusht wird.

1. Für die manuelle Installation `custom_components/dynamic_load_management` in das Verzeichnis `custom_components` der Home-Assistant-Konfiguration kopieren. Für HACS das GitHub-Repository als benutzerdefiniertes Repository hinzufügen und die Integration herunterladen.
2. Home Assistant neu starten und unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** „Dynamic Load Management“ auswählen.
3. Nach dem Hinzufügen erscheint das Lastmanagement-Panel in der Seitenleiste. Die Startansicht zeigt phasenweise Strommesswerte und optionale Wirkleistungsmesswerte der Verteilungen, Ladestationen und Batterien samt Grenzen. Für Wallboxen werden maximal verfügbarer und aktuell begrenzter Strom getrennt angezeigt; für Batterien entsprechend maximal verfügbare und aktuell begrenzte Ladeleistung. Batterie-Ladeleistung wird als leistungsbasierter Teilnehmer gemeinsam mit den Wallboxen nach Priorität und denselben Phasen-/Leistungsgrenzen verteilt. Der Regler steuert nur die Ladeleistungsgrenze; Entladeleistung und Lade-/Entlademodus bleiben beim bestehenden Batteriemanagement. Batterieleistungssensoren müssen frisch sein und mit konfiguriertem Vorzeichen Laden positiv und Entladen negativ abbilden. Für die Phasenstrombilanz wird die signierte Leistung mit 230 V je ausgewählter Phase umgerechnet und konservativ auf ganze Ampere aufgerundet. Bei leerer Wallbox-Phasenauswahl wird der Wallboxstrom aus einem Leistungssensor geschätzt: unter dem einstellbaren Schwellwert (Standard 4.000 W) einphasig auf L1, ab dem Schwellwert dreiphasig auf L1–L3. Die Aktualität richtet sich nach dem letzten Bericht des Sensors an Home Assistant, auch wenn sich sein Wert nicht geändert hat. Im Modus „Getrennte Stromvorgabe“ darf der berechnete Stromgrenzwert den externen Wunsch übersteigen; der Wunsch selbst wird nicht erhöht und bleibt separat. Eine konfigurierte Leistungsgrenze erfordert W-Sensoren für die Verteilung und alle zugeordneten Geräte. Fehlende, ungültige oder veraltete Verteilungsmesswerte bleiben Fehler; Wallbox-Messwerte werden für die Lastabschätzung konservativ mit 0 A bzw. 0 W angesetzt, sofern die Verteilungsmesswerte gültig sind. Batterie-Leistungsmesswerte sind zwingend; bei Fehlern wird die Berechnung verworfen. Der Statussensor meldet Annahmen und Bestätigungszustände. Die Anzeige berechneter Sollwerte bestätigt nicht die tatsächliche physische Umsetzung. Über das Schieberegler-Symbol oben rechts öffnen Sie die Anlagenstruktur zum Bearbeiten; dort ergänzen Sie Unterverteilungen, Ladestationen und Batterien oder ändern Anzeigenamen. Technische Schlüssel und Home-Assistant-Entitäts-IDs bleiben stabil.
4. Vor Anschluss realer Aktoren zunächst mit simulierten Entitäten prüfen. Das Panel kann jederzeit erneut geöffnet werden, um Einstellungen zu ändern oder die Topologie zu ergänzen. Änderungen werden nach dem Speichern geprüft und die Integration neu geladen.

Details zum Einrichtungsmanager und ein Referenzbeispiel stehen in [docs/CONFIGURATION.md](docs/CONFIGURATION.md). Jede Wallbox erhält eine virtuelle `number`-Entität für den Ladewunsch und Sensoren für den aktuell begrenzten und maximal verfügbaren Strom. Jede Batterie erhält Sensoren für aktuell begrenzte und maximal verfügbare Ladeleistung. Als Batteriewunsch kann entweder weiterhin eine manuelle virtuelle W-`number` oder ein frischer Akkudoktor-EOS-Anweisungssensor (`sensor.eos_<device_id>`) verwendet werden. EOS-Modus und Ladeleistungsgrenzen werden als externer Wunsch in die gemeinsame Zuteilung eingespeist; die Batterie-Ladeleistung wird in Schritten von 230 W je aktiver Phase verteilt. Ein vorhandener, beschreibbarer `number`-Ausgang für die Batterieladeleistungsgrenze ist erforderlich. Die Integration aktiviert weder Batterie-Modi noch Netzladen, Entladen oder SoC-Grenzen. Eine frische Strom- oder Leistungsmessung kann eine Absenkung bestätigen; bis zur stabilen Bestätigung wird dadurch frei gewordene Kapazität nicht neu vergeben. Fehlende oder veraltete Rückmeldung hält Erhöhungen gesperrt. Die optionale Wallbox-Aktion und Messrückmeldung beweisen keine zertifizierte physische Sicherheit. Weitere Sensoren zeigen Controllerstatus und -gesundheit. Ladewünsche starten nach Neustart oder Neuladen bei 0 A bzw. 0 W und müssen durch die externe Anwendung erneut gesetzt werden. Phasengrenzen sind harte Sicherheitsobergrenzen; zeitweilige Sicherungsüberlast wird nicht angenommen.

## Entwicklung

Python 3.10 oder neuer:

```bash
python -m unittest discover -s tests -v
python -m compileall -q custom_components
```

Diese Tests verwenden für den Controller Home-Assistant-Stubs; sie ersetzen keine Tests in einer echten Home-Assistant-Installation oder mit Hardware. Architektur, Anforderungen, Entscheidungen und Roadmap stehen unter [docs](docs/).
