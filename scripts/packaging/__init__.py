"""Packaging the add-on: the ``.ankiaddon`` build, the local Anki install, the vendored deps.

- ``build_addon``: :class:`AddonBuilder`, ``src/omnia`` plus the repo-root data, zipped.
- ``install_addon``: :class:`AddonInstaller`, the add-on assembled into ``addons21/omnia``.
- ``anki_folders``: :class:`AnkiFolders`, where this machine's Anki keeps its add-ons.
- ``folder_links``: :class:`FolderLinks`, symlinks, junctions and their fallbacks.
- ``vendor_deps``: :class:`DependencyVendor`, ``requirements-vendor.txt`` into ``vendor/``.
- ``contract_vendor``: :class:`ContractVendor`, omnia-infer's API contract copied out of its
  pinned tag into ``vendor/``.
"""
