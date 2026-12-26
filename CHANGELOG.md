# Changelog

# V0.7.1

- Bound all charger number writes to the entity's configured minimum and maximum.
- Limit Home Assistant pause/resume and number actions with a 5-second timeout so a failed device action cannot leave DLM locked.
- On safety stops for numbered outputs with a positive minimum, use the minimum current instead of attempting an unsupported zero write.
- Do not write separate-limit external requests back into their virtual requested-current Number entities; this avoids recursive DLM runs and Lock timeouts.

# V0.7.0

### Changed

- Adapt to the HA Energy Manager integration (EM -> EOS -> EM -> DLM -> hardware). Battery charge requests now arrive only through the virtual W number.

### Removed

- Remove the direct Akkudoktor-EOS instruction-sensor request source, its settings, panel fields and diagnostic attribute. Existing EOS-configured batteries migrate to the manual request and start at 0 W until Energy Manager sets a value.

# V0.6.1

### Added

- Accept fresh Akkudoktor-EOS battery instruction sensors as an alternative battery charge-request source. Translate only documented charging modes and limits, reject stale or unsupported instructions fail-closed, and show the parsed EOS instruction in the battery overview.

# V0.6.0

### Added

- Add manufacturer-independent, charge-only battery participants with virtual W charging requests and shared priority allocation against the existing phase-current and power limits.
- Require fresh signed battery power feedback, estimate balanced phase current conservatively at 230 V per selected phase, and keep the reduction-confirmation interlock before reallocating released capacity.
- Add battery configuration and live overview values for measured, maximum-allowed, and currently limited charging power.

# V0.5.0

### Added

- Add optional manufacturer-independent pause/resume actions per charger for existing Home Assistant button, select, or switch entities; current-number output remains the required control interface.
- Add fresh current/power feedback confirmation after reductions. Hold released capacity from redistribution until the measured reduction remains within tolerance for the configured duration; keep increases blocked on missing, stale, above-target, or timed-out feedback.
- Show per-charger action and confirmation state in the live overview, and expose confirmation duration and timeout settings.

# V0.4.0

### Changed

- Allocate each requesting charger's minimum current before assigning remaining phase and power headroom by priority. If all minimums cannot fit, grant complete minimums in priority order and assign 0 A to chargers whose minimum cannot be met.

# V0.3.1

### Changed

- Remove the added charger `select` mode input. Control chargers only through the existing current-number outputs; request 0 A to pause and report when a number entity rejects it, without a positive fallback.

# V0.3.0

### Changed

- Replace charger enable switches with configurable pause/active `select` options; pause before applying targets and do not write zero or fallback currents to number entities.
- Show maximum available current separately from the currently request-limited current and expose both as charger sensors.
- Clarify that per-phase distribution limits are hard circuit safety ceilings, with no assumed temporary overload from breaker curves.

# V0.2.4

### Added

- Infer charger current and phase assignment from a configured power sensor when no charger phases are selected. Use L1 below a configurable per-charger threshold (default 4,000 W), three phases at or above it, and conservatively round inferred phase currents up to whole amperes.
- Show power-derived current readings as estimates in the live overview.

# V0.2.3

### Fixed

- Calculate `separate_limit` ceilings independently of the external request while keeping the request output unchanged and reserving shared phase/power headroom by priority.
- Preserve calculated ceilings when actuator commands fail; report the actuator error separately and retry unapplied targets.

# V0.2.2

### Fixed

- Base sensor freshness on Home Assistant's last state report, so unchanged-but-reported measurements stay usable; expose those timestamps to the panel to keep its stale warnings consistent with the controller.

# V0.2.1

### Fixed

- Show setup validation errors inside the open dialog instead of behind its overlay, and translate power-sensor validation messages in German.

# V0.2.0

### Added

- Add optional per-distribution active-power limits with separate W sensor inputs for distributions and chargers; apply hierarchical watt headroom alongside existing per-phase amp limits.
- Show configured power measurements and limits in the setup panel.
- Convert requested current to a nominal power budget using 230 V per active phase; document that this is a model, not an electrical protection guarantee.

# V0.1.6

### Changed

- Continue calculating charger limits when a charger current sensor is unavailable, invalid, or stale by conservatively treating that measured current as 0 A. Distribution measurements remain mandatory; log and expose the fallback in controller status.

# V0.1.5

### Changed

- On controller errors, attempt to set each charger output to its configured minimum current only when that value does not exceed the current external request.
- Keep the calculated current unknown on errors and report skipped or failed fallback commands; Home Assistant service success does not confirm physical current.

# V0.1.4

### Changed

- Increase the default maximum measurement age to 60 seconds while preserving existing saved values and allowing users to configure shorter intervals.

# V0.1.3

### Added

- Show each wallbox's calculated maximum allowed current in the live overview, using the controller's existing allowed-current sensor.

# V0.1.2

### Changed

- Allow entity IDs in the setup editor to be typed or pasted while retaining domain-filtered autocomplete suggestions.

# V0.1.1

### Changed

- Accept signed net-current readings for distributions, treating negative values as export while keeping charger measurements nonnegative.
- Update the overview to display negative distribution currents and distinguish export in the phase meter.
- Remove the invalid gross-charger-versus-net-distribution comparison from allocation.

# V0.1.0

### Added

- Add a live, phase-aware current overview to the Lastmanagement panel, with distribution limits and charger readings in amperes.
- Refresh displayed values when Home Assistant entity states update; mark unavailable, invalid, and stale measurements explicitly.
- Keep topology editing accessible from the overview and show measured amperes without estimating power in kW.

# V0.0.12

### Added

- Add editable display names for electrical distributions and charging stations while keeping their technical IDs stable.

# V0.0.11

### Fixed

- Fix panel buttons and dynamic form controls by registering event listeners on the shadow root.
- Add a regression test for delegated shadow-root events.

# V0.0.10

### Changed

- Remove the persistent safety warning from the setup panel; retain the full safety guidance in the documentation.

# V0.0.9

### Fixed

- Fix the custom panel element name so Home Assistant can mount the graphical setup interface.
- Add a regression test that checks the Home Assistant registration name matches the JavaScript custom element.

# V0.0.8

### Added

- Custom Home Assistant sidebar panel for building and editing the complete distribution and charger topology in place.
- Contextual add actions, entity pickers filtered by domain, and dynamic charger phase/output fields.
- Allow saving distributions before chargers are configured.

### Changed

- New entries now open with an empty topology and defer controller startup until a distribution is configured.
- Update setup documentation and translations for the graphical panel.

## V0.0.7

### Improved

- Make setup steps clearer with expanded terminology, field guidance and more descriptive choices in German and English.

## V0.0.6

### Fixed

- Check out the tagged repository in the release workflow before creating the GitHub release.
- Add the missing Home Assistant platform stub required to run setup manager tests.

## V0.0.5

### Fixed

- Automatically publish GitHub releases from version tags so HACS can show the semantic version instead of a commit hash.

## V0.0.4

### Added

- Step-by-step setup manager for controller settings, distributions, and chargers.
- Reusable options flow to edit existing setup and add distributions or chargers.

## V0.0.3

### Added

- Integration logo and icon assets for Home Assistant and the project README.

## V0.0.2

### Added

- HACS repository metadata and custom-repository installation instructions.

## V0.0.1

### Added

- Experimental Home Assistant integration with JSON configuration and diagnostics.
- Phase-aware priority allocation across cascaded distribution nodes.
- Virtual requests, direct forwarding and separate limit outputs.
- Basic input validation, stop attempts on errors and isolated automated tests.
- German and English configuration translations and project documentation.

### Known limitations

- No verified physical actuator acknowledgement or hardware watchdog.
- No complete handling of delayed physical current changes, ramping or pause timing.
- No automatic phase switching or graphical topology editor.
- No real Home Assistant integration or hardware tests.
- Not a certified electrical protection device; experimental use only.
