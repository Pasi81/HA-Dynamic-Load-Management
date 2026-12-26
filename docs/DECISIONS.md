# Architecture Decisions

# V0.7.0

- Remove the direct EOS connection: HA Energy Manager owns EOS communication and writes only requested values to DLM's request numbers. DLM remains the safety/allocation instance and never increases a request.
- Migrate legacy EOS-sourced batteries to the manual request (0 W) instead of failing, so a stale plan can never be reused.

# V0.6.1

- Allow an EOS Home Assistant instruction sensor to replace the manual virtual battery request, without adding vendor-specific device control or changing the writable battery limit output.
- Translate only documented charge modes into requests; treat discharge-only modes as zero charge, apply `operation_mode_factor` only for `FORCED_CHARGE`, optionally cap with `pv_charge_limit_w`, and fail closed for stale, invalid, unavailable, or unknown instructions.
- Keep EOS instruction age separate from physical measurement age and expose accepted instruction details for diagnosis. DLM remains a charge limiter; EOS or the battery manager continues to own operating mode and discharge policy.

# V0.6.0

- Add batteries as separate power-based participants, not as manufacturer-specific chargers. A battery has a virtual W request, a configured existing W number output, selected phases, signed power feedback, and a priority in the existing shared allocator.
- Treat battery charging as the only controlled direction. Normalize signed feedback so charging is positive and discharging is negative; derive balanced phase currents from nominal 230 V and round magnitudes up. Require fresh feedback, keep the existing reduction confirmation interlock, and fail closed on missing/invalid/stale battery power.
- Leave inverter mode, discharge limit, grid charging, and SoC policy to the existing battery management. A successful Home Assistant number service is not physical acknowledgement; only a writable output and suitable feedback can participate, and neither replaces the battery BMS or independent electrical protection.

# V0.5.0

- Keep current-number outputs as the required manufacturer-independent control interface. Add optional per-charger button/select/switch pause and resume actions, using existing Home Assistant entities only; set current before resume and do not resume without an external request at or above minimum current.
- Do not treat successful Home Assistant service calls as physical confirmation. After a commanded reduction, require fresh current or power feedback within the new target plus tolerance for a configurable duration before releasing capacity; keep all increases blocked when feedback is absent, stale, above target, or times out.
- Keep the confirmation interlock in the Home Assistant controller, not the pure allocator. Defaults are 10 seconds of stable confirmation and a 120-second timeout; timeout remains fail-closed and is exposed in status.

# V0.4.0

- Allocate whole-amp minimums first for chargers whose allocation request reaches the minimum, subject to all hierarchical phase and power limits. When all minimums do not fit, grant complete minimums in priority/ID order, then distribute remaining capacity by priority; never issue a positive below-minimum allocation.

# V0.3.1

- Do not require or control an additional charger switch/select entity. Use only current-number outputs and request 0 A for a zero target or controller error; if the number entity rejects zero, report the error and do not send a positive fallback.

# V0.3.0

- Replace charger enable switches with configurable Home Assistant `select` pause/active options. Request pause before changing current-number outputs, never write 0 A or a positive fallback to those outputs, and fail closed without a configured pause mode.
- Calculate maximum available current independently from the current external request and expose it separately from the request-limited target, using the same manufacturer-independent allocator and shared limits.
- Treat each configured distribution phase limit as a hard current ceiling. Do not model temporary overload from circuit-breaker trip curves.

# V0.2.4

- Permit an empty charger phase selection only when a valid power sensor is configured. Infer L1 below a configurable per-charger threshold (default 4,000 W), and L1–L3 at or above it; calculate per-phase measured current from 230 V and round up to whole amperes for conservative load accounting.
- Keep phase inference in the Home Assistant-independent core and expose inferred readings as estimated values in the allowed-current sensor attributes for the panel.

# V0.2.3

- In `separate_limit` mode, compute the independent ceiling from available headroom and `max_amp`, not from the current request. Continue forwarding the request unchanged (capped by `max_amp`) and do not enable a charger for a zero request.
- Keep calculation output distinct from actuator application status. Valid sensor data can produce a known ceiling even when configured output entities are missing or a stop command fails; status remains in error and actuator targets are retried.

# V0.2.2

- Use Home Assistant's `last_reported` rather than `last_updated` for measurement freshness. This recognizes periodic reports where a sensor value is unchanged; expose the same timestamps through the controller status sensor because the frontend state object does not contain `last_reported`.
- Do not synthesize a DLM heartbeat as evidence that a sensor or device is alive. If a device integration does not report unchanged readings, require a genuine device/integration availability signal rather than treating the controller's own activity as sensor liveness.

# V0.2.0

- Add optional hierarchical active-power limits with separate W sensors for each power-limited distribution and its chargers. Subtract valid charger power readings from distribution readings; assume 0 W for invalid charger readings and fail closed on invalid distribution readings.
- Convert a requested ampere target to a nominal watt budget at 230 V per configured active phase, matching evcc's current-to-power model. Treat this as a control estimate, not a physical guarantee; keep existing phase-current limits and document the limitation.

# V0.1.6

- Treat a missing, invalid, or stale charger-current reading as 0 A for allocation and report the fallback in logs and controller status. With valid upstream distribution measurements, this retains the complete measured node load as base load and is conservative; distribution reading errors remain fail-closed.

# V0.1.5

- On controller errors, best-effort set each charger's current output to `min_amp` only when `min_amp` does not exceed the current request. Never send a positive fallback above the request; keep the calculated result unknown and report fallback failures because service calls do not confirm physical current.

# V0.1.4

- Set the default maximum sensor age to 60 seconds for new or missing configuration values while preserving explicitly saved values and allowing shorter configured thresholds.

# V0.1.3

- Display each charger's calculated allowed current from the existing Home Assistant sensor. Identify the sensor through explicit charger ID and measurement-role attributes so the panel does not duplicate allocator logic or depend on a changeable entity ID.
- Treat the displayed value as a controller target only; it is not evidence that the physical charger followed the command.

# V0.1.2

- Use editable text inputs with domain-filtered autocomplete for entity IDs. This supports typing and pasting, while preserving access to saved IDs that are not currently present in Home Assistant's state list.

# V0.1.1

- Allow signed net current on distribution sensors (positive import, negative export), while keeping charger-current measurements nonnegative. Replace the earlier assumption that every current sensor must be nonnegative.
- Do not reject a signed distribution reading solely because total measured charger current exceeds that net value; export can offset charger consumption.

# V0.1.0

- Open the existing Lastmanagement panel on a live, phase-aware current overview and keep topology editing accessible through a header action.
- Display only configured current sensor values and limits in amperes. Do not infer kW from current measurements; identify missing, invalid, and stale sensor values explicitly.

# V0.0.12

- Store editable display names separately from internal topology IDs, so users can rename visible items without changing parent references or charger entity IDs.

# V0.0.9

- Keep the custom panel's Home Assistant webcomponent name identical to the JavaScript custom-element name so the frontend can mount the panel.

# V0.0.8

- Replace the step-based setup manager with an administrator-only custom panel that displays the complete distribution hierarchy and places add/edit/remove actions alongside each item.
- Start new entries with an empty topology so users can build it directly in the panel; allow distributions without chargers and keep the pure allocation engine independent of Home Assistant.

## V0.0.7

- Prefer descriptive setup step titles, field labels and explanations over abbreviations so users can understand configuration choices without prior knowledge of the internal model.

## V0.0.6

- Check out the triggering tag in the release workflow so GitHub CLI can verify it before publishing the versioned release.

## V0.0.5

- Automatically publish GitHub releases for numeric version tags, matching the integration manifest; without a release HACS reports the default-branch commit hash.

## V0.0.4

- Replace manual JSON entry with a step-by-step configuration flow and reuse the same editor in the options flow for later changes and additions.

## V0.0.3

- Bundle integration brand images with the custom integration and display the logo in the project README.

## V0.0.2

- Include the minimal HACS repository metadata so the integration can be installed from HACS as a custom repository.

## V0.0.1

- Use existing Home Assistant entities rather than vendor-specific APIs.
- Treat DLM as a limiter and forwarder, not a charging scheduler.
- Model electrical distribution as a parent hierarchy with per-phase limits.
- Use a JSON configuration form to support arbitrary topologies without a custom frontend.
- Allocate whole amps in priority/ID order; this is deterministic but not fair sharing.
- Require finite current measurements explicitly reported in amperes; do not infer units.
- Stop all chargers before changing allocation. Service calls do not constitute actuator feedback and the implementation does not wait for physical current changes.
