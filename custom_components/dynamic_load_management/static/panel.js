class DynamicLoadManagementPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.shadowRoot.addEventListener("click", (event) => this._onClick(event));
    this.shadowRoot.addEventListener("submit", (event) => this._onSubmit(event));
    this.shadowRoot.addEventListener("change", (event) => this._onChange(event));
    this._config = null;
    this._entryId = null;
    this._dialog = null;
    this._chargerDraft = null;
    this._view = "overview";
    this._error = "";
    this._notice = "";
    this._loading = true;
    this._saving = false;
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._loaded) {
      this._loaded = true;
      this._load();
    } else if (this._view === "overview" && !this._loading && this._config) {
      this._render();
    }
  }

  set narrow(narrow) {
    this._narrow = narrow;
    this._render();
  }

  set panel(panel) {
    this._panel = panel;
    this._render();
  }

  _text(key) {
    const german = {
      title: "Lastmanagement",
      editSetup: "Einrichtung bearbeiten",
      showOverview: "Zur Übersicht",
      measurementUnavailable: "Nicht verfügbar",
      measurementStale: "Messwert veraltet",
      measurementInvalid: "Ungültiger Messwert",
      maximumAllowedCurrent: "Max. zulässiger Strom",
      limitedCurrent: "Aktuell begrenzter Strom",
      intro: "Hier sehen Sie alle Stromverteilungen und Ladestationen. Mit den Plus-Schaltflächen ergänzen Sie Ihre Anlage direkt an der passenden Stelle.",
      settings: "Allgemeine Einstellungen",
      reserve: "Freizuhaltende Stromreserve (Ampere)",
      interval: "Prüfintervall (Sekunden)",
      maxAge: "Maximales Messwertalter (Sekunden)",
      confirmationDuration: "Dauer der Strombestätigung (Sekunden)",
      confirmationTimeout: "Zeitlimit der Strombestätigung (Sekunden)",
      mainDistribution: "Hauptverteilung hinzufügen",
      childDistribution: "Unterverteilung hinzufügen",
      charger: "Ladestation hinzufügen",
      battery: "Batterie hinzufügen",
      edit: "Bearbeiten",
      remove: "Entfernen",
      save: "Änderungen speichern",
      cancel: "Abbrechen",
      add: "Hinzufügen",
      nodeName: "Technischer Schlüssel der Stromverteilung",
      displayName: "Anzeigename",
      displayNameHelp: "Der Anzeigename kann später geändert werden. Der technische Schlüssel und die Home-Assistant-Entitäten bleiben unverändert.",
      parent: "Übergeordnete Stromverteilung",
      noParent: "Keine – dies ist eine Hauptverteilung",
      limit: "Harte Stromkreis-Sicherheitsgrenze (A)",
      limitHelp: "Je Stromkreis und Außenleiter separat eintragen. Das ist eine harte Obergrenze; zeitweilige Überlasten der Sicherungskennlinie werden nicht genutzt.",
      phase: "Außenleiter",
      sensor: "Strommesssensor Außenleiter",
      maximumPower: "Maximale Wirkleistung (W)",
      maximumPowerHelp: "Nur mit W-Messsensor. Das Limit gilt für den gemessenen Stromkreis einschließlich anderer Verbraucher.",
      powerSensor: "Wirkleistungsmesssensor (W)",
      chargerPowerSensor: "Wirkleistungsmesssensor der Ladestation (W)",
      chargerPowerSensorHelp: "Für jede Ladestation unter einer Verteilung mit Leistungsgrenze erforderlich.",
      power: "Wirkleistung",
      entityIdPlaceholder: "Entitäts-ID eingeben oder Vorschlag auswählen",
      chargerName: "Technischer Schlüssel der Ladestation",
      connectedNode: "Versorgende Stromverteilung",
      phases: "Verwendete Außenleiter",
      priority: "Bedienreihenfolge (kleinere Zahl zuerst)",
      minimum: "Mindestladestrom (Ampere)",
      maximum: "Maximaler Ladestrom (Ampere)",
      mode: "Art der Stromvorgabe",
      forward: "Begrenzten Ladestrom direkt weitergeben",
      separate: "Ladewunsch und Stromgrenze getrennt ausgeben",
      chargerSensor: "Strommesssensor der Ladestation",
      currentOutput: "Zahlen-Entität für den zulässigen Ladestrom",
      requestedOutput: "Zahlen-Entität für den externen Ladewunsch",
      feedbackSource: "Messquelle für die Bestätigung",
      feedbackCurrent: "Wallbox-Strommessung",
      feedbackPower: "Wallbox-Leistungsmessung",
      feedbackToleranceCurrent: "Toleranz für Strombestätigung (A)",
      feedbackTolerancePower: "Toleranz für Leistungsbestätigung (W)",
      controlType: "Optionale Pause-/Wiederaufnahme-Steuerung",
      controlNone: "Keine – nur Stromvorgabe",
      controlButton: "Taster",
      controlSelect: "Auswahl",
      controlSwitch: "Schalter",
      controlHelp: "DLM sendet den Pause-Befehl bei 0 A und gibt Kapazität erst nach bestätigter Messung wieder frei. Die Wiederaufnahme erfolgt nach Setzen des Stromlimits.",
      pauseEntity: "Entität für Pause",
      resumeEntity: "Entität für Wiederaufnahme",
      pauseOption: "Pause-Option",
      resumeOption: "Wiederaufnahme-Option",
      actionCurrentOnly: "Stromvorgabe gesendet",
      actionStopping: "Stop wird ausgeführt",
      actionConfirmingReduction: "Stromsenkung wird bestätigt",
      actionFeedbackUnavailable: "Rückmeldung nicht verfügbar",
      actionConfirmationTimeout: "Stromsenkung nicht bestätigt – Kapazität gesperrt",
      actionStoppedConfirmed: "Stopp physisch bestätigt",
      actionReductionConfirmed: "Stromsenkung physisch bestätigt",
      actionAwaitingVehicle: "Freigegeben – kein Ladestrom erkannt",
      actionWithinLimit: "Messstrom innerhalb des Sollwerts",
      noNodes: "Noch keine Stromverteilung eingerichtet.",
      noChargers: "In dieser Stromverteilung sind noch keine Ladestationen eingerichtet.",
      none: "Keine",
      amps: "A",
      phases: "Außenleiter",
      emptySensors: "Für jede Phase ist ein Messsensor in Ampere erforderlich.",
      noPhase: "Keine Phase ausgewählt: Der W-Leistungssensor ist erforderlich. Unter der Schwelle wird L1, ab der Schwelle werden L1–L3 angenommen.",
      phaseThreshold: "Einphasig unter Schwellwert (W)",
      estimatedCurrent: "aus Leistung geschätzt",
      automaticPhases: "Automatische Phasenzuordnung",
      saved: "Einrichtung gespeichert. Home Assistant übernimmt die Änderungen.",
      loading: "Einrichtung wird geladen …",
      saving: "Änderungen werden gespeichert …",
      retry: "Erneut versuchen",
      dependentNode: "Diese Stromverteilung enthält noch Unterverteilungen oder Ladestationen. Verschieben oder entfernen Sie diese zuerst.",
      deleteNodeConfirm: "Stromverteilung wirklich entfernen?",
      deleteChargerConfirm: "Ladestation wirklich entfernen?",
      batteryName: "Technischer Schlüssel der Batterie",
      batteryPowerSensor: "Lade-/Entladeleistungs-Sensor (W)",
      batteryPhases: "Angeschlossene Außenleiter",
      batteryMinimumPower: "Mindest-Ladeleistung (W)",
      batteryMaximumPower: "Maximale Ladeleistung (W)",
      batteryRequest: "Zahlen-Entität für den maximalen Ladewunsch",
      batteryRequestSource: "Quelle des Ladeleistungswunsches",
      batteryRequestManual: "Manuelle DLM-Zahlen-Entität",
      batteryRequestEos: "Akkudoktor-EOS-Anweisung",
      batteryEosInstruction: "EOS-Anweisungs-Entität",
      batteryEosMaxAge: "Maximales EOS-Anweisungsalter (Sekunden)",
      batteryEosInstructionStatus: "EOS-Anweisung",
      batteryOutput: "Zahlen-Entität für die Ladeleistungsbegrenzung",
      batterySign: "Vorzeichen des Leistungssensors",
      batteryPositiveCharge: "Positiv beim Laden",
      batteryNegativeCharge: "Negativ beim Laden",
      batteryTolerance: "Toleranz für Leistungsbestätigung (W)",
      batteryHelp: "Nur die Ladeleistung wird geregelt. Der Sensor muss frisch sein und vorzeichenrichtig Laden positiv bzw. Entladen negativ abbilden. Die Phasen werden für die konservative Stromrechnung gleichmäßig angenommen.",
      batteryPower: "Batterie-Leistung",
      maximumAllowedPower: "Max. zulässige Ladeleistung",
      limitedPower: "Aktuell begrenzte Ladeleistung",
      deleteBatteryConfirm: "Batterie wirklich entfernen?",
      duplicateBatteryPowerSensor: "Jeder Leistungs-Sensor darf nur einmal verwendet werden.",
      duplicateName: "Dieser Name wird bereits verwendet.",
      powerSensorRequired: "Für eine Leistungsgrenze ist ein Wirkleistungssensor der Verteilung erforderlich.",
      chargerPowerSensorsRequired: "Für jede Wallbox unter einer Leistungsgrenze ist ein eigener Wirkleistungssensor erforderlich.",
      duplicatePowerSensor: "Jeder Wirkleistungssensor darf nur einmal verwendet werden.",
      noPhase: "Wählen Sie mindestens einen Außenleiter aus.",
      invalidRange: "Der Mindestladestrom darf den maximalen Ladestrom nicht überschreiten.",
      settingsSaved: "Einstellungen gespeichert.",
      close: "Schließen",
      loadError: "Die Einrichtung konnte nicht geladen werden.",
    };
    const english = {
      title: "Load management",
      editSetup: "Edit setup",
      showOverview: "Show overview",
      measurementUnavailable: "Unavailable",
      measurementStale: "Stale reading",
      measurementInvalid: "Invalid reading",
      maximumAllowedCurrent: "Maximum allowed current",
      limitedCurrent: "Currently limited current",
      intro: "All electrical distributions and charging stations are shown here. Use the plus buttons to add equipment where it belongs.",
      settings: "General settings",
      reserve: "Current reserve to keep unused (amperes)",
      interval: "Check interval (seconds)",
      maxAge: "Maximum measurement age (seconds)",
      confirmationDuration: "Current confirmation duration (seconds)",
      confirmationTimeout: "Current confirmation timeout (seconds)",
      mainDistribution: "Add main distribution",
      childDistribution: "Add sub-distribution",
      charger: "Add charging station",
      battery: "Add battery",
      edit: "Edit",
      remove: "Remove",
      save: "Save changes",
      cancel: "Cancel",
      add: "Add",
      nodeName: "Technical distribution key",
      displayName: "Display name",
      displayNameHelp: "You can change this label later. The technical key and Home Assistant entities will keep their IDs.",
      parent: "Upstream electrical distribution",
      noParent: "None — this is a main distribution",
      limit: "Hard circuit safety limit (A)",
      limitHelp: "Configure each circuit and phase separately. This is a hard ceiling; temporary breaker-curve overload is not used.",
      phase: "Phase",
      sensor: "Phase current measurement sensor",
      maximumPower: "Maximum active power (W)",
      maximumPowerHelp: "Requires a W measurement sensor. The limit applies to the measured circuit, including other loads.",
      powerSensor: "Active power measurement sensor (W)",
      chargerPowerSensor: "Charging station active power sensor (W)",
      chargerPowerSensorHelp: "Required for every charger below a distribution with a power limit.",
      power: "Active power",
      entityIdPlaceholder: "Enter an entity ID or choose a suggestion",
      chargerName: "Technical charging station key",
      connectedNode: "Supplying electrical distribution",
      phases: "Phases in use",
      priority: "Service order (lower number first)",
      minimum: "Minimum charging current (amperes)",
      maximum: "Maximum charging current (amperes)",
      mode: "How the current is sent",
      forward: "Send the permitted charging current directly",
      separate: "Send the request and current limit separately",
      chargerSensor: "Charging station current measurement sensor",
      currentOutput: "Number entity for the permitted charging current",
      requestedOutput: "Number entity for the external charging request",
      feedbackSource: "Measurement source for confirmation",
      feedbackCurrent: "Charger current measurement",
      feedbackPower: "Charger power measurement",
      feedbackToleranceCurrent: "Current confirmation tolerance (A)",
      feedbackTolerancePower: "Power confirmation tolerance (W)",
      controlType: "Optional pause/resume control",
      controlNone: "None – current output only",
      controlButton: "Button",
      controlSelect: "Select",
      controlSwitch: "Switch",
      controlHelp: "DLM sends the pause command at 0 A and releases capacity only after measurements confirm the reduction. Resume is sent after setting the current limit.",
      pauseEntity: "Pause entity",
      resumeEntity: "Resume entity",
      pauseOption: "Pause option",
      resumeOption: "Resume option",
      actionCurrentOnly: "Current command sent",
      actionStopping: "Stopping",
      actionConfirmingReduction: "Confirming current reduction",
      actionFeedbackUnavailable: "Feedback unavailable",
      actionConfirmationTimeout: "Current reduction unconfirmed – capacity held",
      actionStoppedConfirmed: "Physical stop confirmed",
      actionReductionConfirmed: "Physical reduction confirmed",
      actionAwaitingVehicle: "Enabled – no charging current detected",
      actionWithinLimit: "Measured current within target",
      noNodes: "No electrical distributions have been set up yet.",
      noChargers: "No charging stations have been added to this distribution yet.",
      none: "None",
      amps: "A",
      emptySensors: "A current measurement sensor in amperes is required for every phase.",
      noPhase: "No phase selected: a W power sensor is required. L1 is assumed below the threshold and L1–L3 at or above it.",
      phaseThreshold: "Single-phase below threshold (W)",
      estimatedCurrent: "estimated from power",
      automaticPhases: "Automatic phase assignment",
      saved: "Setup saved. Home Assistant is applying the changes.",
      loading: "Loading setup …",
      saving: "Saving changes …",
      retry: "Try again",
      dependentNode: "This distribution still contains sub-distributions or charging stations. Move or remove them first.",
      deleteNodeConfirm: "Remove this electrical distribution?",
      deleteChargerConfirm: "Remove this charging station?",
      batteryName: "Technical battery key",
      batteryPowerSensor: "Charge/discharge power sensor (W)",
      batteryPhases: "Connected phases",
      batteryMinimumPower: "Minimum charging power (W)",
      batteryMaximumPower: "Maximum charging power (W)",
      batteryRequest: "Number entity for the maximum charging request",
      batteryRequestSource: "Charging request source",
      batteryRequestManual: "Manual DLM number entity",
      batteryRequestEos: "Akkudoktor EOS instruction",
      batteryEosInstruction: "EOS instruction entity",
      batteryEosMaxAge: "Maximum EOS instruction age (seconds)",
      batteryEosInstructionStatus: "EOS instruction",
      batteryOutput: "Number entity for the charging power limit",
      batterySign: "Power sensor sign convention",
      batteryPositiveCharge: "Positive while charging",
      batteryNegativeCharge: "Negative while charging",
      batteryTolerance: "Power confirmation tolerance (W)",
      batteryHelp: "Only charging power is controlled. The sensor must be fresh and report charging positive and discharging negative after applying the sign setting. Phase current is estimated as balanced across the selected phases.",
      batteryPower: "Battery power",
      maximumAllowedPower: "Maximum allowed charging power",
      limitedPower: "Currently limited charging power",
      deleteBatteryConfirm: "Remove this battery?",
      duplicateBatteryPowerSensor: "Each power sensor can only be used once.",
      duplicateName: "This name is already in use.",
      powerSensorRequired: "A power measurement sensor is required for a distribution power limit.",
      chargerPowerSensorsRequired: "Every charger below a power-limited distribution needs its own power sensor.",
      duplicatePowerSensor: "Each power sensor can only be used once.",
      noPhase: "Select at least one phase.",
      invalidRange: "The minimum charging current cannot be greater than the maximum.",
      settingsSaved: "Settings saved.",
      close: "Close",
      loadError: "The setup could not be loaded.",
    };
    const translations = this._isGerman() ? german : english;
    return translations[key] || key;
  }

  _isGerman() {
    return (this._hass?.language || "").toLowerCase().startsWith("de");
  }

  _displayError(error) {
    const message = error?.message || String(error);
    if (!this._isGerman()) return message;
    const translations = {
      "A power sensor is required for a maximum power limit": "powerSensorRequired",
      "A power sensor is required for chargers under a maximum power limit": "chargerPowerSensorsRequired",
      "Duplicate power sensor": "duplicatePowerSensor",
      "Invalid or duplicate battery power sensor": "duplicateBatteryPowerSensor",
    };
    return translations[message] ? this._text(translations[message]) : message;
  }

  _dialogError() {
    return this._error
      ? `<div class="message error" role="alert">${this._escape(this._error)}</div>`
      : "";
  }

  async _load() {
    this._loading = true;
    this._error = "";
    this._render();
    try {
      this._entryId = this._panel?.config?.entry_id;
      const result = await this._hass.callWS({
        type: "dynamic_load_management/get_setup",
        entry_id: this._entryId,
      });
      this._config = result.config;
      this._loading = false;
      this._render();
    } catch (error) {
      this._loading = false;
      this._error = this._displayError(error) || this._text("loadError");
      this._render();
    }
  }

  _escape(value) {
    return String(value ?? "").replace(/[&<>"']/g, (character) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    })[character]);
  }

  _node(nodeId) {
    return this._config.nodes.find((node) => node.id === nodeId);
  }

  _children(nodeId) {
    return this._config.nodes.filter((node) => node.parent === nodeId);
  }

  _chargers(nodeId) {
    return this._config.chargers.filter((charger) => charger.node === nodeId);
  }

  _batteries(nodeId) {
    return (this._config.batteries || []).filter((battery) => battery.node === nodeId);
  }

  _displayLabel(item) {
    return typeof item.display_name === "string" && item.display_name.trim()
      ? item.display_name.trim()
      : item.id;
  }

  _descendants(nodeId) {
    const found = new Set([nodeId]);
    let updated = true;
    while (updated) {
      updated = false;
      for (const node of this._config.nodes) {
        if (found.has(node.parent) && !found.has(node.id)) {
          found.add(node.id);
          updated = true;
        }
      }
    }
    return found;
  }

  _phaseSummary(values) {
    return ["l1", "l2", "l3"]
      .map((phase) => `${phase.toUpperCase()} ${this._escape(values?.[phase] ?? "–")} ${this._text("amps")}`)
      .join(" · ");
  }

  _measurementTimestamp(entityId, state) {
    const reportState = Object.values(this._hass?.states || {}).find((candidate) =>
      candidate.attributes?.dlm_measurement === "measurement_reported_at");
    const reportedAt = reportState?.attributes?.dlm_sensor_last_reported?.[entityId]
      ?? state.last_reported
      ?? state.last_updated;
    return Date.parse(reportedAt);
  }

  _currentReading(entityId, allowNegative = false) {
    const state = this._hass?.states?.[entityId];
    if (!state || ["unknown", "unavailable", "none", ""].includes(state.state)) {
      return { value: null, error: "measurementUnavailable" };
    }
    if (state.attributes?.unit_of_measurement !== "A") {
      return { value: null, error: "measurementInvalid" };
    }
    const updatedAt = this._measurementTimestamp(entityId, state);
    if (!Number.isFinite(updatedAt) || Date.now() - updatedAt > (this._config.max_age ?? 60) * 1000) {
      return { value: null, error: "measurementStale" };
    }
    const value = Number(state.state);
    if (!Number.isFinite(value) || (!allowNegative && value < 0)) {
      return { value: null, error: "measurementInvalid" };
    }
    return { value, error: null };
  }

  _powerReading(entityId, allowNegative = false) {
    const state = this._hass?.states?.[entityId];
    if (!state || ["unknown", "unavailable", "none", ""].includes(state.state)) {
      return { value: null, error: "measurementUnavailable" };
    }
    if (state.attributes?.unit_of_measurement !== "W") {
      return { value: null, error: "measurementInvalid" };
    }
    const updatedAt = this._measurementTimestamp(entityId, state);
    if (!Number.isFinite(updatedAt) || Date.now() - updatedAt > (this._config.max_age ?? 60) * 1000) {
      return { value: null, error: "measurementStale" };
    }
    const value = Number(state.state);
    if (!Number.isFinite(value) || (!allowNegative && value < 0)) {
      return { value: null, error: "measurementInvalid" };
    }
    return { value, error: null };
  }

  _calculatedCurrent(charger, measurement) {
    const state = Object.values(this._hass?.states || {}).find((candidate) =>
      candidate.attributes?.dlm_charger_id === charger.id
      && candidate.attributes?.dlm_measurement === measurement);
    if (!state || ["unknown", "unavailable", "none", ""].includes(state.state)) {
      return { value: null, error: "measurementUnavailable", entityId: state?.entity_id };
    }
    if (state.attributes?.unit_of_measurement !== "A") {
      return { value: null, error: "measurementInvalid", entityId: state.entity_id };
    }
    const value = Number(state.state);
    if (!Number.isFinite(value) || value < 0) {
      return { value: null, error: "measurementInvalid", entityId: state.entity_id };
    }
    return {
      value,
      error: null,
      entityId: state.entity_id,
      measuredCurrent: state.attributes?.dlm_measured_current,
      currentEstimated: state.attributes?.dlm_current_estimated === true,
    };
  }

  _calculatedPower(battery, measurement) {
    const state = Object.values(this._hass?.states || {}).find((candidate) =>
      candidate.attributes?.dlm_battery_id === battery.id
      && candidate.attributes?.dlm_measurement === measurement);
    if (!state || ["unknown", "unavailable", "none", ""].includes(state.state)) {
      return { value: null, error: "measurementUnavailable", entityId: state?.entity_id };
    }
    if (state.attributes?.unit_of_measurement !== "W") {
      return { value: null, error: "measurementInvalid", entityId: state.entity_id };
    }
    const value = Number(state.state);
    if (!Number.isFinite(value) || value < 0) {
      return { value: null, error: "measurementInvalid", entityId: state.entity_id };
    }
    return {
      value,
      error: null,
      entityId: state.entity_id,
      eosInstruction: state.attributes?.dlm_eos_instruction,
    };
  }

  _formatCurrent(value) {
    return new Intl.NumberFormat(this._hass?.language || "de-DE", {
      minimumFractionDigits: 1,
      maximumFractionDigits: 1,
    }).format(value);
  }

  _formatPower(value) {
    return new Intl.NumberFormat(this._hass?.language || "de-DE", {
      maximumFractionDigits: 0,
    }).format(value);
  }

  _chargerControlState(chargerId) {
    const statusSensor = Object.values(this._hass?.states || {}).find((state) =>
      state.attributes?.dlm_charger_control_states);
    return statusSensor?.attributes?.dlm_charger_control_states?.[chargerId] || null;
  }

  _chargerControlLabel(controlState) {
    const labels = {
      not_evaluated: "actionCurrentOnly",
      stopping: "actionStopping",
      confirming_reduction: "actionConfirmingReduction",
      feedback_unavailable: "actionFeedbackUnavailable",
      confirmation_timeout: "actionConfirmationTimeout",
      stopped_confirmed: "actionStoppedConfirmed",
      reduction_confirmed: "actionReductionConfirmed",
      awaiting_vehicle: "actionAwaitingVehicle",
      within_limit: "actionWithinLimit",
    };
    return this._text(labels[controlState?.state] || "actionCurrentOnly");
  }

  _renderOverviewCharger(charger) {
    const maximum = this._calculatedCurrent(charger, "maximum_allowed_current");
    const limited = this._calculatedCurrent(charger, "limited_current");
    const maximumValue = maximum.error
      ? this._text(maximum.error)
      : `${this._formatCurrent(maximum.value)} ${this._text("amps")}`;
    const limitedValue = limited.error
      ? this._text(limited.error)
      : `${this._formatCurrent(limited.value)} ${this._text("amps")}`;
    let readings = charger.phases.map((phase) => {
      const reading = this._currentReading(charger.sensors[phase]);
      const value = reading.error
        ? this._text(reading.error)
        : `${this._formatCurrent(reading.value)} ${this._text("amps")}`;
      return `<span class="${reading.error ? "measurement-error" : ""}" title="${this._escape(charger.sensors[phase])}">${phase.toUpperCase()} ${this._escape(value)}</span>`;
    });
    if (!charger.phases.length) {
      readings = limited.currentEstimated && limited.measuredCurrent
        ? Object.entries(limited.measuredCurrent).map(([phase, value]) =>
          `<span title="${this._escape(charger.power_sensor)}">${phase.toUpperCase()} ${this._formatCurrent(value)} ${this._text("amps")} (${this._text("estimatedCurrent")})</span>`
        )
        : [`<span class="measurement-error">${this._text("measurementUnavailable")}</span>`];
    }
    readings = readings.join("");
    const powerReading = charger.power_sensor ? this._powerReading(charger.power_sensor) : null;
    const powerValue = !powerReading
      ? ""
      : powerReading.error
        ? this._text(powerReading.error)
        : `${this._formatPower(powerReading.value)} W`;
    const controlState = this._chargerControlState(charger.id);
    return `
      <div class="overview-charger">
        <span class="charger-arrow" aria-hidden="true">↳</span>
        <strong>${this._escape(this._displayLabel(charger))}</strong>
        <div class="charger-details">
          <div class="charger-readings">${readings}</div>
          ${powerReading ? `<div class="charger-readings ${powerReading.error ? "measurement-error" : ""}" title="${this._escape(charger.power_sensor)}">${this._escape(this._text("power"))}: ${this._escape(powerValue)}</div>` : ""}
          <div class="allowed-current ${maximum.error ? "measurement-error" : ""}" title="${this._escape(maximum.entityId || "")}">
            ${this._escape(this._text("maximumAllowedCurrent"))}: ${this._escape(maximumValue)}
          </div>
          <div class="allowed-current ${limited.error ? "measurement-error" : ""}" title="${this._escape(limited.entityId || "")}">
            ${this._escape(this._text("limitedCurrent"))}: ${this._escape(limitedValue)}
          </div>
          ${controlState ? `<div class="charger-control-status ${controlState.error ? "measurement-error" : ""}" title="${this._escape(controlState.error || "")}">${this._escape(this._chargerControlLabel(controlState))}</div>` : ""}
        </div>
      </div>`;
  }

  _renderOverviewBattery(battery) {
    const maximum = this._calculatedPower(battery, "maximum_allowed_charge_power");
    const limited = this._calculatedPower(battery, "limited_charge_power");
    const actual = this._powerReading(battery.power_sensor, true);
    const signedPower = actual.error
      ? this._text(actual.error)
      : `${this._formatPower(actual.value * (battery.charge_power_sign ?? 1))} W`;
    const maximumValue = maximum.error
      ? this._text(maximum.error)
      : `${this._formatPower(maximum.value)} W`;
    const limitedValue = limited.error
      ? this._text(limited.error)
      : `${this._formatPower(limited.value)} W`;
    const eosInstruction = limited.eosInstruction;
    const eosInstructionValue = battery.request_source === "eos"
      ? eosInstruction
        ? `${eosInstruction.mode} · ${this._formatPower(eosInstruction.requested_charge_power_w)} W · ${this._formatPower(eosInstruction.age_s)} s`
        : this._text("measurementUnavailable")
      : null;
    const controlState = this._chargerControlState(battery.id);
    return `
      <div class="overview-charger">
        <span class="charger-arrow" aria-hidden="true">↳</span>
        <strong>${this._escape(this._displayLabel(battery))}</strong>
        <div class="charger-details">
          <div class="charger-readings ${actual.error ? "measurement-error" : ""}" title="${this._escape(battery.power_sensor)}">
            ${this._escape(this._text("batteryPower"))}: ${this._escape(signedPower)}
          </div>
          <div class="allowed-current ${maximum.error ? "measurement-error" : ""}" title="${this._escape(maximum.entityId || "")}">
            ${this._escape(this._text("maximumAllowedPower"))}: ${this._escape(maximumValue)}
          </div>
          <div class="allowed-current ${limited.error ? "measurement-error" : ""}" title="${this._escape(limited.entityId || "")}">
            ${this._escape(this._text("limitedPower"))}: ${this._escape(limitedValue)}
          </div>
          ${eosInstructionValue !== null ? `<div class="charger-control-status ${eosInstruction ? "" : "measurement-error"}" title="${this._escape(battery.instruction_entity)}">${this._escape(this._text("batteryEosInstructionStatus"))}: ${this._escape(eosInstructionValue)}</div>` : ""}
          ${controlState ? `<div class="charger-control-status ${controlState.error ? "measurement-error" : ""}" title="${this._escape(controlState.error || "")}">${this._escape(this._chargerControlLabel(controlState))}</div>` : ""}
        </div>
      </div>`;
  }

  _renderOverviewNode(node, depth = 0) {
    const phases = ["l1", "l2", "l3"].map((phase) => {
      const limit = node.limits[phase];
      const reading = this._currentReading(node.sensors[phase], true);
      const isExport = !reading.error && reading.value < 0;
      const ratio = reading.error ? 0 : Math.abs(reading.value) / limit;
      const fill = Math.max(0, Math.min(100, ratio * 100));
      const fillClass = isExport ? "export" : ratio > 1 ? "over" : ratio >= 0.8 ? "near" : "";
      const value = reading.error
        ? this._text(reading.error)
        : `${this._formatCurrent(reading.value)} / ${this._formatCurrent(limit)} ${this._text("amps")}`;
      return `
        <div class="phase-reading">
          <span class="phase-name">${phase.toUpperCase()}</span>
          <div class="phase-meter ${isExport ? "export" : ""}" aria-hidden="true"><span class="${fillClass}" style="width:${fill}%"></span></div>
          <span class="phase-value ${reading.error ? "measurement-error" : ""}" title="${this._escape(node.sensors[phase])}">${this._escape(value)}</span>
        </div>`;
    }).join("");
    const powerReading = node.power_sensor ? this._powerReading(node.power_sensor, true) : null;
    const powerLimit = node.max_power_w;
    const powerValue = !powerReading
      ? ""
      : powerReading.error
        ? this._text(powerReading.error)
        : `${this._formatPower(powerReading.value)}${powerLimit ? ` / ${this._formatPower(powerLimit)}` : ""} W`;
    const chargers = this._chargers(node.id).map((charger) => this._renderOverviewCharger(charger)).join("");
    const batteries = this._batteries(node.id).map((battery) => this._renderOverviewBattery(battery)).join("");
    const children = this._children(node.id).map((child) => this._renderOverviewNode(child, depth + 1)).join("");
    return `
      <section class="overview-node ${depth ? "nested" : ""}">
        <h2>${this._escape(this._displayLabel(node))}</h2>
        <div class="phase-readings">${phases}</div>
        ${powerReading ? `<div class="phase-readings ${powerReading.error ? "measurement-error" : ""}" title="${this._escape(node.power_sensor)}">${this._escape(this._text("power"))}: ${this._escape(powerValue)}</div>` : ""}
        ${chargers || batteries || children ? `<div class="overview-children">${chargers}${batteries}${children}</div>` : ""}
      </section>`;
  }

  _renderOverview(roots) {
    const content = this._loading
      ? `<div class="empty-state">${this._text("loading")}</div>`
      : roots.length
        ? roots.map((node) => this._renderOverviewNode(node)).join("")
        : `<div class="empty-state">${this._text("noNodes")}</div>`;
    return content;
  }

  _renderCharger(charger) {
    const phases = charger.phases.length
      ? charger.phases.map((phase) => phase.toUpperCase()).join(", ")
      : `${this._text("automaticPhases")} · ${this._formatPower(charger.phase_switch_threshold_w ?? 4000)} W`;
    return `
      <article class="charger-card">
        <div class="charger-symbol" aria-hidden="true">ϟ</div>
        <div class="equipment-info">
          <strong>${this._escape(this._displayLabel(charger))}</strong>
          <span>${this._text("phases")}: ${this._escape(phases)} · ${this._escape(charger.min_amp)}–${this._escape(charger.max_amp)} ${this._text("amps")}</span>
        </div>
        <div class="equipment-actions">
          <button class="text-button" data-action="edit-charger" data-id="${this._escape(charger.id)}">${this._text("edit")}</button>
          <button class="icon-button danger" aria-label="${this._text("remove")} ${this._escape(this._displayLabel(charger))}" data-action="remove-charger" data-id="${this._escape(charger.id)}">×</button>
        </div>
      </article>`;
  }

  _renderBattery(battery) {
    const phases = battery.phases.map((phase) => phase.toUpperCase()).join(", ");
    return `
      <article class="charger-card">
        <div class="charger-symbol" aria-hidden="true">▰</div>
        <div class="equipment-info">
          <strong>${this._escape(this._displayLabel(battery))}</strong>
          <span>${this._text("batteryPhases")}: ${this._escape(phases)} · ${this._formatPower(battery.min_charge_power_w)}–${this._formatPower(battery.max_charge_power_w)} W</span>
        </div>
        <div class="equipment-actions">
          <button class="text-button" data-action="edit-battery" data-id="${this._escape(battery.id)}">${this._text("edit")}</button>
          <button class="icon-button danger" aria-label="${this._text("remove")} ${this._escape(this._displayLabel(battery))}" data-action="remove-battery" data-id="${this._escape(battery.id)}">×</button>
        </div>
      </article>`;
  }

  _renderNode(node, depth = 0) {
    const children = this._children(node.id);
    const chargers = this._chargers(node.id);
    const batteries = this._batteries(node.id);
    const dependent = children.length > 0 || chargers.length > 0 || batteries.length > 0;
    const powerLimit = node.max_power_w
      ? ` · ${this._formatPower(node.max_power_w)} W`
      : "";
    return `
      <section class="tree-branch" style="--depth:${depth}">
        <article class="distribution-card">
          <div class="distribution-info">
            <strong>${this._escape(this._displayLabel(node))}</strong>
            <span>${this._phaseSummary(node.limits)}${this._escape(powerLimit)}</span>
          </div>
          <div class="equipment-actions">
            <button class="text-button" data-action="edit-node" data-id="${this._escape(node.id)}">${this._text("edit")}</button>
            <button class="icon-button danger" aria-label="${this._text("remove")} ${this._escape(node.id)}" title="${dependent ? this._text("dependentNode") : this._text("remove")}" ${dependent ? "disabled" : ""} data-action="remove-node" data-id="${this._escape(node.id)}">×</button>
          </div>
        </article>
        <div class="branch-content">
          ${chargers.map((charger) => this._renderCharger(charger)).join("")}
          ${batteries.map((battery) => this._renderBattery(battery)).join("")}
          ${chargers.length || batteries.length ? "" : `<p class="empty-note">${this._text("noChargers")}</p>`}
          <div class="add-actions">
            <button class="add-link" data-action="add-child" data-id="${this._escape(node.id)}"><span aria-hidden="true">＋</span>${this._text("childDistribution")}</button>
            <button class="add-link" data-action="add-charger" data-id="${this._escape(node.id)}"><span aria-hidden="true">＋</span>${this._text("charger")}</button>
            <button class="add-link" data-action="add-battery" data-id="${this._escape(node.id)}"><span aria-hidden="true">＋</span>${this._text("battery")}</button>
          </div>
          ${children.map((child) => this._renderNode(child, depth + 1)).join("")}
        </div>
      </section>`;
  }

  _renderSettingsForm() {
    if (this._dialog?.kind !== "settings") return "";
    return `
      <div class="overlay">
        <form class="dialog" data-form="settings">
          <h2>${this._text("settings")}</h2>
          ${this._dialogError()}
          ${this._numberField("margin", this._text("reserve"), this._config.margin, 0, 0.1)}
          ${this._numberField("interval", this._text("interval"), this._config.interval, 1, 1)}
          ${this._numberField("max_age", this._text("maxAge"), this._config.max_age, 1, 1)}
          ${this._numberField("confirmation_duration_s", this._text("confirmationDuration"), this._config.confirmation_duration_s ?? 10, 1, 1)}
          ${this._numberField("confirmation_timeout_s", this._text("confirmationTimeout"), this._config.confirmation_timeout_s ?? 120, 1, 1)}
          ${this._formActions()}
        </form>
      </div>`;
  }

  _numberField(name, label, value, minimum, step, required = true) {
    return `<label class="field">${this._escape(label)}<input name="${name}" type="number" min="${minimum}" step="${step}" value="${this._escape(value ?? "")}" ${required ? "required" : ""}></label>`;
  }

  _entityOptions(domain) {
    const states = Object.values(this._hass?.states || {})
      .filter((state) => state.entity_id.startsWith(`${domain}.`))
      .sort((left, right) => left.entity_id.localeCompare(right.entity_id));
    return states.map((state) => {
      const label = state.attributes.friendly_name
        ? `${state.attributes.friendly_name} · ${state.entity_id}`
        : state.entity_id;
      return `<option value="${this._escape(state.entity_id)}" label="${this._escape(label)}"></option>`;
    }).join("");
  }

  _entityField(name, label, domain, selected, required = true) {
    const listId = `entity-options-${name}`;
    return `
      <label class="field">${this._escape(label)}
        <input name="${this._escape(name)}" type="text" list="${this._escape(listId)}" value="${this._escape(selected || "")}" placeholder="${this._escape(this._text("entityIdPlaceholder"))}" autocomplete="off" autocapitalize="none" spellcheck="false" ${required ? "required" : ""}>
      </label>
      <datalist id="${this._escape(listId)}">${this._entityOptions(domain)}</datalist>`;
  }

  _renderNodeForm() {
    if (!["node", "child"].includes(this._dialog?.kind)) return "";
    const current = this._dialog.id ? this._node(this._dialog.id) : null;
    const parentId = current?.parent ?? this._dialog.parent ?? "";
    const excluded = current ? this._descendants(current.id) : new Set();
    const parents = this._config.nodes
      .filter((node) => !excluded.has(node.id))
      .map((node) => `<option value="${this._escape(node.id)}" ${node.id === parentId ? "selected" : ""}>${this._escape(this._displayLabel(node))}</option>`)
      .join("");
    const parentChoices = `<option value="" ${parentId ? "" : "selected"}>${this._text("noParent")}</option>${parents}`;
    const fields = ["l1", "l2", "l3"].map((phase) => `
      <div class="phase-fields">
        <h3>${this._text("limit")} ${phase.toUpperCase()}</h3>
        ${this._numberField(`limit_${phase}`, this._text("limit"), current?.limits?.[phase], 0.1, 0.1)}
        ${this._entityField(`sensor_${phase}`, this._text("sensor"), "sensor", current?.sensors?.[phase])}
      </div>`).join("");
    return `
      <div class="overlay">
        <form class="dialog" data-form="node">
          <h2>${current ? this._text("edit") : this._text(parentId ? "childDistribution" : "mainDistribution")}</h2>
          ${this._dialogError()}
          <label class="field">${this._text("nodeName")}<input name="id" value="${this._escape(current?.id || "")}" ${current ? "readonly" : ""} required></label>
          <label class="field">${this._text("displayName")}<input name="display_name" value="${this._escape(this._displayLabel(current || { id: "" }))}"></label>
          <p class="help">${this._text("displayNameHelp")}</p>
          <label class="field">${this._text("parent")}<select name="parent">${parentChoices}</select></label>
          ${fields}
          <p class="help">${this._text("limitHelp")}</p>
          ${this._numberField("max_power_w", this._text("maximumPower"), current?.max_power_w, 1, 1, false)}
          ${this._entityField("power_sensor", this._text("powerSensor"), "sensor", current?.power_sensor, false)}
          <p class="help">${this._text("maximumPowerHelp")}</p>
          <p class="help">${this._text("emptySensors")}</p>
          ${this._formActions()}
        </form>
      </div>`;
  }

  _renderChargerForm() {
    if (!["charger", "edit-charger"].includes(this._dialog?.kind)) return "";
    const current = this._dialog.id
      ? this._config.chargers.find((charger) => charger.id === this._dialog.id)
      : null;
    const selectedNode = current?.node ?? this._dialog.node;
    const nodes = this._config.nodes.map((node) =>
      `<option value="${this._escape(node.id)}" ${(this._chargerDraft?.node || selectedNode) === node.id ? "selected" : ""}>${this._escape(this._displayLabel(node))}</option>`
    ).join("");
    const formValues = this._chargerDraft || {};
    const phases = ["l1", "l2", "l3"].map((phase) => `
      <label class="check-field">
        <input type="checkbox" name="phase_${phase}" value="yes" ${(formValues[`phase_${phase}`] !== undefined ? formValues[`phase_${phase}`] === "yes" : current?.phases.includes(phase) ?? true) ? "checked" : ""}>
        ${this._text("phase")} ${phase.toUpperCase()}
      </label>`).join("");
    const selectedPhases = ["l1", "l2", "l3"].filter((phase) =>
      formValues[`phase_${phase}`] !== undefined
        ? formValues[`phase_${phase}`] === "yes"
        : current?.phases.includes(phase) ?? true
    );
    const sensorFields = selectedPhases.map((phase) =>
      this._entityField(
        `sensor_${phase}`,
        `${this._text("chargerSensor")} ${phase.toUpperCase()}`,
        "sensor",
        formValues[`sensor_${phase}`] || current?.sensors?.[phase]
      )
    ).join("");
    const selectedMode = formValues.mode || current?.mode || "forward";
    const powerSensor = formValues.power_sensor ?? current?.power_sensor ?? "";
    let feedbackSource = formValues.feedback_source || current?.feedback_source || (selectedPhases.length ? "current" : "power");
    if (!selectedPhases.length) feedbackSource = "power";
    if (feedbackSource === "power" && !powerSensor && selectedPhases.length) feedbackSource = "current";
    const feedbackChoices = [];
    if (selectedPhases.length) feedbackChoices.push(`<option value="current" ${feedbackSource === "current" ? "selected" : ""}>${this._text("feedbackCurrent")}</option>`);
    if (powerSensor) feedbackChoices.push(`<option value="power" ${feedbackSource === "power" ? "selected" : ""}>${this._text("feedbackPower")}</option>`);
    const feedbackSourceField = feedbackChoices.length > 1
      ? `<label class="field">${this._text("feedbackSource")}<select name="feedback_source">${feedbackChoices.join("")}</select></label>`
      : `<input type="hidden" name="feedback_source" value="${feedbackSource}"><p class="help">${this._text("feedbackSource")}: ${this._text(feedbackSource === "power" ? "feedbackPower" : "feedbackCurrent")}</p>`;
    const feedbackToleranceName = feedbackSource === "power" ? "feedback_tolerance_w" : "feedback_tolerance_a";
    const feedbackToleranceLabel = this._text(feedbackSource === "power" ? "feedbackTolerancePower" : "feedbackToleranceCurrent");
    const feedbackToleranceDefault = feedbackSource === "power" ? 50 : 0.5;
    const controlType = formValues.control_type || current?.control_type || "none";
    const controlOptions = [
      ["none", "controlNone"],
      ["button", "controlButton"],
      ["select", "controlSelect"],
      ["switch", "controlSwitch"],
    ].map(([value, key]) => `<option value="${value}" ${controlType === value ? "selected" : ""}>${this._text(key)}</option>`).join("");
    const controlFields = controlType === "none"
      ? ""
      : `
          ${this._entityField("pause_entity", this._text("pauseEntity"), controlType, formValues.pause_entity || current?.pause_entity)}
          ${this._entityField("resume_entity", this._text("resumeEntity"), controlType, formValues.resume_entity || current?.resume_entity)}
          ${controlType === "select" ? `
            <label class="field">${this._text("pauseOption")}<input name="pause_option" value="${this._escape(formValues.pause_option ?? current?.pause_option ?? "")}" required></label>
            <label class="field">${this._text("resumeOption")}<input name="resume_option" value="${this._escape(formValues.resume_option ?? current?.resume_option ?? "")}" required></label>
          ` : ""}`;
    return `
      <div class="overlay">
        <form class="dialog" data-form="charger">
          <h2>${current ? this._text("edit") : this._text("charger")}</h2>
          ${this._dialogError()}
          <label class="field">${this._text("chargerName")}<input name="id" value="${this._escape(formValues.id || current?.id || "")}" ${current ? "readonly" : ""} required></label>
          <label class="field">${this._text("displayName")}<input name="display_name" value="${this._escape(formValues.display_name !== undefined ? formValues.display_name : this._displayLabel(current || { id: "" }))}"></label>
          <p class="help">${this._text("displayNameHelp")}</p>
          <label class="field">${this._text("connectedNode")}<select name="node" required>${nodes}</select></label>
          <fieldset class="phase-choice"><legend>${this._text("phases")}</legend>${phases}</fieldset>
          <div class="phase-sensors">${sensorFields || `<p class="help">${this._text("noPhase")}</p>`}</div>
          ${!selectedPhases.length ? this._numberField("phase_switch_threshold_w", this._text("phaseThreshold"), formValues.phase_switch_threshold_w ?? current?.phase_switch_threshold_w ?? 4000, 1, 1) : ""}
          ${this._entityField("power_sensor", this._text("chargerPowerSensor"), "sensor", powerSensor, selectedPhases.length === 0 || feedbackSource === "power")}
          <p class="help">${this._text("chargerPowerSensorHelp")}</p>
          ${feedbackSourceField}
          ${this._numberField(feedbackToleranceName, feedbackToleranceLabel, formValues[feedbackToleranceName] ?? current?.[feedbackToleranceName] ?? feedbackToleranceDefault, 0, 0.1)}
          ${this._numberField("priority", this._text("priority"), formValues.priority ?? current?.priority ?? 1, 0, 1)}
          ${this._numberField("min_amp", this._text("minimum"), formValues.min_amp ?? current?.min_amp ?? 6, 0.1, 0.1)}
          ${this._numberField("max_amp", this._text("maximum"), formValues.max_amp ?? current?.max_amp ?? 16, 0.1, 0.1)}
          <label class="field">${this._text("mode")}
            <select name="mode">
              <option value="forward" ${selectedMode === "forward" ? "selected" : ""}>${this._text("forward")}</option>
              <option value="separate_limit" ${selectedMode === "separate_limit" ? "selected" : ""}>${this._text("separate")}</option>
            </select>
          </label>
          ${this._entityField("output", this._text("currentOutput"), "number", formValues.output || current?.output)}
          ${selectedMode === "separate_limit" ? this._entityField("requested_output", this._text("requestedOutput"), "number", formValues.requested_output || current?.requested_output) : ""}
          <label class="field">${this._text("controlType")}<select name="control_type">${controlOptions}</select></label>
          ${controlFields}
          <p class="help">${this._text("controlHelp")}</p>
          ${this._formActions()}
        </form>
      </div>`;
  }

  _renderBatteryForm() {
    if (!["battery", "edit-battery"].includes(this._dialog?.kind)) return "";
    const current = this._dialog.id
      ? (this._config.batteries || []).find((battery) => battery.id === this._dialog.id)
      : null;
    const values = this._chargerDraft || {};
    const selectedNode = values.node || current?.node || this._dialog.node;
    const nodes = this._config.nodes.map((node) =>
      `<option value="${this._escape(node.id)}" ${selectedNode === node.id ? "selected" : ""}>${this._escape(this._displayLabel(node))}</option>`
    ).join("");
    const phases = ["l1", "l2", "l3"].filter((phase) =>
      values[`phase_${phase}`] !== undefined
        ? values[`phase_${phase}`] === "yes"
        : current?.phases.includes(phase) ?? true
    );
    const phaseFields = ["l1", "l2", "l3"].map((phase) => `
      <label class="check-field">
        <input type="checkbox" name="phase_${phase}" value="yes" ${phases.includes(phase) ? "checked" : ""}>
        ${this._text("phase")} ${phase.toUpperCase()}
      </label>`).join("");
    const sign = Number(values.charge_power_sign ?? current?.charge_power_sign ?? 1);
    const requestSource = values.request_source || current?.request_source || "number";
    const requestFields = requestSource === "eos"
      ? `
          ${this._entityField("instruction_entity", this._text("batteryEosInstruction"), "sensor", values.instruction_entity || current?.instruction_entity)}
          ${this._numberField("instruction_max_age_s", this._text("batteryEosMaxAge"), values.instruction_max_age_s ?? current?.instruction_max_age_s ?? 3600, 1, 1)}`
      : `<p class="help">${this._text("batteryRequestManual")}</p>`;
    return `
      <div class="overlay">
        <form class="dialog" data-form="battery">
          <h2>${current ? this._text("edit") : this._text("battery")}</h2>
          ${this._dialogError()}
          <label class="field">${this._text("batteryName")}<input name="id" value="${this._escape(values.id || current?.id || "")}" ${current ? "readonly" : ""} required></label>
          <label class="field">${this._text("displayName")}<input name="display_name" value="${this._escape(values.display_name !== undefined ? values.display_name : this._displayLabel(current || { id: "" }))}"></label>
          <p class="help">${this._text("displayNameHelp")}</p>
          <label class="field">${this._text("connectedNode")}<select name="node" required>${nodes}</select></label>
          <fieldset class="phase-choice"><legend>${this._text("batteryPhases")}</legend>${phaseFields}</fieldset>
          ${this._entityField("power_sensor", this._text("batteryPowerSensor"), "sensor", values.power_sensor || current?.power_sensor)}
          <label class="field">${this._text("batterySign")}
            <select name="charge_power_sign">
              <option value="1" ${sign === 1 ? "selected" : ""}>${this._text("batteryPositiveCharge")}</option>
              <option value="-1" ${sign === -1 ? "selected" : ""}>${this._text("batteryNegativeCharge")}</option>
            </select>
          </label>
          ${this._numberField("min_charge_power_w", this._text("batteryMinimumPower"), values.min_charge_power_w ?? current?.min_charge_power_w ?? 690, 1, 1)}
          ${this._numberField("max_charge_power_w", this._text("batteryMaximumPower"), values.max_charge_power_w ?? current?.max_charge_power_w ?? 30720, 1, 1)}
          ${this._numberField("feedback_tolerance_w", this._text("batteryTolerance"), values.feedback_tolerance_w ?? current?.feedback_tolerance_w ?? 50, 0, 1)}
          ${this._numberField("priority", this._text("priority"), values.priority ?? current?.priority ?? 1, 0, 1)}
          <label class="field">${this._text("batteryRequestSource")}
            <select name="request_source">
              <option value="number" ${requestSource === "number" ? "selected" : ""}>${this._text("batteryRequestManual")}</option>
              <option value="eos" ${requestSource === "eos" ? "selected" : ""}>${this._text("batteryRequestEos")}</option>
            </select>
          </label>
          ${requestFields}
          ${this._entityField("output", this._text("batteryOutput"), "number", values.output || current?.output)}
          <p class="help">${this._text("batteryHelp")}</p>
          ${this._formActions()}
        </form>
      </div>`;
  }

  _formActions() {
    return `
      <div class="dialog-actions">
        <button type="button" class="secondary-button" data-action="close-dialog">${this._text("cancel")}</button>
        <button type="submit" class="primary-button">${this._text("save")}</button>
      </div>`;
  }

  _render() {
    if (!this.shadowRoot) return;
    const config = this._config || { margin: 1, interval: 5, max_age: 60, nodes: [], chargers: [], batteries: [] };
    const roots = config.nodes.filter((node) => node.parent === null);
    const isOverview = this._view === "overview";
    const tree = this._loading
      ? `<div class="empty-state">${this._text("loading")}</div>`
      : roots.length
        ? roots.map((node) => this._renderNode(node)).join("")
        : `<div class="empty-state">${this._text("noNodes")}</div>`;
    const modal = this._renderSettingsForm()
      || this._renderNodeForm()
      || this._renderChargerForm()
      || this._renderBatteryForm();
    const content = isOverview
      ? this._renderOverview(roots)
      : `
        <section class="intro"><p>${this._text("intro")}</p></section>
        <section class="settings-card">
          <strong>${this._text("settings")}</strong>
          <button class="text-button" data-action="edit-settings">${this._text("edit")}</button>
        </section>
        <div class="top-actions">
          <button class="primary-button" data-action="add-root"><span aria-hidden="true">＋</span> ${this._text("mainDistribution")}</button>
        </div>
        <section class="tree" aria-label="${this._text("title")}">${tree}</section>
        ${this._saving ? `<div class="message" role="status">${this._text("saving")}</div>` : ""}
        ${modal}`;
    const header = `
      <header class="${isOverview ? "overview-header" : "panel-header"}">
        <div class="overview-brand">
          <svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <circle cx="16" cy="7" r="3"></circle><circle cx="7" cy="24" r="3"></circle><circle cx="25" cy="24" r="3"></circle>
            <path d="M16 10v5M14 15 9 21M18 15l5 6"></path>
          </svg>
          <h1>${this._text("title")}</h1>
        </div>
        <button class="header-action" data-action="${isOverview ? "open-setup" : "show-overview"}" aria-label="${this._text(isOverview ? "editSetup" : "showOverview")}" title="${this._text(isOverview ? "editSetup" : "showOverview")}">
          ${isOverview
            ? `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16"></path><circle cx="9" cy="6" r="2" fill="var(--card-background-color,#fff)"></circle><circle cx="15" cy="12" r="2" fill="var(--card-background-color,#fff)"></circle><circle cx="8" cy="18" r="2" fill="var(--card-background-color,#fff)"></circle></svg>`
            : `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m15 18-6-6 6-6"></path></svg>`}
        </button>
      </header>`;
    this.shadowRoot.innerHTML = `
      <style>
        :host { display:block; min-height:100%; color:var(--primary-text-color); background:var(--primary-background-color); font-family:var(--paper-font-body1_-_font-family,Roboto,Noto,sans-serif); }
        * { box-sizing:border-box; }
        .page { width:min(1100px,100%); margin:0 auto; padding:32px 28px 64px; }
        header { display:flex; justify-content:space-between; align-items:center; gap:20px; margin-bottom:22px; }
        h1 { margin:0; font-size:clamp(26px,4vw,36px); letter-spacing:-.03em; }
        h2 { margin:0 0 18px; font-size:22px; }
        h3 { margin:12px 0 8px; font-size:15px; }
        p { line-height:1.55; }
        .intro,.distribution-card,.charger-card,.empty-state,.settings-card { border-radius:14px; }
        .intro { padding:18px 22px; background:var(--card-background-color,#fff); border:1px solid var(--divider-color,#e4e6eb); margin-bottom:16px; }
        .intro p { margin:0; max-width:76ch; }
        .top-actions { display:flex; justify-content:flex-end; margin-bottom:14px; }
        .tree { display:flex; flex-direction:column; gap:12px; }
        .tree-branch { min-width:0; }
        .branch-content { margin:10px 0 0 14px; padding:4px 0 0 18px; border-left:2px solid var(--divider-color,#e4e6eb); display:flex; flex-direction:column; gap:10px; }
        .distribution-card,.charger-card,.settings-card { display:flex; align-items:center; gap:16px; background:var(--card-background-color,#fff); border:1px solid var(--divider-color,#e4e6eb); padding:14px 18px; min-height:66px; }
        .distribution-card { border-radius:12px; }
        .charger-card { background:var(--secondary-background-color,#f3f4f7); border:0; border-radius:13px; margin:4px 0; }
        .distribution-info,.equipment-info { display:flex; align-items:center; justify-content:space-between; gap:20px; flex:1; min-width:0; }
        .distribution-info strong,.equipment-info strong { font-size:17px; overflow-wrap:anywhere; }
        .distribution-info span,.equipment-info span { color:var(--secondary-text-color,#777); font-size:14px; text-align:right; }
        .equipment-info { justify-content:flex-start; flex-direction:column; align-items:flex-start; gap:3px; }
        .equipment-actions { display:flex; align-items:center; gap:8px; }
        button { font:inherit; cursor:pointer; }
        button:disabled { opacity:.45; cursor:not-allowed; }
        .text-button,.icon-button,.add-link,.primary-button,.secondary-button { border:0; background:none; color:var(--primary-color,#03a9f4); }
        .text-button { padding:8px 10px; border-radius:8px; }
        .text-button:hover,.add-link:hover { background:var(--secondary-background-color,#f3f4f7); }
        .icon-button { width:36px; height:36px; border-radius:50%; font-size:23px; line-height:1; }
        .icon-button.danger { color:var(--error-color,#db4437); }
        .charger-symbol { display:grid; place-items:center; width:38px; height:38px; flex:none; border-radius:50%; color:var(--primary-color,#03a9f4); background:var(--primary-background-color,#fff); font-size:23px; }
        .add-actions { display:flex; flex-wrap:wrap; gap:6px 20px; margin:3px 0 8px; }
        .add-link { display:inline-flex; align-items:center; gap:8px; text-align:left; padding:7px 10px; border-radius:8px; color:var(--secondary-text-color,#777); }
        .add-link span { font-size:22px; line-height:1; color:var(--primary-color,#03a9f4); }
        .primary-button,.secondary-button { padding:10px 17px; border:1px solid var(--primary-color,#03a9f4); border-radius:9px; }
        .primary-button { background:var(--primary-color,#03a9f4); color:var(--text-primary-color,#fff); }
        .secondary-button { color:var(--primary-color,#03a9f4); }
        .settings-card { justify-content:space-between; margin-bottom:18px; }
        .empty-state { padding:28px; border:1px dashed var(--divider-color,#bbb); color:var(--secondary-text-color,#777); text-align:center; }
        .empty-note { color:var(--secondary-text-color,#777); margin:2px 0; font-size:14px; }
        .overview-card { max-width:760px; margin:0 auto; overflow:hidden; border-radius:26px; background:var(--card-background-color,#fff); border:1px solid var(--divider-color,#e4e6eb); }
        .overview-header { display:flex; align-items:center; gap:14px; margin:0; padding:24px 28px; border-bottom:1px solid var(--divider-color,#e4e6eb); }
        .panel-header { display:flex; align-items:center; gap:14px; }
        .overview-brand { display:flex; align-items:center; gap:14px; flex:1; min-width:0; }
        .overview-brand svg { width:32px; height:32px; flex:none; color:var(--primary-text-color); }
        .overview-header h1 { margin:0; font-size:25px; letter-spacing:-.02em; }
        .header-action { display:grid; place-items:center; width:42px; height:42px; flex:none; border:0; border-radius:50%; color:var(--primary-text-color); background:transparent; }
        .header-action:hover { background:var(--secondary-background-color,#f3f4f7); }
        .header-action svg { width:26px; height:26px; }
        .overview-content { padding:24px 30px 28px; }
        .overview-node h2 { margin:0 0 14px; font-size:23px; }
        .overview-node.nested { margin:24px 0 0 8px; padding-left:20px; border-left:2px solid var(--divider-color,#e4e6eb); }
        .phase-readings { display:flex; flex-direction:column; gap:12px; }
        .phase-reading { display:grid; grid-template-columns:34px minmax(70px,1fr) minmax(145px,190px); align-items:center; gap:14px; min-height:22px; }
        .phase-name { color:var(--secondary-text-color,#777); font-size:13px; font-weight:600; }
        .phase-meter { height:8px; overflow:hidden; border-radius:8px; background:var(--secondary-background-color,#eceef0); }
        .phase-meter span { display:block; height:100%; border-radius:inherit; background:var(--success-color,#00c853); transition:width .2s ease; }
        .phase-meter span.near { background:var(--warning-color,#ffc107); }
        .phase-meter span.over { background:var(--error-color,#db4437); }
        .phase-meter.export { justify-content:flex-end; }
        .phase-meter span.export { background:var(--info-color,#2196f3); }
        .phase-value { color:var(--secondary-text-color,#778096); text-align:right; white-space:nowrap; font-variant-numeric:tabular-nums; }
        .measurement-error { color:var(--error-color,#db4437); font-size:13px; }
        .overview-children { display:flex; flex-direction:column; gap:14px; }
        .overview-node > .overview-children { margin-top:22px; }
        .overview-charger { display:grid; grid-template-columns:24px minmax(100px,1fr) minmax(220px,auto); align-items:center; gap:8px; color:var(--secondary-text-color,#778096); }
        .charger-arrow { font-size:20px; line-height:1; }
        .overview-charger strong { color:var(--primary-text-color); font-size:17px; }
        .charger-details { display:flex; flex-direction:column; align-items:flex-end; gap:4px; min-width:0; }
        .charger-readings { display:flex; flex-wrap:wrap; justify-content:flex-end; gap:4px 12px; font-variant-numeric:tabular-nums; }
        .allowed-current { color:var(--primary-text-color); font-size:14px; font-weight:600; text-align:right; }
        .charger-control-status { color:var(--secondary-text-color,#778096); font-size:13px; text-align:right; }
        .overlay { position:fixed; z-index:1000; inset:0; display:grid; place-items:center; padding:20px; background:rgba(0,0,0,.42); }
        .dialog { width:min(650px,100%); max-height:90vh; overflow:auto; padding:26px; border-radius:16px; background:var(--card-background-color,#fff); box-shadow:0 18px 60px rgba(0,0,0,.25); }
        .field { display:flex; flex-direction:column; gap:7px; margin:14px 0; font-weight:500; }
        input,select { width:100%; min-height:42px; border:1px solid var(--divider-color,#c9cdd4); border-radius:8px; padding:8px 10px; color:var(--primary-text-color); background:var(--card-background-color,#fff); font:inherit; }
        input:focus,select:focus { outline:2px solid var(--primary-color,#03a9f4); outline-offset:1px; }
        .phase-fields { padding:4px 14px 8px; margin:14px 0; border-left:3px solid var(--primary-color,#03a9f4); background:var(--secondary-background-color,#f7f7f8); }
        .phase-choice { display:flex; flex-wrap:wrap; gap:8px 20px; margin:18px 0; border:1px solid var(--divider-color,#ddd); border-radius:10px; }
        .phase-choice legend { padding:0 6px; }
        .check-field { display:flex; align-items:center; gap:8px; padding:8px 0; }
        .check-field input { width:18px; min-height:18px; }
        .help { color:var(--secondary-text-color,#777); font-size:14px; }
        .dialog-actions { position:sticky; bottom:-26px; display:flex; justify-content:flex-end; gap:10px; padding:18px 0 0; margin-top:22px; background:var(--card-background-color,#fff); }
        .message { margin:10px 0 16px; padding:12px 16px; border-radius:9px; background:var(--secondary-background-color,#f3f4f7); }
        .message.error { color:var(--error-color,#db4437); }
        .message.success { color:var(--success-color,#2e7d32); }
        .visually-hidden { position:absolute; width:1px; height:1px; padding:0; margin:-1px; overflow:hidden; clip:rect(0,0,0,0); white-space:nowrap; border:0; }
        @media(max-width:650px) {
          .page { padding:20px 14px 40px; }
          .overview-card { border-radius:19px; }
          .overview-header { padding:18px 18px; }
          .overview-header h1 { font-size:21px; }
          .overview-content { padding:20px 18px 24px; }
          .overview-node h2 { font-size:20px; }
          .phase-reading { grid-template-columns:30px minmax(32px,1fr) minmax(125px,145px); gap:8px; }
          .phase-value { font-size:13px; }
          .overview-node.nested { margin-left:3px; padding-left:13px; }
          .overview-charger { grid-template-columns:18px minmax(70px,1fr); gap:6px; }
          .charger-details { grid-column:2; align-items:flex-start; }
          .charger-readings { justify-content:flex-start; font-size:13px; }
          .allowed-current { text-align:left; }
          .charger-control-status { text-align:left; }
          .distribution-card,.charger-card { align-items:flex-start; padding:13px; gap:10px; }
          .distribution-info { flex-direction:column; align-items:flex-start; gap:5px; }
          .distribution-info span { text-align:left; }
          .equipment-actions { gap:2px; }
          .text-button { padding:7px 5px; }
          .branch-content { margin-left:5px; padding-left:11px; }
          .dialog { padding:20px; }
        }
      </style>
      <main class="page ${isOverview ? "overview-page" : ""}">
        ${isOverview
          ? `<section class="overview-card" aria-label="${this._text("title")}">${header}${this._error ? `<div class="message error" role="alert">${this._escape(this._error)} <button class="text-button" data-action="retry">${this._text("retry")}</button></div>` : ""}<div class="overview-content">${content}</div></section>`
          : `${header}${!this._dialog && this._error ? `<div class="message error" role="alert">${this._escape(this._error)} <button class="text-button" data-action="retry">${this._text("retry")}</button></div>` : ""}${this._notice ? `<div class="message success" role="status">${this._escape(this._notice)}</div>` : ""}${content}`}
      </main>`;
  }

  _onChange(event) {
    const batteryForm = event.target.closest('form[data-form="battery"]');
    if (batteryForm && event.target.name === "request_source") {
      const values = Object.fromEntries(new FormData(batteryForm).entries());
      for (const phase of ["l1", "l2", "l3"]) {
        values[`phase_${phase}`] = batteryForm.elements.namedItem(`phase_${phase}`).checked ? "yes" : "no";
      }
      this._chargerDraft = { ...this._chargerDraft, ...values };
      this._render();
      return;
    }
    const form = event.target.closest('form[data-form="charger"]');
    if (form && (
      event.target.name.startsWith("phase_")
      || ["mode", "control_type", "feedback_source", "power_sensor"].includes(event.target.name)
    )) {
      const values = Object.fromEntries(new FormData(form).entries());
      for (const phase of ["l1", "l2", "l3"]) {
        values[`phase_${phase}`] = form.elements.namedItem(`phase_${phase}`).checked ? "yes" : "no";
      }
      if (!["l1", "l2", "l3"].some((phase) => values[`phase_${phase}`] === "yes")) {
        values.feedback_source = "power";
      } else if (values.feedback_source === "power" && !values.power_sensor?.trim()) {
        values.feedback_source = "current";
      }
      if (event.target.name === "control_type") {
        values.pause_entity = "";
        values.resume_entity = "";
        values.pause_option = "";
        values.resume_option = "";
      }
      this._chargerDraft = { ...this._chargerDraft, ...values };
      this._render();
    }
  }

  _onClick(event) {
    const button = event.target.closest("[data-action]");
    if (!button || button.disabled) return;
    const { action, id } = button.dataset;
    this._error = "";
    this._notice = "";
    if (action.startsWith("add-") || action.startsWith("edit-") || action === "close-dialog") {
      this._chargerDraft = null;
    }
    if (action === "open-setup") {
      this._view = "editor";
      this._dialog = null;
    }
    if (action === "show-overview") {
      this._view = "overview";
      this._dialog = null;
    }
    if (action === "edit-settings") this._dialog = { kind: "settings" };
    if (action === "add-root") this._dialog = { kind: "node" };
    if (action === "add-child") this._dialog = { kind: "child", parent: id };
    if (action === "edit-node") this._dialog = { kind: "node", id };
    if (action === "add-charger") this._dialog = { kind: "charger", node: id };
    if (action === "edit-charger") this._dialog = { kind: "edit-charger", id };
    if (action === "add-battery") this._dialog = { kind: "battery", node: id };
    if (action === "edit-battery") this._dialog = { kind: "edit-battery", id };
    if (action === "close-dialog") this._dialog = null;
    if (action === "retry") {
      this._loaded = false;
      this._load();
      return;
    }
    if (action === "remove-node") this._removeNode(id);
    if (action === "remove-charger") this._removeCharger(id);
    if (action === "remove-battery") this._removeBattery(id);
    this._render();
  }

  async _onSubmit(event) {
    const form = event.target.closest("form[data-form]");
    if (!form) return;
    event.preventDefault();
    if (!form.reportValidity()) return;
    const values = Object.fromEntries(new FormData(form).entries());
    try {
      const next = structuredClone(this._config);
      if (form.dataset.form === "settings") {
        next.margin = Number(values.margin);
        next.interval = Number(values.interval);
        next.max_age = Number(values.max_age);
        next.confirmation_duration_s = Number(values.confirmation_duration_s);
        next.confirmation_timeout_s = Number(values.confirmation_timeout_s);
        await this._persist(next, this._text("settingsSaved"));
      } else if (form.dataset.form === "node") {
        const current = this._dialog.id ? this._node(this._dialog.id) : null;
        const node = {
          id: current?.id || values.id.trim(),
          display_name: values.display_name.trim(),
          parent: values.parent || null,
          limits: {},
          sensors: {},
        };
        for (const phase of ["l1", "l2", "l3"]) {
          node.limits[phase] = Number(values[`limit_${phase}`]);
          node.sensors[phase] = values[`sensor_${phase}`].trim();
        }
        if (values.max_power_w.trim()) node.max_power_w = Number(values.max_power_w);
        if (values.power_sensor.trim()) node.power_sensor = values.power_sensor.trim();
        const duplicate = next.nodes.some((existing) => existing.id === node.id && existing.id !== current?.id);
        if (duplicate) throw new Error(this._text("duplicateName"));
        if (current) next.nodes[next.nodes.findIndex((item) => item.id === current.id)] = node;
        else next.nodes.push(node);
        await this._persist(next);
      } else if (form.dataset.form === "charger") {
        const current = this._dialog.id
          ? next.chargers.find((charger) => charger.id === this._dialog.id)
          : null;
        const phases = ["l1", "l2", "l3"].filter((phase) => values[`phase_${phase}`] === "yes");
        if (!phases.length && !values.power_sensor.trim()) throw new Error(this._text("noPhase"));
        const minAmp = Number(values.min_amp);
        const maxAmp = Number(values.max_amp);
        if (minAmp > maxAmp) throw new Error(this._text("invalidRange"));
        const charger = {
          id: current?.id || values.id.trim(),
          display_name: values.display_name.trim(),
          node: values.node,
          phases,
          priority: Number(values.priority),
          min_amp: minAmp,
          max_amp: maxAmp,
          sensors: Object.fromEntries(phases.map((phase) => [phase, values[`sensor_${phase}`].trim()])),
          mode: values.mode,
          output: values.output.trim(),
          feedback_source: values.feedback_source,
        };
        if (values.power_sensor.trim()) charger.power_sensor = values.power_sensor.trim();
        if (!phases.length) charger.phase_switch_threshold_w = Number(values.phase_switch_threshold_w);
        if (values.feedback_source === "power") charger.feedback_tolerance_w = Number(values.feedback_tolerance_w);
        else charger.feedback_tolerance_a = Number(values.feedback_tolerance_a);
        if (values.mode === "separate_limit") charger.requested_output = values.requested_output.trim();
        if (values.control_type !== "none") {
          charger.control_type = values.control_type;
          charger.pause_entity = values.pause_entity.trim();
          charger.resume_entity = values.resume_entity.trim();
          if (values.control_type === "select") {
            charger.pause_option = values.pause_option.trim();
            charger.resume_option = values.resume_option.trim();
          }
        }
        const duplicate = next.chargers.some((existing) => existing.id === charger.id && existing.id !== current?.id);
        if (duplicate) throw new Error(this._text("duplicateName"));
        if (current) next.chargers[next.chargers.findIndex((item) => item.id === current.id)] = charger;
        else next.chargers.push(charger);
        await this._persist(next);
      } else if (form.dataset.form === "battery") {
        const batteries = next.batteries || [];
        next.batteries = batteries;
        const current = this._dialog.id
          ? batteries.find((battery) => battery.id === this._dialog.id)
          : null;
        const phases = ["l1", "l2", "l3"].filter((phase) => values[`phase_${phase}`] === "yes");
        if (!phases.length) throw new Error(this._text("noPhase"));
        const minPower = Number(values.min_charge_power_w);
        const maxPower = Number(values.max_charge_power_w);
        if (minPower < 230 * phases.length || minPower > maxPower) {
          throw new Error(this._text("invalidRange"));
        }
        const battery = {
          id: current?.id || values.id.trim(),
          display_name: values.display_name.trim(),
          node: values.node,
          phases,
          power_sensor: values.power_sensor.trim(),
          charge_power_sign: Number(values.charge_power_sign),
          min_charge_power_w: minPower,
          max_charge_power_w: maxPower,
          feedback_tolerance_w: Number(values.feedback_tolerance_w),
          priority: Number(values.priority),
          output: values.output.trim(),
          request_source: values.request_source || "number",
        };
        if (battery.request_source === "eos") {
          battery.instruction_entity = values.instruction_entity.trim();
          battery.instruction_max_age_s = Number(values.instruction_max_age_s);
        }
        const duplicate = [...next.chargers, ...batteries].some(
          (existing) => existing.id === battery.id && existing.id !== current?.id,
        );
        if (duplicate) throw new Error(this._text("duplicateName"));
        if (current) batteries[batteries.findIndex((item) => item.id === current.id)] = battery;
        else batteries.push(battery);
        await this._persist(next);
      }
    } catch (error) {
      this._error = this._displayError(error);
      this._saving = false;
      this._render();
    }
  }

  _removeNode(id) {
    const dependent = this._children(id).length || this._chargers(id).length || this._batteries(id).length;
    if (dependent) {
      this._error = this._text("dependentNode");
      return;
    }
    if (!window.confirm(this._text("deleteNodeConfirm"))) return;
    const next = structuredClone(this._config);
    next.nodes = next.nodes.filter((node) => node.id !== id);
    this._persist(next);
  }

  _removeCharger(id) {
    if (!window.confirm(this._text("deleteChargerConfirm"))) return;
    const next = structuredClone(this._config);
    next.chargers = next.chargers.filter((charger) => charger.id !== id);
    this._persist(next);
  }

  _removeBattery(id) {
    if (!window.confirm(this._text("deleteBatteryConfirm"))) return;
    const next = structuredClone(this._config);
    next.batteries = (next.batteries || []).filter((battery) => battery.id !== id);
    this._persist(next);
  }

  async _persist(config, notice = this._text("saved")) {
    this._saving = true;
    this._error = "";
    this._notice = "";
    this._render();
    try {
      await this._hass.callWS({
        type: "dynamic_load_management/save_setup",
        entry_id: this._entryId,
        config,
      });
      this._config = config;
      this._dialog = null;
      this._chargerDraft = null;
      this._saving = false;
      this._notice = notice;
      this._render();
    } catch (error) {
      this._saving = false;
      this._error = this._displayError(error);
      this._render();
    }
  }
}

if (!customElements.get("dynamic-load-management-panel")) {
  customElements.define("dynamic-load-management-panel", DynamicLoadManagementPanel);
}
