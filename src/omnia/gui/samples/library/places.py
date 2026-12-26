"""Where each sample feature's settings are drawn: in one place, with whoever owns it (pure).

The interface follows who contains what, as the packages do (CONVENTIONS, "One structure"):

* a feature samples share is drawn once, on the Features pane; the page of a sample using it
  only points there;
* a feature of one sample is drawn on that sample's page alone, never on the Features pane;
* a feature several members of ONE bundle share belongs to the bundle, on its page, and their
  pages point to it;
* a bundle that runs a feature on settings of its own (it declares ``defaults``, ADR-128) has an
  instance of its own: its page draws it, and it shares nothing with the others. A feature
  every sample using it draws that way, or all but one, needs no common place: the one left
  has the feature's own settings to itself.

Pure: no Qt and no ``aqt``; read from the catalog's declarations alone.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from omnia.plugins.samples.sample import (
    FeatureDeclarations,
    registered_sample_features,
)

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.plugins.samples.library.catalog import Sample, SampleCatalog
    from omnia.plugins.samples.sample import SampleFeature


class FeaturePlaces:
    """Reads, from what the samples declare, whose page each sample feature is drawn on."""

    def __init__(self, catalog: SampleCatalog) -> None:
        self._catalog = catalog

    def shared(self) -> list[type[SampleFeature]]:
        """The features whose settings samples share, in registration order: the Features
        pane's."""
        return [
            feature
            for feature in registered_sample_features().values()
            if self.keeper(feature) is None
        ]

    def home(self, feature: type[SampleFeature], page: Sample) -> Optional[Sample]:
        """The sample on whose page ``feature`` is drawn, as ``page`` sees it.

        ``page`` itself when the form is drawn there, another sample when that one holds it,
        and None when it is on the Features pane.
        """
        around = page if page.is_bundle else self._catalog.bundle_of(page)
        if around is not None and self._runs_its_own(feature, around):
            return around
        return self.keeper(feature)

    def owned(self, page: Sample) -> list[type[SampleFeature]]:
        """The features drawn on ``page``, in registration order."""
        return [
            feature
            for feature in registered_sample_features().values()
            if self.home(feature, page) is page
        ]

    def declaring(self, feature: type[SampleFeature]) -> list[Sample]:
        """The samples whose manifest declares ``feature``, in catalog order."""
        return [
            sample
            for sample in self._catalog.samples(include_hidden=True)
            if any(d.feature_id == feature.id for d in sample.manifest.features)
        ]

    def keeper(self, feature: type[SampleFeature]) -> Optional[Sample]:
        """The sample whose page draws ``feature``'s own settings and the entries of the note
        types no bundle speaks for; None when samples share them, or none declares it.

        It is the only one running on them, or the bundle all that do are members of. When
        every bundle using the feature runs its own, the first keeps what is left.
        """
        declaring = self.declaring(feature)
        users = [
            sample
            for sample in declaring
            if not self._runs_its_own(feature, self._root(sample))
        ]
        if not users:
            return self._root(declaring[0]) if declaring else None
        roots = {root.id: root for root in map(self._root, users)}
        if len(roots) != 1:
            return None
        return users[0] if len(users) == 1 else next(iter(roots.values()))

    def _root(self, sample: Sample) -> Sample:
        """The bundle ``sample`` is a member of, else ``sample``."""
        return self._catalog.bundle_of(sample) or sample

    @staticmethod
    def _runs_its_own(feature: type[SampleFeature], sample: Sample) -> bool:
        """Whether ``sample`` is a bundle with settings of its own for ``feature``."""
        return bool(FeatureDeclarations.settings_owner(feature, sample))
