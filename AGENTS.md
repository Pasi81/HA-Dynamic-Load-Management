# Agent Instructions

## Project

Dynamic Load Management for Home Assistant.

## Mandatory Rules

1. Read all project documentation before modifying code.
2. Keep the implementation manufacturer independent.
3. Separate the calculation engine from Home Assistant.
4. Document every feature and architecture decision.
5. Update documentation whenever functionality changes.
6. Update CHANGELOG.md for every change.
7. Increase the version number for every completed change.
8. Never reuse a released version number.
9. Maintain automated tests.
10. Never claim that untested functionality is complete.

## Versioning

Start: V0.0.1. Use patch versions for compatible fixes, minor versions for larger changes, and major versions for breaking interfaces. Update VERSION, manifest.json, README.md and CHANGELOG.md.

## Safety

Safety always has priority over charging performance. Do not increase a requested charging current. Treat unavailable measurements as errors. A Home Assistant service call does not prove that the physical charger implemented the command. Do not remove documented safety limitations.
