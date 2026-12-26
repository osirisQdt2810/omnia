"""Rows that show what is set in another place, and lead there: they never set anything.

- ``row``: :class:`Lead`, one row as the page draws it (pure).
- ``values``: :class:`ValueWords`, a stored setting in the words its own form uses (pure).
- ``settings``: :class:`SettingLeads`, the settings of other features a sample feature leans on,
  with their value on one note type.
- ``features``: :class:`FeatureLeads`, the features a sample uses, and those it sets up.

The page draws every one of them alike (``gui/shell/settings/web/04-leads.js``): the name and what
it does, whose it is, what it is now, and **Open**.
"""

from omnia.gui.samples.library.leads.features import FeatureLeads
from omnia.gui.samples.library.leads.row import Lead, LeadTarget, LeadValue
from omnia.gui.samples.library.leads.settings import CardFronts, SettingLeads
from omnia.gui.samples.library.leads.values import ValueWords

__all__ = [
    "CardFronts",
    "FeatureLeads",
    "Lead",
    "LeadTarget",
    "LeadValue",
    "SettingLeads",
    "ValueWords",
]
