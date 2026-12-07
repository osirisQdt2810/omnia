"""What every component is built with (a group of packages, no module of its own).

- ``sections``: the settings sections and the two kinds of component that belong to one
  (ADR-063);
- ``services``: capabilities one component publishes by name for another (ADR-019);
- ``config``: typed config, its repository and its storage (ADR-006);
- ``logs``: the add-on's logger, crash diagnostics and run capture.

The ``__init__`` holds this docstring only: an import here would run on every import below it.
"""
