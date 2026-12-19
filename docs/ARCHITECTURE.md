# Architecture

External request → virtual number → controller → phase-aware allocator → configured Home Assistant entities → charger.

Each node has phase limits, phase measurements and an optional parent. Each charger belongs to one node; its allocation is constrained by that node and every ancestor. Measured EV current for descendant chargers is subtracted from node measurements to estimate non-EV load. A sum of EV measurements greater than a node measurement is rejected as inconsistent. Sensors are not sampled atomically, so this check can also reject valid but temporarily inconsistent readings and cannot detect every stale or incorrect reading. Requests remain logically separate from permitted current.

The pure `core.py` has no Home Assistant dependency. `controller.py` validates topology and readings, invokes the allocator and issues service calls. On changed targets it attempts to stop all chargers before applying outputs. A failed stop prevents subsequent enables; any error triggers further stop attempts. No physical acknowledgement is available. The integration creates requested-current, permitted-current, status and health entities.

The config flow creates an initially empty entry and registers an administrator-only custom panel. The panel renders the topology as a distribution tree and places add, edit and remove actions beside the corresponding records. Editable display names are separate from stable technical IDs, preserving topology references and charger entity unique IDs. Its WebSocket commands load and validate the full topology; each saved change updates entry options and reloads the integration. A controller starts after at least one valid distribution has been configured; an empty charger list is valid.
