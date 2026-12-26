"""Working on a clone: bring it up to a running add-on, run the suite, shoot the guides' pictures.

- ``sync_to_anki``: :class:`CloneSync`, a fresh clone checked, vendored and installed.
- ``run_tests.sh``: the project's one test invocation, shared by both CI workflows.
- ``guide_shots``: the user guides' screenshots, taken from a real Anki on a throwaway profile.
- ``private_denylist``: :class:`PrivateDenylist`, the pre-commit hook that keeps the maintainer's
  private words (a git-ignored list) out of a commit.
- ``tech_debt_touched``: :class:`TechDebtTouched`, the open Tech debt items in the files this
  branch changes, printed before a push.
- ``pronunciations``: :class:`PronunciationPack`, CMUdict packed into the add-on's dictionary.
- ``sample_blocks``: :class:`SampleBlocks`, the script and style blocks samples share, written
  once under ``docs/samples/shared`` and copied into each sample's document.
"""
