"""Sample features: reviewer features that belong to the note types of a sample (ADR-040).

A plugin applies to every note type; a feature made for the note types a sample designs is a
sample feature instead. The sample's manifest declares it (``"features"``), the Sample Library
hosts it, and the learner switches it on per note type in the library:

* :mod:`.base` — :class:`SampleFeature`, the contract (attach to a scope, detach);
* :mod:`.registry` — :func:`register_sample_feature` and :data:`SAMPLE_FEATURE_REGISTRY`;
* :mod:`.scope` — which note types a feature is on, and its entry for each (pure);
* :mod:`.declarations` — what the installed samples declare, joined with what is stored;
* :mod:`.host` — :class:`SampleFeatureHost`, which attaches and detaches them all;
* :mod:`.thread_view` — Conversation View, the first one;
* :mod:`.study_path` — Study Path, the Interview Prep bundle's (ADR-107).

Importing this package registers every feature.

Modules:

- ``base``: The contract of a sample feature: :class:`SampleFeature` (ADR-040).
- ``declarations``: What the installed samples declare, joined with what is stored:
  :class:`FeatureDeclarations`.
- ``host``: Starting and stopping the sample features: :class:`SampleFeatureHost` (ADR-040).
- ``registry``: Sample-feature self-registration (plugin-local, like Note Maintenance's tasks).
- ``scope``: Which note types a sample feature runs on, and with which settings (pure; ADR-040).
"""

from __future__ import annotations

from omnia.plugins.samples.sample_library.features.base import SampleFeature
from omnia.plugins.samples.sample_library.features.declarations import (
    FeatureDeclarations,
)
from omnia.plugins.samples.sample_library.features.host import SampleFeatureHost
from omnia.plugins.samples.sample_library.features.registry import (
    SAMPLE_FEATURE_REGISTRY,
    register_sample_feature,
    registered_sample_features,
)
from omnia.plugins.samples.sample_library.features.scope import (
    FeatureScope,
    FeatureScopeResolver,
)

# Registered features (each import runs its @register_sample_feature), in the order the library
# lists them: a new one is appended.
from omnia.plugins.samples.sample_library.features.thread_view import (  # isort: skip
    ConversationViewFeature,
)
from omnia.plugins.samples.sample_library.features.study_path import (  # isort: skip
    StudyPathFeature,
)

__all__ = [
    "SAMPLE_FEATURE_REGISTRY",
    "ConversationViewFeature",
    "FeatureDeclarations",
    "FeatureScope",
    "FeatureScopeResolver",
    "SampleFeature",
    "SampleFeatureHost",
    "StudyPathFeature",
    "register_sample_feature",
    "registered_sample_features",
]
