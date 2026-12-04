############################################################
#
# Neural Compiler: Compiling scheme into composable and
#                  differentiable neural network representations
#
# visualize.py: Deterministic visualization of every compiler stage
#               (AST, ANF, compute graph with values, instructions)
#
# Sergio Quiroga Sandoval
# Universidad Nacional de Colombia
#
############################################################

"""Deterministic visualization of the compiler pipeline.

The compiler turns one Scheme expression into a PyTorch module through four
intermediate forms. This module draws each of them:

  stage          object it reads                  drawn as
  -------------  -------------------------------  ---------------------------
  ``ast``        ``parse(source)``                tree
  ``anf``        ``to_anf(ast)``                  tree
  ``anf_tco``    ``optimize_tco(anf)``            tree
  ``graph``      ``build_graph(anf_tco)``         dataflow DAG (+ subgraphs)
  ``instructions`` ``DirectModule(graph)``        slot listing

Every stage is first converted to a small, renderer-independent
``Diagram`` (nodes, edges, clusters). A diagram is rendered as plain text
(``to_text``), as Graphviz DOT source (``to_dot``), or as an image through the
Graphviz ``dot`` program (``render``).

Determinism. The same source and inputs always produce byte-identical text
and DOT output:

* node ids are assigned by a fixed traversal (pre-order for trees, node id
  order for graphs), never by ``id()`` or hashing;
* compiler-generated names that embed memory addresses
  (``__const_140289957884496``) are never shown;
* numbers are formatted with a fixed precision (``format_value``);
* DOT attributes are written in sorted order.

Usage::

    from neural_compiler.visualize import trace, to_text, to_dot, render

    t = trace("(* (+ x 1) (- y 2))", inputs={"x": 4.0, "y": 7.0})
    print(to_text(t.ast_diagram))
    render(to_dot(t.graph_diagram), "graph.svg")
    print(t.instruction_listing)

Command line::

    python -m neural_compiler.visualize "(* (+ x 1) (- y 2))" -i x=4 -i y=7
    python -m neural_compiler.visualize "(+ x 1)" --stage ast -f dot -o ast.dot
    python -m neural_compiler.visualize "(+ x 1)" -i x=2 --output-dir out/ -f svg
"""

from __future__ import annotations

import argparse
import math
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from neural_compiler.parser import parse
from neural_compiler.parser.ast_nodes import (
    PRIMITIVES,
    ASTNode,
    App,
    Const,
    If,
    Lambda,
    Let,
    Letrec,
    Loop,
    Recur,
    Var,
)
from neural_compiler.anf import to_anf
from neural_compiler.anf.anf_nodes import (
    ANFApp,
    ANFConst,
    ANFIf,
    ANFLambda,
    ANFLet,
    ANFLetrec,
    ANFLoop,
    ANFNode,
    ANFRecur,
    ANFVar,
)
from neural_compiler.anf.tco import optimize_tco
from neural_compiler.graph import build_graph, ComputeGraph

__all__ = [
    "STAGES",
    "VizNode",
    "VizEdge",
    "VizCluster",
    "Diagram",
    "Trace",
    "format_value",
    "ast_diagram",
    "anf_diagram",
    "anf_source",
    "graph_diagram",
    "graph_values",
    "instruction_listing",
    "to_text",
    "to_dot",
    "render",
    "free_variables",
    "trace",
    "write_pipeline",
    "main",
]

STAGES = ("ast", "anf", "anf_tco", "graph", "instructions")

# Binary operators that read the same in either order; edges into them are
# not numbered. Every other multi-input operation gets numbered edges so that
# (- a b) and (- b a) never look the same.
_COMMUTATIVE = {"+", "*", "min", "max", "=", "and", "or", "dot"}

# Operators printed infix in the instruction listing.
_INFIX = {"+", "-", "*", "/", "=", "<", ">", "<=", ">="}

# Comparisons are parenthesized in the listing: slot[3] = (slot[0] = slot[2]).
_COMPARISON = {"=", "<", ">", "<=", ">="}

# Compiler-generated names that embed id() and therefore change between runs.
_UNSTABLE_NAME = re.compile(r"^__(const|op|if|loop|recur|call_\w+)_\d+$")

# Fill colors per node kind. One palette for every stage, so the same kind of
# thing looks the same in the AST, the ANF and the graph.
_STYLE: dict[str, dict[str, str]] = {
    "const": {"shape": "ellipse", "fillcolor": "#eeeeee"},
    "var": {"shape": "ellipse", "fillcolor": "#dbe9f6"},
    "input": {"shape": "ellipse", "fillcolor": "#dbe9f6"},
    "param": {"shape": "ellipse", "fillcolor": "#dbe9f6"},
    "prim": {"shape": "box", "fillcolor": "#fff2cc"},
    "control": {"shape": "box", "fillcolor": "#d9ead3"},
    "binding": {"shape": "box", "fillcolor": "#ead1dc"},
    "call": {"shape": "box", "fillcolor": "#e1d5e7"},
}


# ---------------------------------------------------------------------------
# Renderer-independent diagram model
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class VizNode:
    """One box or ellipse of a diagram.

    ``label`` is the main text, ``detail`` an optional second line (a
    variable name or a value). ``kind`` selects the style (see ``_STYLE``).
    """

    id: str
    label: str
    kind: str
    detail: str = ""
    is_root: bool = False


@dataclass(frozen=True)
class VizEdge:
    """A directed edge. For trees: parent -> child. For graphs: producer ->
    consumer, the direction in which values flow."""

    src: str
    dst: str
    label: str = ""
    dashed: bool = False


@dataclass(frozen=True)
class VizCluster:
    """A named group of nodes (a loop body or a recursive function)."""

    id: str
    label: str
    node_ids: tuple[str, ...]


@dataclass(frozen=True)
class Diagram:
    """A drawable stage. ``layout`` is ``"tree"`` or ``"dag"``."""

    title: str
    layout: str
    nodes: tuple[VizNode, ...]
    edges: tuple[VizEdge, ...]
    clusters: tuple[VizCluster, ...] = ()

    def node(self, node_id: str) -> VizNode:
        for n in self.nodes:
            if n.id == node_id:
                return n
        raise KeyError(node_id)

    def children(self, node_id: str) -> list[VizEdge]:
        return [e for e in self.edges if e.src == node_id and not e.dashed]


def format_value(value: Any) -> str:
    """Format a constant or a computed value with fixed precision.

    Scalars use 6 significant digits; vectors are shown in full up to 6
    entries; larger tensors are shown by shape. Booleans use Scheme syntax.
    """
    if isinstance(value, bool):
        return "#t" if value else "#f"
    if hasattr(value, "detach"):  # torch.Tensor
        t = value.detach().cpu()
        if t.dim() == 0 or t.numel() == 1:
            return format_value(float(t.reshape(-1)[0].item()))
        if t.dim() == 1 and t.numel() <= 6:
            return "[" + ", ".join(format_value(float(x)) for x in t.tolist()) + "]"
        return "tensor " + "×".join(str(s) for s in t.shape)
    if isinstance(value, (int, float)):
        v = float(value)
        if math.isnan(v):
            return "nan"
        if math.isinf(v):
            return "inf" if v > 0 else "-inf"
        if v == 0:
            return "0"  # also normalizes -0.0
        return f"{v:.6g}"
    return str(value)


class _Builder:
    """Collects nodes and edges with sequential, deterministic ids."""

    def __init__(self, prefix: str = "n") -> None:
        self.prefix = prefix
        self.nodes: list[VizNode] = []
        self.edges: list[VizEdge] = []
        self._count = 0

    def add(self, label: str, kind: str, detail: str = "") -> str:
        node_id = f"{self.prefix}{self._count}"
        self._count += 1
        self.nodes.append(VizNode(node_id, label, kind, detail))
        return node_id

    def link(self, src: str, dst: str, label: str = "", dashed: bool = False) -> None:
        self.edges.append(VizEdge(src, dst, label, dashed))

    def mark_root(self, node_id: str) -> None:
        self.nodes = [
            VizNode(n.id, n.label, n.kind, n.detail, True) if n.id == node_id else n
            for n in self.nodes
        ]


# ---------------------------------------------------------------------------
# Stage 1: AST
# ---------------------------------------------------------------------------


def ast_diagram(ast: ASTNode, title: str = "AST") -> Diagram:
    """Draw a parsed expression as a tree (parent -> child, pre-order ids).

    Applications of primitives are labeled with the operator itself; calls to
    user functions are labeled ``call f``. Binding forms (``let``, ``loop``,
    ``letrec``) get one edge per binding, labeled ``name =``, plus a ``body``
    edge, so the scope of each name is visible.
    """
    b = _Builder()

    def visit(node: ASTNode) -> str:
        if isinstance(node, Const):
            return b.add(format_value(node.value), "const")
        if isinstance(node, Var):
            return b.add(node.name, "var")
        if isinstance(node, App):
            if isinstance(node.func, Var) and node.func.name in PRIMITIVES:
                me = b.add(node.func.name, "prim")
            elif isinstance(node.func, Var):
                me = b.add(f"call {node.func.name}", "call")
            else:
                me = b.add("apply", "call")
                b.link(me, visit(node.func), "function")
            _link_args(b, me, [visit(a) for a in node.args], node.func)
            return me
        if isinstance(node, If):
            me = b.add("if", "control")
            b.link(me, visit(node.test), "test")
            b.link(me, visit(node.then_), "then")
            b.link(me, visit(node.else_), "else")
            return me
        if isinstance(node, Lambda):
            me = b.add("lambda", "control", "(" + " ".join(node.params) + ")")
            b.link(me, visit(node.body), "body")
            return me
        if isinstance(node, (Let, Loop, Letrec)):
            word = {Let: "let", Loop: "loop", Letrec: "letrec"}[type(node)]
            me = b.add(word, "control")
            for name, rhs in node.bindings:
                b.link(me, visit(rhs), f"{name} =")
            b.link(me, visit(node.body), "body")
            return me
        if isinstance(node, Recur):
            me = b.add("recur", "control")
            _link_args(b, me, [visit(a) for a in node.args], None)
            return me
        raise TypeError(f"Unknown AST node: {type(node).__name__}")

    b.mark_root(visit(ast))
    return Diagram(title, "tree", tuple(b.nodes), tuple(b.edges))


def _link_args(b: _Builder, parent: str, child_ids: list[str], func: Any) -> None:
    """Link argument subtrees in order. Arguments of non-commutative
    operations are numbered (1, 2, ...)."""
    name = getattr(func, "name", None)
    numbered = len(child_ids) > 1 and name not in _COMMUTATIVE
    for i, cid in enumerate(child_ids):
        b.link(parent, cid, str(i + 1) if numbered else "")


# ---------------------------------------------------------------------------
# Stage 2: ANF (before and after tail-call optimization)
# ---------------------------------------------------------------------------


def anf_diagram(anf: ANFNode, title: str = "ANF") -> Diagram:
    """Draw an ANF term as a tree.

    In ANF every ``let`` binds exactly one operation, so the tree is mostly a
    chain of ``let`` nodes: the ``value`` edge leads to the bound operation and
    the ``in`` edge to the rest of the program.
    """
    b = _Builder()

    def visit(node: ANFNode) -> str:
        if isinstance(node, ANFConst):
            return b.add(format_value(node.value), "const")
        if isinstance(node, ANFVar):
            return b.add(node.name, "var")
        if isinstance(node, ANFLet):
            me = b.add(f"let {node.name}", "binding")
            b.link(me, visit(node.rhs), "value")
            b.link(me, visit(node.body), "in")
            return me
        if isinstance(node, ANFApp):
            if isinstance(node.func, ANFVar) and node.func.name in PRIMITIVES:
                me = b.add(node.func.name, "prim")
            elif isinstance(node.func, ANFVar):
                me = b.add(f"call {node.func.name}", "call")
            else:
                me = b.add("apply", "call")
                b.link(me, visit(node.func), "function")
            _link_args(b, me, [visit(a) for a in node.args], node.func)
            return me
        if isinstance(node, ANFIf):
            me = b.add("if", "control")
            b.link(me, visit(node.test), "test")
            b.link(me, visit(node.then_), "then")
            b.link(me, visit(node.else_), "else")
            return me
        if isinstance(node, ANFLambda):
            me = b.add("lambda", "control", "(" + " ".join(node.params) + ")")
            b.link(me, visit(node.body), "body")
            return me
        if isinstance(node, ANFLoop):
            me = b.add("loop", "control")
            for name, init in zip(node.params, node.inits):
                b.link(me, visit(init), f"{name} =")
            b.link(me, visit(node.body), "body")
            return me
        if isinstance(node, ANFRecur):
            me = b.add("recur", "control")
            _link_args(b, me, [visit(a) for a in node.args], None)
            return me
        if isinstance(node, ANFLetrec):
            me = b.add("letrec", "control")
            for name, fn in node.bindings:
                b.link(me, visit(fn), f"{name} =")
            b.link(me, visit(node.body), "body")
            return me
        raise TypeError(f"Unknown ANF node: {type(node).__name__}")

    b.mark_root(visit(anf))
    return Diagram(title, "tree", tuple(b.nodes), tuple(b.edges))


def anf_source(anf: ANFNode, indent: int = 0) -> str:
    """Pretty-print an ANF term in the ``let x = op in`` notation of the paper.

    >>> print(anf_source(to_anf(parse("(* (+ x 1) (- y 2))"))))
    let __arg0 = (+ x 1) in
    let __arg1 = (- y 2) in
    (* __arg0 __arg1)
    """
    pad = "  " * indent

    def atom(n: ANFNode) -> str:
        if isinstance(n, ANFConst):
            return format_value(n.value)
        if isinstance(n, ANFVar):
            return n.name
        if isinstance(n, ANFApp):
            return "(" + " ".join([atom(n.func)] + [atom(a) for a in n.args]) + ")"
        if isinstance(n, ANFRecur):
            return "(" + " ".join(["recur"] + [atom(a) for a in n.args]) + ")"
        return None  # not an atom

    a = atom(anf)
    if a is not None:
        return pad + a
    if isinstance(anf, ANFLet):
        rhs = atom(anf.rhs)
        if rhs is None:
            head = f"{pad}let {anf.name} =\n{anf_source(anf.rhs, indent + 1)}\n{pad}in\n"
        else:
            head = f"{pad}let {anf.name} = {rhs} in\n"
        return head + anf_source(anf.body, indent)
    if isinstance(anf, ANFIf):
        return (
            f"{pad}if {atom(anf.test)}\n"
            f"{pad}then\n{anf_source(anf.then_, indent + 1)}\n"
            f"{pad}else\n{anf_source(anf.else_, indent + 1)}"
        )
    if isinstance(anf, ANFLambda):
        return f"{pad}lambda ({' '.join(anf.params)})\n{anf_source(anf.body, indent + 1)}"
    if isinstance(anf, ANFLoop):
        binds = ", ".join(f"{p} = {atom(i)}" for p, i in zip(anf.params, anf.inits))
        return f"{pad}loop ({binds})\n{anf_source(anf.body, indent + 1)}"
    if isinstance(anf, ANFLetrec):
        parts = [f"{pad}letrec"]
        for name, fn in anf.bindings:
            parts.append(f"{pad}  {name} =\n{anf_source(fn, indent + 2)}")
        parts.append(f"{pad}in\n{anf_source(anf.body, indent + 1)}")
        return "\n".join(parts)
    raise TypeError(f"Unknown ANF node: {type(anf).__name__}")


# ---------------------------------------------------------------------------
# Stage 3: compute graph (with optional values)
# ---------------------------------------------------------------------------


def _stable_name(name: str) -> str:
    """Return the node name if it is stable across runs, else ''."""
    if not name or _UNSTABLE_NAME.match(name):
        return ""
    return name


def _graph_node_text(node, value: Any = None) -> tuple[str, str, str]:
    """Return (label, kind, detail) for a GraphNode.

    ``detail`` holds the stable name of the node (if any) and its value,
    one per line. Constants show no value line: their label already is it.
    """
    op = node.op_type
    name = _stable_name(node.name)
    if op == "const":
        return format_value(node.value), "const", ""
    if op == "input":
        label, kind, parts = node.name, "input", []
    elif op in ("loop_param", "func_param"):
        label, kind, parts = node.name, "param", ["parameter"]
    elif op in ("if", "loop", "recur"):
        label, kind, parts = op, "control", [name]
    elif op == "call":
        label, kind, parts = f"call {node.call_target}", "call", [name]
    else:
        label, kind, parts = op, "prim", [name]
    if value is not None:
        parts.append(f"= {format_value(value)}")
    return label, kind, "\n".join(p for p in parts if p)


def _edge_labels(node, param_names: Sequence[str] = ()) -> list[str]:
    """Labels for the input edges of a graph node, in input order.

    ``if`` inputs are named test/then/else; inputs of ``loop``, ``recur``
    and ``call`` take the parameter they bind; inputs of non-commutative
    operations are numbered.
    """
    n = len(node.input_edges)
    if node.op_type == "if":
        return ["test", "then", "else"][:n]
    if node.op_type in ("loop", "recur", "call") and len(param_names) == n:
        return list(param_names)
    if n > 1 and node.op_type not in _COMMUTATIVE:
        return [str(i + 1) for i in range(n)]
    return [""] * n


def graph_diagram(
    graph: ComputeGraph,
    values: Mapping[int, Any] | None = None,
    title: str = "Compute graph",
) -> Diagram:
    """Draw a ComputeGraph as a dataflow DAG.

    Edges go from the node that produces a value to the node that uses it.
    Loop bodies and recursive functions, which the compiler keeps as separate
    graphs so that the main graph stays acyclic, are drawn as clusters; a
    dashed edge links each ``loop`` or ``call`` node to the body it runs.

    ``values`` maps node ids of the main graph to computed values (see
    ``graph_values``); when given, each node shows its value.
    """
    values = values or {}
    nodes: list[VizNode] = []
    edges: list[VizEdge] = []
    clusters: list[VizCluster] = []

    def params_for(g: ComputeGraph, node, loop_params: Sequence[str]) -> Sequence[str]:
        if node.op_type == "loop" and node.node_id in g.loops:
            return g.loops[node.node_id].params
        if node.op_type == "recur":
            return loop_params
        if node.op_type == "call" and node.call_target in g.functions:
            return g.functions[node.call_target].params
        return ()

    def add_graph(g: ComputeGraph, prefix: str, vals: Mapping[int, Any],
                  loop_params: Sequence[str] = ()) -> list[str]:
        ids = []
        for nid in sorted(g.nodes):
            node = g.nodes[nid]
            label, kind, detail = _graph_node_text(node, vals.get(nid))
            vid = f"{prefix}{nid}"
            ids.append(vid)
            is_main = prefix == "g"
            if nid == g.root_id and not is_main:
                detail = f"{detail}\n(result)" if detail else "(result)"
            nodes.append(VizNode(vid, label, kind, detail, is_main and nid == g.root_id))
        for nid in sorted(g.nodes):
            node = g.nodes[nid]
            labels = _edge_labels(node, params_for(g, node, loop_params))
            for src, lab in zip(node.input_edges, labels):
                edges.append(VizEdge(f"{prefix}{src}", f"{prefix}{nid}", lab))
        return ids

    def add_subgraphs(g: ComputeGraph, prefix: str) -> None:
        for loop_nid in sorted(g.loops):
            body = g.loops[loop_nid]
            sub = f"{prefix}L{loop_nid}_"
            ids = add_graph(body.body_graph, sub, {}, body.params)
            clusters.append(VizCluster(
                f"cluster_{sub.rstrip('_')}",
                f"loop body of {prefix}{loop_nid} ({', '.join(body.params)})",
                tuple(ids),
            ))
            if body.body_graph.root_id is not None:
                edges.append(VizEdge(f"{prefix}{loop_nid}",
                                     f"{sub}{body.body_graph.root_id}",
                                     "body", dashed=True))
            add_subgraphs(body.body_graph, sub)
        for fname in sorted(g.functions):
            fb = g.functions[fname]
            # A recursive function's body lists itself in its own
            # .functions table; draw each function once.
            if id(fb) in seen_functions:
                continue
            seen_functions.add(id(fb))
            sub = f"{prefix}F{fname}_"
            ids = add_graph(fb.body_graph, sub, {})
            clusters.append(VizCluster(
                f"cluster_{sub.rstrip('_')}",
                f"function {fname} ({', '.join(fb.params)})",
                tuple(ids),
            ))
            add_subgraphs(fb.body_graph, sub)

    seen_functions: set[int] = set()
    add_graph(graph, "g", values)
    add_subgraphs(graph, "g")

    # Dashed "calls" edges from every call node to the function it invokes.
    function_roots = _function_roots(graph, "g")
    for n in list(nodes):
        if n.label.startswith("call "):
            target = n.label[len("call "):]
            if target in function_roots:
                edges.append(VizEdge(n.id, function_roots[target], "calls", dashed=True))

    return Diagram(title, "dag", tuple(nodes), tuple(edges), tuple(clusters))


def _function_roots(g: ComputeGraph, prefix: str,
                    seen: set[int] | None = None) -> dict[str, str]:
    """Map function name -> viz id of its body's root, at any nesting depth.
    Uses the same traversal (and the same ids) as ``graph_diagram``."""
    seen = set() if seen is None else seen
    roots: dict[str, str] = {}
    for loop_nid in sorted(g.loops):
        roots.update(_function_roots(g.loops[loop_nid].body_graph,
                                     f"{prefix}L{loop_nid}_", seen))
    for fname in sorted(g.functions):
        fb = g.functions[fname]
        if id(fb) in seen:
            continue
        seen.add(id(fb))
        sub = f"{prefix}F{fname}_"
        roots[fname] = f"{sub}{fb.body_graph.root_id}"
        roots.update(_function_roots(fb.body_graph, sub, seen))
    return roots


def _as_tensor(value: Any):
    import torch

    if hasattr(value, "detach"):
        return value.to(torch.float32)
    return torch.tensor(value, dtype=torch.float32)


def graph_values(graph: ComputeGraph, inputs: Mapping[str, Any] | None = None) -> dict[int, Any]:
    """Evaluate the graph with the compiler's own backend and return the value
    of every node of the main graph, keyed by node id.

    The values come from the same instruction stream that ``DirectModule``
    runs, so they are exactly what the compiled module computes. Programs
    with recursive functions (``letrec``) are evaluated lazily by the
    backend, which keeps no per-node values; for them only the inputs,
    the constants and the root value are returned.
    """
    from neural_compiler.evaluator import DirectModule

    inputs = {k: _as_tensor(v) for k, v in (inputs or {}).items()}
    missing = [n for n in graph.input_names if n not in inputs]
    if missing:
        raise ValueError(f"Missing values for inputs: {', '.join(missing)}")
    module = DirectModule(graph)
    if graph.has_functions:
        known: dict[int, Any] = {graph.root_id: module(inputs)}
        for nid, node in graph.nodes.items():
            if node.op_type == "input":
                known[nid] = inputs[node.name]
            elif node.op_type == "const":
                known[nid] = node.value
        return known
    device = module._const_vals.device
    slots: list[Any] = [None] * module._num_slots
    module._exec_instructions(module._instructions, slots, inputs, device)
    return {nid: slots[slot] for nid, slot in module._slot_for.items()}


# ---------------------------------------------------------------------------
# Stage 4: instruction listing
# ---------------------------------------------------------------------------


def instruction_listing(
    graph: ComputeGraph,
    values: Mapping[int, Any] | None = None,
) -> str:
    """List the flat instruction stream that ``DirectModule`` executes.

    One line per instruction, in execution (topological) order::

        slot[3] = slot[0] + slot[2]        # __arg0
        slot[6] = slot[3] * slot[5]        <- output

    Loop bodies are listed after the main program, each with its own slots.
    """
    from neural_compiler.evaluator import DirectModule
    from neural_compiler.evaluator.direct_module import _compile_instructions

    module = DirectModule(graph)
    lines = [f"; main program ({module._num_slots} slots)"]
    lines += _listing_lines(graph, _compile_instructions(graph), values or {})
    _append_bodies(graph, lines, "")
    return "\n".join(lines) + "\n"


def _append_bodies(graph: ComputeGraph, lines: list[str], path: str,
                   seen: set[int] | None = None) -> None:
    from neural_compiler.evaluator.direct_module import _compile_instructions

    seen = set() if seen is None else seen

    for loop_nid in sorted(graph.loops):
        body = graph.loops[loop_nid]
        compiled = _compile_instructions(body.body_graph)
        where = f"{path}node {loop_nid}"
        lines.append("")
        lines.append(f"; loop body of {where} ({compiled[3]} slots, "
                     f"params: {', '.join(body.params)})")
        lines += _listing_lines(body.body_graph, compiled, {}, "<- result")
        _append_bodies(body.body_graph, lines, f"{where} > ", seen)
    for fname in sorted(graph.functions):
        fb = graph.functions[fname]
        if id(fb) in seen:  # recursive functions list themselves
            continue
        seen.add(id(fb))
        compiled = _compile_instructions(fb.body_graph)
        lines.append("")
        lines.append(f"; function {fname} ({compiled[3]} slots, "
                     f"params: {', '.join(fb.params)})")
        lines += _listing_lines(fb.body_graph, compiled, {}, "<- result")
        _append_bodies(fb.body_graph, lines, f"{fname} > ", seen)


def _listing_lines(graph: ComputeGraph, compiled, values: Mapping[int, Any],
                   root_note: str = "<- output") -> list[str]:
    instructions, slot_for, _, _, root_slot, _ = compiled
    node_at = {slot: nid for nid, slot in slot_for.items()}

    def s(slot: int) -> str:
        return f"slot[{slot}]"

    rows: list[tuple[str, str]] = []
    for _, slot, payload in instructions:
        node = graph.nodes[node_at[slot]]
        op = node.op_type
        ins = [s(slot_for[e]) for e in node.input_edges]
        if op == "const":
            rhs = format_value(node.value)
        elif op in ("input", "loop_param", "func_param"):
            rhs = node.name
        elif op == "if":
            rhs = f"if {ins[0]} then {ins[1]} else {ins[2]}"
        elif op == "loop":
            rhs = f"loop node {node.node_id}({', '.join(ins)})"
        elif op == "recur":
            rhs = f"recur({', '.join(ins)})"
        elif op == "call":
            rhs = f"{node.call_target}({', '.join(ins)})"
        elif op in _INFIX and len(ins) == 2:
            rhs = f"{ins[0]} {op} {ins[1]}"
            if op in _COMPARISON:
                rhs = f"({rhs})"
        else:
            rhs = f"{op}({', '.join(ins)})"
        notes = []
        name = _stable_name(node.name)
        if name and op not in ("input", "loop_param", "func_param"):
            notes.append(name)
        if node.node_id in values and op != "const":  # a constant is its value
            notes.append(f"= {format_value(values[node.node_id])}")
        if slot == root_slot:
            notes.append(root_note)
        rows.append((f"{s(slot)} = {rhs}", "  ".join(notes)))

    width = max((len(r[0]) for r in rows), default=0)
    return [f"{code.ljust(width)}    ; {note}" if note else code for code, note in rows]


# ---------------------------------------------------------------------------
# Renderers
# ---------------------------------------------------------------------------


def to_text(diagram: Diagram) -> str:
    """Render a diagram as plain text.

    Trees are drawn with box-drawing characters; graphs are listed node by
    node in id order with their inputs.
    """
    lines = [diagram.title]
    if diagram.layout == "tree":
        root = next(n for n in diagram.nodes if n.is_root)

        def show(node_id: str, prefix: str, edge_label: str, last: bool, top: bool) -> None:
            n = diagram.node(node_id)
            text = n.label + (f" {n.detail}" if n.detail else "")
            text = text.replace("\n", "  ")
            if edge_label.endswith("="):
                text = f"{edge_label} {text}"  # binding: "x = ..."
            elif edge_label:
                text = f"{edge_label}: {text}"  # role: "test: ...", "1: ..."
            if top:
                lines.append(text)
                child_prefix = ""
            else:
                lines.append(prefix + ("└── " if last else "├── ") + text)
                child_prefix = prefix + ("    " if last else "│   ")
            kids = diagram.children(node_id)
            for i, e in enumerate(kids):
                show(e.dst, child_prefix, e.label, i == len(kids) - 1, False)

        show(root.id, "", "", True, True)
    else:
        incoming: dict[str, list[VizEdge]] = {}
        for e in diagram.edges:
            if not e.dashed:
                incoming.setdefault(e.dst, []).append(e)
        in_cluster = {nid: c for c in diagram.clusters for nid in c.node_ids}
        current = None
        rows: list[tuple[str, str]] = []
        for n in diagram.nodes:
            cluster = in_cluster.get(n.id)
            if cluster is not current:
                if rows:
                    lines += _rows(rows)
                    rows = []
                lines.append(f"[{cluster.label}]" if cluster else "")
                current = cluster
            srcs = ", ".join(
                (f"{e.label}:" if e.label else "") + e.src for e in incoming.get(n.id, [])
            )
            head = f"{n.id:<8} {n.label}"
            if srcs:
                head += f" <- {srcs}"
            tail = n.detail.replace("\n", "  ") + ("  (output)" if n.is_root else "")
            rows.append((head, tail.strip()))
        lines += _rows(rows)
        lines = [l for i, l in enumerate(lines) if not (l == "" and i == 1)]
    return "\n".join(lines) + "\n"


def _rows(rows: list[tuple[str, str]]) -> list[str]:
    width = max(len(h) for h, _ in rows)
    return [f"{h.ljust(width)}   {t}".rstrip() for h, t in rows]


def _dot_quote(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def _dot_attrs(attrs: Mapping[str, str]) -> str:
    return "[" + ", ".join(f"{k}={_dot_quote(v)}" for k, v in sorted(attrs.items())) + "]"


def to_dot(diagram: Diagram) -> str:
    """Render a diagram as Graphviz DOT source (deterministic)."""
    out = [f"digraph {_dot_quote(diagram.title)} {{"]
    graph_attrs = {
        "fontname": "Helvetica",
        "label": diagram.title,
        "labelloc": "t",
        "ordering": "out",
        "rankdir": "TB",
    }
    out.append("  graph " + _dot_attrs(graph_attrs) + ";")
    out.append("  node " + _dot_attrs({"fontname": "Helvetica", "style": "filled"}) + ";")
    out.append("  edge " + _dot_attrs({"fontname": "Helvetica", "fontsize": "10"}) + ";")

    def node_line(n: VizNode, indent: str) -> str:
        attrs = dict(_STYLE.get(n.kind, _STYLE["prim"]))
        attrs["label"] = n.label + (f"\n{n.detail}" if n.detail else "")
        if n.kind in ("control", "binding", "call"):
            attrs["style"] = "filled,rounded"
        if n.is_root:
            attrs["peripheries"] = "2"
        return f"{indent}{_dot_quote(n.id)} {_dot_attrs(attrs)};"

    clustered = {nid for c in diagram.clusters for nid in c.node_ids}
    for n in diagram.nodes:
        if n.id not in clustered:
            out.append(node_line(n, "  "))
    by_id = {n.id: n for n in diagram.nodes}
    for c in diagram.clusters:
        out.append(f"  subgraph {_dot_quote(c.id)} {{")
        out.append("    graph " + _dot_attrs({
            "color": "#999999", "label": c.label, "style": "dashed",
        }) + ";")
        for nid in c.node_ids:
            out.append(node_line(by_id[nid], "    "))
        out.append("  }")
    for e in diagram.edges:
        attrs: dict[str, str] = {}
        if e.label:
            attrs["label"] = e.label
        if e.dashed:
            attrs.update({"style": "dashed", "constraint": "false", "color": "#666666"})
        suffix = " " + _dot_attrs(attrs) if attrs else ""
        out.append(f"  {_dot_quote(e.src)} -> {_dot_quote(e.dst)}{suffix};")
    out.append("}")
    return "\n".join(out) + "\n"


def render(dot_source: str, path: str | Path) -> Path:
    """Write DOT source to ``path``. The suffix selects the format: ``.dot``
    writes the source; ``.svg``, ``.png`` and ``.pdf`` run Graphviz ``dot``.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fmt = path.suffix.lstrip(".").lower()
    if fmt in ("dot", "gv"):
        path.write_text(dot_source, encoding="utf-8")
        return path
    if fmt not in ("svg", "png", "pdf"):
        raise ValueError(f"Unsupported output format: .{fmt} (use .dot, .svg, .png or .pdf)")
    exe = shutil.which("dot")
    if exe is None:
        raise RuntimeError(
            "Graphviz 'dot' was not found. Install Graphviz "
            "(macOS: brew install graphviz; Debian/Ubuntu: apt install graphviz) "
            "or write a .dot file instead."
        )
    subprocess.run([exe, f"-T{fmt}", "-o", str(path)], input=dot_source.encode("utf-8"),
                   check=True)
    return path


# ---------------------------------------------------------------------------
# Whole pipeline
# ---------------------------------------------------------------------------


@dataclass
class Trace:
    """Every intermediate form of one compilation, plus its drawings."""

    source: str
    inputs: dict[str, Any]
    ast: ASTNode
    anf: ANFNode
    anf_tco: ANFNode
    graph: ComputeGraph
    values: dict[int, Any] = field(default_factory=dict)

    @property
    def ast_diagram(self) -> Diagram:
        return ast_diagram(self.ast, "AST")

    @property
    def anf_diagram(self) -> Diagram:
        return anf_diagram(self.anf, "ANF")

    @property
    def anf_tco_diagram(self) -> Diagram:
        return anf_diagram(self.anf_tco, "ANF after tail-call optimization")

    @property
    def graph_diagram(self) -> Diagram:
        title = "Compute graph" + (" (evaluated)" if self.values else "")
        return graph_diagram(self.graph, self.values, title)

    @property
    def instruction_listing(self) -> str:
        return instruction_listing(self.graph, self.values)

    @property
    def output(self) -> Any:
        return self.values.get(self.graph.root_id)

    def diagram(self, stage: str) -> Diagram:
        return {
            "ast": self.ast_diagram,
            "anf": self.anf_diagram,
            "anf_tco": self.anf_tco_diagram,
            "graph": self.graph_diagram,
        }[stage]


def free_variables(ast: ASTNode) -> list[str]:
    """Names used in ``ast`` but bound nowhere in it, in order of first use.

    These are the program's inputs. Primitive operator names are not
    variables and are never reported.
    """
    found: list[str] = []

    def visit(node: ASTNode, bound: frozenset[str]) -> None:
        if isinstance(node, Var):
            if node.name not in bound and node.name not in PRIMITIVES \
                    and node.name not in found:
                found.append(node.name)
        elif isinstance(node, App):
            visit(node.func, bound)
            for a in node.args:
                visit(a, bound)
        elif isinstance(node, If):
            for child in (node.test, node.then_, node.else_):
                visit(child, bound)
        elif isinstance(node, Lambda):
            visit(node.body, bound | set(node.params))
        elif isinstance(node, Let):  # parallel let: inits see the outer scope
            for _, rhs in node.bindings:
                visit(rhs, bound)
            visit(node.body, bound | {n for n, _ in node.bindings})
        elif isinstance(node, Loop):
            for _, init in node.bindings:
                visit(init, bound)
            visit(node.body, bound | {n for n, _ in node.bindings})
        elif isinstance(node, Letrec):  # recursive: names visible everywhere
            inner = bound | {n for n, _ in node.bindings}
            for _, rhs in node.bindings:
                visit(rhs, inner)
            visit(node.body, inner)
        elif isinstance(node, Recur):
            for a in node.args:
                visit(a, bound)

    visit(ast, frozenset())
    return found


def trace(source: str, inputs: Mapping[str, Any] | None = None) -> Trace:
    """Run the compiler stage by stage, exactly as ``compile_scheme`` does,
    keeping every intermediate form.

    The program's free variables are declared as graph inputs. If every
    input has a value in ``inputs`` (or there are none), the graph is also
    evaluated and each node gets its value; otherwise the graph is drawn
    without values.
    """
    ast = parse(source)
    anf = to_anf(ast)
    anf_tco = optimize_tco(anf)
    inputs = dict(inputs or {})
    declared = list(inputs) + [v for v in free_variables(ast) if v not in inputs]
    graph = build_graph(anf_tco, inputs={k: None for k in declared})
    complete = all(name in inputs for name in graph.input_names)
    values = graph_values(graph, inputs) if complete else {}
    return Trace(source, inputs, ast, anf, anf_tco, graph, values)


def write_pipeline(
    source: str,
    out_dir: str | Path,
    inputs: Mapping[str, Any] | None = None,
    formats: Sequence[str] = ("txt", "dot"),
    stages: Iterable[str] = STAGES,
) -> list[Path]:
    """Write every requested stage to ``out_dir`` as ``<n>_<stage>.<fmt>``.

    ``txt`` is the plain-text rendering; ``dot``, ``svg``, ``png`` and ``pdf``
    are drawings. The instruction stage only exists as text. Returns the
    written paths in a fixed order.
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    t = trace(source, inputs)
    written: list[Path] = []
    for i, stage in enumerate(STAGES, start=1):
        if stage not in stages:
            continue
        stem = out / f"{i}_{stage}"
        if stage == "instructions":
            if "txt" in formats:
                p = stem.with_suffix(".txt")
                p.write_text(t.instruction_listing, encoding="utf-8")
                written.append(p)
            continue
        d = t.diagram(stage)
        for fmt in formats:
            p = stem.with_suffix(f".{fmt}")
            if fmt == "txt":
                text = to_text(d)
                if stage in ("anf", "anf_tco"):
                    text += "\n" + anf_source(t.anf if stage == "anf" else t.anf_tco) + "\n"
                p.write_text(text, encoding="utf-8")
            else:
                render(to_dot(d), p)
            written.append(p)
    return written


# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------


def _parse_input(spec: str) -> tuple[str, Any]:
    if "=" not in spec:
        raise argparse.ArgumentTypeError(f"expected name=value, got {spec!r}")
    name, raw = spec.split("=", 1)
    raw = raw.strip()
    if raw.startswith("["):
        nums = [float(x) for x in raw.strip("[]").replace(",", " ").split()]
        return name.strip(), nums
    return name.strip(), float(raw)


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="python -m neural_compiler.visualize",
        description="Visualize the stages of the Neural Compiler for one Scheme expression.",
    )
    p.add_argument("source", help="Scheme expression, or @file to read it from a file")
    p.add_argument("-i", "--input", action="append", default=[], type=_parse_input,
                   metavar="NAME=VALUE",
                   help="input value, e.g. -i x=4 or -i v=[1,2,3] (repeatable)")
    p.add_argument("-s", "--stage", choices=STAGES + ("all",), default="all")
    p.add_argument("-f", "--format", default="txt",
                   help="txt, dot, svg, png or pdf; comma-separated with --output-dir")
    p.add_argument("-o", "--output", help="output file for a single stage (default: stdout)")
    p.add_argument("--output-dir", help="write every selected stage to this directory")
    args = p.parse_args(argv)

    source = args.source
    if source.startswith("@"):
        source = Path(source[1:]).read_text(encoding="utf-8")
    inputs = dict(args.input)
    stages = STAGES if args.stage == "all" else (args.stage,)
    formats = [f.strip() for f in args.format.split(",") if f.strip()]

    if args.output_dir:
        for path in write_pipeline(source, args.output_dir, inputs, formats, stages):
            print(path)
        return 0

    if len(formats) != 1:
        p.error("several formats need --output-dir")
    fmt = formats[0]
    t = trace(source, inputs)
    if args.output and len(stages) != 1:
        p.error("--output needs a single --stage")
    if fmt != "txt" and len(stages) != 1:
        p.error(f"format {fmt} needs a single --stage, or --output-dir")

    chunks = []
    for stage in stages:
        if stage == "instructions":
            if fmt != "txt":
                p.error("the instructions stage is text only")
            chunks.append("Instructions\n" + t.instruction_listing)
        elif fmt == "txt":
            text = to_text(t.diagram(stage))
            if stage in ("anf", "anf_tco"):
                text += "\n" + anf_source(t.anf if stage == "anf" else t.anf_tco) + "\n"
            chunks.append(text)
        else:
            dot = to_dot(t.diagram(stage))
            if args.output:
                render(dot, args.output)
                print(args.output)
                return 0
            if fmt != "dot":
                p.error(f"format {fmt} needs --output")
            chunks.append(dot)

    text = "\n".join(chunks)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(args.output)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
