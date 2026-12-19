# Dynamic Load Management

Version: V0.0.2

Herstellerunabhängiger, phasengenauer und kaskadierbarer Lastmanagement-Prototyp für Home Assistant. Er verteilt externe Ladewünsche nach Priorität auf mehrere Ladestationen und berücksichtigt die Stromgrenzen jeder übergeordneten Verteilung.

> **Experimentell: nicht als alleiniger Überlastschutz verwenden.** Die Integration ist keine zertifizierte Schutzeinrichtung. Weder physische Schaltbestätigung noch Hardware-Watchdog, reale Wallboxen oder ein Betrieb bei Home-Assistant-Ausfall wurden validiert. Eine unabhängige elektrische Schutzeinrichtung ist erforderlich. Vor jedem praktischen Einsatz [Sicherheitshinweise](docs/SAFETY.md) beachten und eine Elektrofachkraft hinzuziehen.

## Installation

Die Integration kann manuell installiert oder über HACS als benutzerdefiniertes Repository vom Typ **Integration** hinzugefügt werden.

1. Für die manuelle Installation `custom_components/dynamic_load_management` in das Verzeichnis `custom_components` der Home-Assistant-Konfiguration kopieren. Für HACS das GitHub-Repository als benutzerdefiniertes Repository hinzufügen und die Integration herunterladen.
2. Home Assistant neu starten und unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** „Dynamic Load Management“ auswählen.
3. Die JSON-Beispieltopologie vollständig an die tatsächlichen Verteilungen, Phasen und Entitäten anpassen. **Die Beispielentitäten sind keine funktionsfähige Hardwarekonfiguration.**
4. Vor Anschluss realer Aktoren zunächst mit simulierten Entitäten prüfen. Einstellungen können später über die Integrationsoptionen geändert werden.

Details und ein Konfigurationsbeispiel stehen in [docs/CONFIGURATION.md](docs/CONFIGURATION.md). Jede Wallbox erhält eine virtuelle `number`-Entität für den Ladewunsch und einen Sensor für den berechneten Sollwert. Weitere Sensoren zeigen Controllerstatus und -gesundheit. Ladewünsche starten nach Neustart oder Neuladen bei 0 A und müssen durch die externe Anwendung erneut gesetzt werden.

## Entwicklung

Python 3.10 oder neuer:

```bash
python -m unittest discover -s tests -v
python -m compileall -q custom_components
```

Diese Tests verwenden für den Controller Home-Assistant-Stubs; sie ersetzen keine Tests in einer echten Home-Assistant-Installation oder mit Hardware. Architektur, Anforderungen, Entscheidungen und Roadmap stehen unter [docs](docs/).
