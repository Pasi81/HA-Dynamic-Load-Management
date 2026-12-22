# Sicherheit

**Experimenteller Prototyp. Nicht als alleinigen elektrischen Überlastschutz einsetzen.** Ein unabhängig dimensionierter und funktionsfähiger technischer Schutz ist verpflichtend; eine Elektrofachkraft muss die Anlage beurteilen.

Bekannte Grenzen:

- Keine zertifizierte Schutzeinrichtung, keine bestätigte physische Aktorrückmeldung und kein Hardware-Watchdog.
- Ein erfolgreicher Home-Assistant-Serviceaufruf beweist weder Kommunikation noch Schaltung oder Stromreduzierung. Auch der Status „Running“ bestätigt nur eine erfolgreiche Berechnung und Serviceaufrufe. Die Verfügbarkeit von Ausgängen wird nur vor einem Befehl überprüft, nicht kontinuierlich.
- Beim Umverteilen werden Ausschaltbefehle gesendet, aber nicht auf physische Stromabsenkung gewartet. Verzögerte oder fehlgeschlagene Schaltvorgänge können zur Überlastung führen.
- Messwerte verschiedener Sensoren sind nicht synchron. Fehlerhafte Phasenzuordnung, Messwerte, Einheiten oder Topologie können zu falschen Ergebnissen führen.
- Fehlende, ungültige oder veraltete Wallbox-Istwerte werden für die Berechnung ausdrücklich mit 0 A ersetzt und im Log sowie Controllerstatus gemeldet. Das ist konservativ, weil der nicht um den Wallboxstrom reduzierte Verteilungswert vollständig als Grundlast zählt; dadurch kann die verfügbare Freigabe kleiner werden. Verteilungsmesswerte bleiben zwingend erforderlich und führen bei Fehlern zu Abschaltversuchen. Diese Annahme ersetzt weder korrekte Phasenzuordnung noch eine unabhängige elektrische Schutzeinrichtung.
- Optionale Wirkleistungsgrenzen benötigen W-Sensoren an Verteilungen und den betroffenen Wallboxen. Fehlende oder ungültige Verteilungs-Werte führen zu Abschaltversuchen; fehlerhafte Wallbox-Werte werden als 0 W angesetzt, sodass die gesamte Verteilungsleistung als Grundlast zählt. Der angeforderte Ladebedarf wird mit nominal 230 W je Ampere und Phase geschätzt. Das ist keine garantierte Leistungsobergrenze: tatsächliche Spannung, Leistungsfaktor, asynchrone Messwerte und Verzögerungen können abweichen. Die bestehenden Phasenstromgrenzen und unabhängige elektrische Schutzorgane bleiben notwendig.
- Das Standard-Messwertalter beträgt 60 Sekunden. Ein höherer Grenzwert lässt ältere Messungen länger gelten; die tatsächlich gewünschte Grenze muss passend zur Sensoraktualisierung und Anlage gewählt werden.
- Bei Controllerfehlern versucht die Integration zusätzlich zum Ausschalten der Freigabeschalter, den Zahlen-Ausgang auf `min_amp` zu setzen, sofern dieser Wert den externen Ladewunsch nicht überschreitet. Das ist nur ein Best-Effort-Befehl und bestätigt weder eine physische Stromreduzierung noch eine Abschaltung; bei niedrigerem Ladewunsch wird kein positiver Ersatzwert gesendet.
- Verteilungssensoren dürfen negative Nettoströme für Einspeisung liefern; Vorzeichenrichtung und Polarität müssen geprüft werden. Falsch herum angeschlossene oder konfigurierte Messsensoren können die berechnete Reserve verfälschen.
- Die Panel-Übersicht zeigt Sensorwerte und den berechneten zulässigen Ladestrom nur zu Informationszwecken. Der Sollwert bestätigt weder die physische Stromaufnahme noch die Wirksamkeit eines Aktorbefehls und ersetzt keine Schutzfunktion.
- Bei Home-Assistant-, Netzwerk-, Verteilungssensor- oder Aktorausfall sind Abschaltbefehle nicht garantiert. Fehlerhafte Abschaltversuche werden protokolliert; bei Fehlern der Verteilungsmessung wird der Sollwert als unbekannt angezeigt. Fehlerhafte Wallbox-Istwerte werden dagegen explizit mit 0 A angesetzt und gemeldet.
- Keine validierte Ladepausenzeit, kein kontrolliertes Hochfahren und keine umfassenden Integrations- oder Hardwaretests.

Vor einem praktischen Einsatz müssen mindestens Phasen, Messwerte, Aktualität, Aktoren, Pausenverhalten, Kommunikation und unabhängige Schutzeinrichtungen durch qualifizierte Personen überprüft werden. Diese Liste macht den Prototyp nicht betriebs- oder sicherheitszertifiziert.
