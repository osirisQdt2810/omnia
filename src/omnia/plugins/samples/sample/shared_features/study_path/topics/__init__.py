"""Topics: the tag paths a note is about, and what each topic's cards add up to.

Pure: no ``aqt``/``anki`` import.

- ``tags``: :class:`TopicPath` and :class:`TopicParser` (``topic::a::b`` tags, a prefix a group).
- ``tree``: :class:`TopicTree`, each topic's tallies, and its status.
"""

from omnia.plugins.samples.sample.shared_features.study_path.topics.tags import (
    TopicParser,
    TopicPath,
)
from omnia.plugins.samples.sample.shared_features.study_path.topics.tree import (
    TopicStatus,
    TopicTally,
    TopicTree,
)

__all__ = ["TopicParser", "TopicPath", "TopicStatus", "TopicTally", "TopicTree"]
