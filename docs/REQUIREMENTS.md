# Requirements

- Receive charging requests from external applications and keep them separate from allocated currents.
- Never forward a charging request above the external request; in separate-limit mode, allow the independent current ceiling to exceed the request while keeping the request unchanged and allocating shared headroom safely.
- Support multiple distributions and chargers, including single- and three-phase configurations.
- Interface through manufacturer-independent Home Assistant sensors, numbers and switches.
- Determine measurement freshness from Home Assistant's last state report, including reports where the sensor value is unchanged.
- Accept signed net-current measurements for electrical distributions (positive import, negative export). For explicitly selected charger phases, use nonnegative charger-current measurements when valid; conservatively use 0 A and report missing, invalid, or stale charger readings.
- Optionally enforce hierarchical maximum active power limits using separate distribution and charger watt sensors, alongside phase-current limits.
- Allow chargers without selected phase-current sensors to infer active phases and conservative per-phase current from a valid watt sensor, using a configurable per-charger single-/three-phase threshold.
- Support direct limited forwarding and separate request/limit outputs.
- Display the complete topology in a custom Home Assistant panel and allow reopening it at any time to edit or extend the topology in place.
- Show live per-phase current measurements against configured limits in the panel, and clearly identify unavailable, invalid, or stale readings.
- Show the controller-calculated maximum allowed current for each charger, clearly separate from measured charger current.
- Do not estimate electrical power from current readings when no power measurement is configured. When a power limit is configured, explicitly use the nominal 230 V-per-phase current-to-power model for requested charger current.
- Allow users to edit distribution and charger display names without changing stable internal IDs or Home Assistant entity IDs.
- Allow entity IDs in setup fields to be typed or pasted, with autocomplete suggestions filtered by entity domain.
- Reject invalid or unavailable distribution measurements and attempt to stop chargers on errors.
- On controller errors, attempt the configured minimum-current output only when it does not exceed the current external request; otherwise do not send a positive fallback.
- Explicitly document safety limitations and do not replace independent electrical protection.
