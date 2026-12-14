"""What a finding is and how it is checked.

- ``severity``: :class:`Severity`, the gate's four severities.
- ``finding``: :class:`RawFinding` (as a source raised it) and :class:`Finding` (as it blocks).
- ``thread``: :class:`SourceThread`, a review thread read as one source's finding.
- ``parser``: :class:`FindingParser`, a model's answer validated into raw findings.
- ``text``: :class:`ModelText`, model text escaped for GitHub Markdown.
- ``files``: :class:`HeadFiles`, the PR's files at the head, read once.
- ``verifier``: :class:`FindingVerifier`, a finding checked against the code (quote, claims).
"""
