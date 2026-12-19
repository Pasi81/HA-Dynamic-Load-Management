# Architecture Decisions

## V0.0.2

- Include the minimal HACS repository metadata so the integration can be installed from HACS as a custom repository.

## V0.0.1

- Use existing Home Assistant entities rather than vendor-specific APIs.
- Treat DLM as a limiter and forwarder, not a charging scheduler.
- Model electrical distribution as a parent hierarchy with per-phase limits.
- Use a JSON configuration form to support arbitrary topologies without a custom frontend.
- Allocate whole amps in priority/ID order; this is deterministic but not fair sharing.
- Require nonnegative current measurements explicitly reported in amperes; do not infer units.
- Stop all chargers before changing allocation. Service calls do not constitute actuator feedback and the implementation does not wait for physical current changes.
