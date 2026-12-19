# Architecture

External request → virtual number → controller → phase-aware allocator → configured Home Assistant entities → charger.

Each node has phase limits, phase measurements and an optional parent. Each charger belongs to one node; its allocation is constrained by that node and every ancestor. Measured EV current for descendant chargers is subtracted from node measurements to estimate non-EV load. A sum of EV measurements greater than a node measurement is rejected as inconsistent. Sensors are not sampled atomically, so this check can also reject valid but temporarily inconsistent readings and cannot detect every stale or incorrect reading. Requests remain logically separate from permitted current.

The pure `core.py` has no Home Assistant dependency. `controller.py` validates topology and readings, invokes the allocator and issues service calls. On changed targets it attempts to stop all chargers before applying outputs. A failed stop prevents subsequent enables; any error triggers further stop attempts. No physical acknowledgement is available. The integration creates requested-current, permitted-current, status and health entities.

The config flow collects controller settings, distributions, chargers, phases and entities in separate steps. Section and add/edit choices are presented as visible lists; descriptions explain each step and field. The options flow uses the same editor to change existing records or add new ones; changes are validated before they replace the saved topology and trigger an integration reload.
