"""Where each sample feature's settings are drawn: in one place, with whoever owns it (pure).

The interface follows who contains what, as the packages do (CONVENTIONS, "One structure"):

* a feature samples share is drawn once, on the Features pane; the page of a sample using it
  only points there;
* a feature of one sample is drawn on that sample's page alone, never on the Features pane;
* a feature several members of ONE bundle share belongs to the bundle, on its page, and their
  pages point to it.

A bundle that declares a feature itself runs it on settings of the bundle (Study Path: its own
path and map, ADR-128), so its page draws that form whoever else declares the feature, and its
members' pages point to it.

Pure: no Qt and no ``aqt``; read from the catalog's declarations alone.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from omnia.plugins.samples.sample import registered_sample_features

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.plugins.samples.library.catalog import Sample, SampleCatalog
    from omnia.plugins.samples.sample import SampleFeature


class FeaturePlaces:
    """Reads, from what the samples declare, whose page each sample feature is drawn on."""

    def __init__(self, catalog: SampleCatalog) -> None:
        self._catalog = catalog

    def shared(self) -> list[type[SampleFeature]]:
        """The features no single sample owns, in registration order: the Features pane's."""
        return [
            feature
            for feature in registered_sample_features().values()
            if self._owner(feature) is None
        ]

    def home(self, feature: type[SampleFeature], page: Sample) -> Optional[Sample]:
        """The sample on whose page ``feature`` is drawn, as ``page`` sees it.

        ``page`` itself when the form is drawn there, another sample when that one holds it,
        and None when it is on the Features pane.
        """
        around = page if page.is_bundle else self._catalog.bundle_of(page)
        if around is not None and around in self.declaring(feature):
            return around
        return self._owner(feature)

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

    def _owner(self, feature: type[SampleFeature]) -> Optional[Sample]:
        """The one sample ``feature`` belongs to: the only one declaring it, or the bundle all
        that declare it are members of; None when samples share it, or none declares it.
        """
        declaring = self.declaring(feature)
        roots = {
            root.id: root
            for sample in declaring
            for root in (self._catalog.bundle_of(sample) or sample,)
        }
        if len(roots) != 1:
            return None
        return declaring[0] if len(declaring) == 1 else next(iter(roots.values()))
