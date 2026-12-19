# Requirements

- Receive charging requests from external applications and keep them separate from allocated currents.
- Never allocate more than requested; apply phase-specific limits to every ancestor node.
- Support multiple distributions and chargers, including single- and three-phase configurations.
- Interface through manufacturer-independent Home Assistant sensors, numbers and switches.
- Support direct limited forwarding and separate request/limit outputs.
- Collect setup through a step-by-step Home Assistant flow and allow reopening it to edit or extend the topology.
- Reject invalid or unavailable measurements and attempt to stop chargers on errors.
- Explicitly document safety limitations and do not replace independent electrical protection.
