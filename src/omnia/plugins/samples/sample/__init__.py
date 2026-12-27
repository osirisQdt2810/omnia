"""What samples are made of: the sample features, and one subpackage per sample that has some.

A sample feature is a reviewer feature that belongs to the note types of a sample (ADR-040).

A plugin applies to every note type; a feature made for the note types a sample designs is a
sample feature instead. The sample's manifest declares it (``"features"``), the Sample Library
hosts it, and the learner switches it on per note type in the library:

* :mod:`.feature` — :class:`SampleFeature`, the contract (attach to a scope, detach);
* :mod:`.elsewhere` — a setting of another feature one leans on, declared to be shown (pure);
* :mod:`.registry` — :func:`register_sample_feature` and :data:`SAMPLE_FEATURE_REGISTRY`;
* :mod:`.page_facts` — a feature's settings on the card's page;
* :mod:`.scope` — which note types a feature is on, and its entry for each (pure);
* :mod:`.declarations` — what the installed samples declare, joined with what is stored;
* :mod:`.host` — :class:`SampleFeatureHost`, which attaches and detaches them all;
* :mod:`.shared_features` — the features more than one sample declares: Study Path (ADR-107),
  Conversation View (the first sample feature), Step-through, Idea by Idea and Teacher's Note;
* :mod:`.interview_prep` — the Interview Prep bundle's: the merge of old Interview Speaking notes;
* :mod:`.ankivocabulary` — the AnkiVocabulary sample's: Answer wordweb by voice (ADR-124);
* :mod:`.ielts` — the IELTS samples': Band Estimate (ADR-145), Target Band and the exam markup;
* :mod:`.movie_listening` — the Movie Listening sample's: Add a Film (ADR-151), Scene Player,
  Shadowing, Scene
  Quiz and Scene Chat;
* :mod:`.dictation_notebook` — the Dictation Notebook sample's: Tape & Notebook and Add Tapes.

The modules here are shared by every sample; what one sample owns lives in its own subpackage,
a bundle's members with the bundle, and what two samples declare in
``shared_features`` (ADR-108). A sample with no Python of its own has none.

Importing this package registers every feature.

Modules:

- ``feature``: The contract of a sample feature: :class:`SampleFeature` (ADR-040).
- ``elsewhere``: A setting of another feature a sample feature leans on: :class:`SettingElsewhere`.
- ``declarations``: What the installed samples declare, joined with what is stored:
  :class:`FeatureDeclarations`.
- ``host``: Starting and stopping the sample features: :class:`SampleFeatureHost` (ADR-040).
- ``page_facts``: What a card's page is told before its scripts run: :class:`PageFacts`.
- ``registry``: Sample-feature self-registration (plugin-local, like Note Maintenance's tasks).
- ``scope``: Which note types a sample feature runs on, and with which settings (pure; ADR-040).
"""

from __future__ import annotations

from omnia.plugins.samples.sample.declarations import (
    FeatureDeclarations,
)
from omnia.plugins.samples.sample.feature import SampleFeature
from omnia.plugins.samples.sample.host import SampleFeatureHost
from omnia.plugins.samples.sample.registry import (
    SAMPLE_FEATURE_REGISTRY,
    register_sample_feature,
    registered_sample_features,
)
from omnia.plugins.samples.sample.scope import (
    FeatureScope,
    FeatureScopeResolver,
)

# Registered features (each import runs its @register_sample_feature), in the order the library
# lists them: a new one is appended.
from omnia.plugins.samples.sample.shared_features.conversation_view import (  # isort: skip
    ConversationViewFeature,
)
from omnia.plugins.samples.sample.shared_features.study_path import (  # isort: skip
    StudyPathFeature,
)
from omnia.plugins.samples.sample.shared_features.step_through import (  # isort: skip
    StepThroughFeature,
)
from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice import (  # isort: skip
    WordwebVoiceFeature,
)
from omnia.plugins.samples.sample.ielts.band_estimate import (  # isort: skip
    BandEstimateFeature,
)
from omnia.plugins.samples.sample.movie_listening.add_film import (  # isort: skip
    AddFilmFeature,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk import (  # isort: skip
    LessonWalkFeature,
)
from omnia.plugins.samples.sample.shared_features.teacher_note import (  # isort: skip
    TeacherNoteFeature,
)
from omnia.plugins.samples.sample.ielts.target_band import (  # isort: skip
    TargetBandFeature,
)
from omnia.plugins.samples.sample.movie_listening.player import (  # isort: skip
    ScenePlayerFeature,
)
from omnia.plugins.samples.sample.movie_listening.shadowing import (  # isort: skip
    SceneShadowingFeature,
)
from omnia.plugins.samples.sample.movie_listening.quiz import (  # isort: skip
    SceneQuizFeature,
)
from omnia.plugins.samples.sample.movie_listening.chat import (  # isort: skip
    SceneChatFeature,
)
from omnia.plugins.samples.sample.dictation_notebook.tape import (  # isort: skip
    TapeNotebookFeature,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes import (  # isort: skip
    AddTapesFeature,
)

__all__ = [
    "SAMPLE_FEATURE_REGISTRY",
    "AddFilmFeature",
    "AddTapesFeature",
    "BandEstimateFeature",
    "ConversationViewFeature",
    "FeatureDeclarations",
    "FeatureScope",
    "FeatureScopeResolver",
    "LessonWalkFeature",
    "SampleFeature",
    "SampleFeatureHost",
    "SceneChatFeature",
    "ScenePlayerFeature",
    "SceneQuizFeature",
    "SceneShadowingFeature",
    "StepThroughFeature",
    "StudyPathFeature",
    "TapeNotebookFeature",
    "TargetBandFeature",
    "TeacherNoteFeature",
    "WordwebVoiceFeature",
    "register_sample_feature",
    "registered_sample_features",
]
