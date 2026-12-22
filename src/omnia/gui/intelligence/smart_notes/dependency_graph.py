"""The Smart Notes page's dependency graph: its nodes and edges, and the cycle a config would make."""

from __future__ import annotations

from omnia.core.language.i18n import message_of, t
from omnia.plugins.intelligence.smart_notes.config import (
    SmartNotesNoteTypeConfig,
)


class DependencyGraphPayload:
    """The graph view's data for one note type's config (pure)."""

    @staticmethod
    def cycle_error_for_config(config: SmartNotesNoteTypeConfig) -> str:
        """Return a user-facing message if ``config``'s HARD dependencies form a cycle, else ``""``.

        The persistence backstop for the graph→prompt sync (Feature 2): the client-side
        ``would_create_cycle`` precheck on Apply is complete given a fresh graph, but a cyclic
        prompt+deps could still land in a row via any bug / stale graph. The save path calls this so a
        deadlocking config is never persisted. Pure: builds the effective :class:`FieldGraph` and runs
        its :meth:`~omnia.plugins.intelligence.smart_notes.engine.dependencies.graph.FieldGraph.validate_acyclic`
        guard, which considers only HARD edges — a soft cycle (two fields that optionally reference
        each other) is generatable and must NOT block saving. Unit-tests headless.

        Args:
            config: The note type's smart-notes config (with each field's ``depends_on``).

        Returns:
            A ready-to-show error string when the HARD edges form a cycle, or ``""`` otherwise.
        """
        from omnia.plugins.intelligence.smart_notes.engine.dependencies.graph import (
            FieldGraph,
        )
        from omnia.plugins.intelligence.smart_notes.engine.dependencies.ordering import (
            SmartNotesCycleError,
        )

        try:
            FieldGraph.from_config(config).validate_acyclic()
        except SmartNotesCycleError as exc:
            return t(
                "Can't save — the field dependencies form a cycle: {cycle}.",
                "Không lưu được — các phụ thuộc giữa field tạo thành vòng: {cycle}.",
                cycle=message_of(exc),
            )
        return ""

    @staticmethod
    def graph_payload(config: SmartNotesNoteTypeConfig) -> dict[str, object]:
        """Build the field dependency graph payload (nodes + edges + geometry) the canvas renders.

        Computes the effective graph for ``config`` (:meth:`FieldGraph.from_config`), the
        deterministic layered layout (:meth:`FieldGraph.laid_out`, for the integer ``column``/``row``
        kept for back-compat), and the balanced grid-wrapped pixel geometry
        (:meth:`FieldGraph.flow_layout`), then serializes them for the page. Layout is the single
        source of truth — always computed in Python so the JS never re-implements longest-path; the
        page prefers each node's pixel ``x``/``y`` and frames the canvas from ``bounds``.

        Args:
            config: The note type's smart-notes config (with each field's ``depends_on``).

        A field the user has moved (:attr:`config.node_positions`) overrides its flow ``x``/``y``
        (case-insensitive on the field name); ``bounds`` is then re-grown to include every override
        and ``node_positions`` echoes the (original-case) pinned map so the canvas can seed which
        nodes are user-pinned. Each node also carries ``locked`` (its field's ``prompt_locked``) and
        ``enabled`` (its Generate toggle) — the base node and any unknown field are ``False`` — so the
        canvas can badge/guard locked fields and highlight/toggle the ones that will be generated.

        Returns:
            ``{"nodes": [{name, is_base, generatable, locked, enabled, applies_when, column, row, x, y,
            w, h, lane}, ...],
            "edges": [{src, dst, kind, derived, from_tool, cycle}, ...], "bounds": {width, height},
            "node_positions": {name: [x, y]}, "has_cycle": bool}``. ``cycle`` flags an edge that lies
            on a dependency loop and ``has_cycle`` is True when any do — the canvas highlights them and
            warns, but the graph still lays out (generation/save reject cycles separately).
        """
        from omnia.plugins.intelligence.smart_notes.engine.dependencies.graph import (
            _PAD,
            FieldGraph,
        )

        graph = FieldGraph.from_config(config)
        laid = graph.laid_out()
        flow = graph.flow_layout()
        geometry = {layout.name: layout for layout in flow.nodes}
        cycle_keys = graph.cycle_edge_keys()
        # Case-insensitive user-pinned position overrides ({name_lower: (x, y)}), plus the
        # original-case echo the page seeds from.
        overrides: dict[str, tuple[float, float]] = {}
        pinned: dict[str, list[float]] = {}
        for name, value in config.node_positions.items():
            if isinstance(value, (list, tuple)) and len(value) == 2:
                overrides[name.strip().lower()] = (float(value[0]), float(value[1]))
                pinned[name] = [float(value[0]), float(value[1])]

        nodes: list[dict[str, object]] = []
        locked_by_field = {
            field.field.strip().lower(): field.prompt_locked for field in config.fields
        }
        enabled_by_field = {
            field.field.strip().lower(): field.enabled for field in config.fields
        }
        condition_by_field = {
            field.field.strip().lower(): field.applies_when for field in config.fields
        }
        max_right = 0.0
        max_bottom = 0.0
        for node in laid.nodes:
            layout = geometry[node.name]
            override = overrides.get(node.name.strip().lower())
            x = override[0] if override else layout.x
            y = override[1] if override else layout.y
            max_right = max(max_right, x + layout.w)
            max_bottom = max(max_bottom, y + layout.h)
            nodes.append(
                {
                    "name": node.name,
                    "is_base": node.is_base,
                    "generatable": node.generatable,
                    "locked": locked_by_field.get(node.name.strip().lower(), False),
                    "enabled": enabled_by_field.get(node.name.strip().lower(), False),
                    # The field a note must fill for the row to apply ("": every note), so the
                    # gen-order preview passes over a row its seed is not meant for, as the run does.
                    "applies_when": condition_by_field.get(
                        node.name.strip().lower(), ""
                    ),
                    "column": node.column,
                    "row": node.row,
                    "x": x,
                    "y": y,
                    "w": layout.w,
                    "h": layout.h,
                    "lane": layout.lane,
                }
            )

        return {
            "nodes": nodes,
            "edges": [
                {
                    "src": edge.src,
                    "dst": edge.dst,
                    "kind": edge.kind,
                    "derived": edge.derived,
                    # Whether this edge would actually hold generation back. Narrower than
                    # `kind == "hard"`, and the gen-order preview must use THIS — see GraphEdge.
                    "blocks": edge.blocks,
                    "from_tool": edge.from_tool,
                    "cycle": (edge.src.strip().lower(), edge.dst.strip().lower())
                    in cycle_keys,
                }
                for edge in laid.edges
            ],
            "bounds": {
                "width": max(1.0, max(flow.width, max_right + _PAD)),
                "height": max(1.0, max(flow.height, max_bottom + _PAD)),
            },
            "node_positions": pinned,
            "has_cycle": bool(cycle_keys),
        }
