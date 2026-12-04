############################################################
#
# Neural Compiler: Compiling scheme into composable and
#                  differentiable neural network representations
#
# test_visualize.py: Unit tests for the stage-by-stage visualizer
#                    (AST, ANF, compute graph, instructions)
#
# Sergio Quiroga Sandoval
# Universidad Nacional de Colombia
#
############################################################

"""Unit tests for neural_compiler.visualize."""

import re
import shutil

import pytest
import torch

from neural_compiler.anf import to_anf
from neural_compiler.parser import parse
from neural_compiler.visualize import (
    STAGES,
    anf_diagram,
    anf_source,
    ast_diagram,
    format_value,
    free_variables,
    graph_diagram,
    graph_values,
    instruction_listing,
    main,
    render,
    to_dot,
    to_text,
    trace,
    write_pipeline,
)

FIG2 = "(* (+ x 1) (- y 2))"
FIG2_INPUTS = {"x": 4.0, "y": 7.0}
FACT_LOOP = "(loop ((n 5) (acc 1)) (if (= n 0) acc (recur (- n 1) (* acc n))))"
FACT_LETREC = (
    "(letrec ((fact (lambda (n acc) (if (= n 0) acc (fact (- n 1) (* acc n))))))"
    " (fact 5 1))"
)
FIB = (
    "(letrec ((fib (lambda (n) (if (< n 2) n (+ (fib (- n 1)) (fib (- n 2)))))))"
    " (fib x))"
)
PROGRAMS = [
    (FIG2, FIG2_INPUTS),
    ("(let ((a (+ x 1)) (b 2)) (* a b))", {"x": 3.0}),
    ("(if (> x 0) (sqrt x) (- 0 x))", {"x": 9.0}),
    ("(dot (vec 1 2 3) (vec 4 5 6))", {}),
    (FACT_LOOP, {}),
    (FACT_LETREC, {}),
    (FIB, {"x": 7.0}),
]

# A compiler-generated name that embeds id(): it would differ between runs.
UNSTABLE = re.compile(r"__(const|op|if|loop|recur|call_\w+)_\d+")


# ---------------------------------------------------------------------------
# Formatting
# ---------------------------------------------------------------------------


class TestFormatValue:
    def test_integers_and_floats(self):
        assert format_value(1) == "1"
        assert format_value(2.5) == "2.5"
        assert format_value(1 / 3) == "0.333333"

    def test_zero_and_negative_zero(self):
        assert format_value(0.0) == "0"
        assert format_value(-0.0) == "0"

    def test_special_values(self):
        assert format_value(float("nan")) == "nan"
        assert format_value(float("inf")) == "inf"
        assert format_value(float("-inf")) == "-inf"

    def test_booleans_use_scheme_syntax(self):
        assert format_value(True) == "#t"
        assert format_value(False) == "#f"

    def test_tensors(self):
        assert format_value(torch.tensor(25.0)) == "25"
        assert format_value(torch.tensor([1.0, 2.0, 3.0])) == "[1, 2, 3]"
        assert format_value(torch.zeros(3, 3)) == "tensor 3×3"


# ---------------------------------------------------------------------------
# AST
# ---------------------------------------------------------------------------


class TestAstDiagram:
    def test_figure2_text(self):
        expected = (
            "AST\n"
            "*\n"
            "├── +\n"
            "│   ├── x\n"
            "│   └── 1\n"
            "└── -\n"
            "    ├── 1: y\n"
            "    └── 2: 2\n"
        )
        assert to_text(ast_diagram(parse(FIG2))) == expected

    def test_one_node_per_ast_node_and_preorder_ids(self):
        d = ast_diagram(parse(FIG2))
        assert [n.id for n in d.nodes] == [f"n{i}" for i in range(7)]
        assert [n.label for n in d.nodes] == ["*", "+", "x", "1", "-", "y", "2"]
        assert len(d.edges) == 6

    def test_root_is_marked(self):
        d = ast_diagram(parse(FIG2))
        assert [n.id for n in d.nodes if n.is_root] == ["n0"]

    def test_if_edges_are_named(self):
        d = ast_diagram(parse("(if (< x 0) 1 2)"))
        assert [e.label for e in d.children("n0")] == ["test", "then", "else"]

    def test_let_shows_each_binding_and_body(self):
        d = ast_diagram(parse("(let ((a 1) (b 2)) (+ a b))"))
        assert [e.label for e in d.children("n0")] == ["a =", "b =", "body"]

    def test_user_function_call(self):
        d = ast_diagram(parse(FIB))
        assert "call fib" in [n.label for n in d.nodes]

    def test_non_commutative_arguments_are_numbered(self):
        d = ast_diagram(parse("(- a b)"))
        assert [e.label for e in d.children("n0")] == ["1", "2"]
        d = ast_diagram(parse("(+ a b)"))
        assert [e.label for e in d.children("n0")] == ["", ""]


# ---------------------------------------------------------------------------
# ANF
# ---------------------------------------------------------------------------


class TestAnf:
    def test_figure2_source(self):
        assert anf_source(to_anf(parse(FIG2))) == (
            "let __arg0 = (+ x 1) in\n"
            "let __arg1 = (- y 2) in\n"
            "(* __arg0 __arg1)"
        )

    def test_let_chain(self):
        d = anf_diagram(to_anf(parse(FIG2)))
        lets = [n.label for n in d.nodes if n.kind == "binding"]
        assert lets == ["let __arg0", "let __arg1"]
        assert [e.label for e in d.children("n0")] == ["value", "in"]

    def test_tail_call_becomes_loop(self):
        t = trace(FACT_LETREC)
        assert t.anf_diagram.nodes[0].label == "letrec"
        assert t.anf_tco_diagram.nodes[0].label == "loop"
        assert "(recur __arg0 __arg1)" in anf_source(t.anf_tco)
        assert "(fact __arg0 __arg1)" in anf_source(t.anf)


# ---------------------------------------------------------------------------
# Compute graph and values
# ---------------------------------------------------------------------------


class TestGraph:
    def test_figure2_values(self):
        t = trace(FIG2, FIG2_INPUTS)
        by_name = {t.graph.nodes[nid].name: v for nid, v in t.values.items()}
        assert float(by_name["__arg0"]) == 5.0
        assert float(by_name["__arg1"]) == 5.0
        assert float(t.output) == 25.0

    def test_values_match_direct_module(self):
        from neural_compiler.evaluator import DirectModule

        for source, inputs in PROGRAMS:
            t = trace(source, inputs)
            module = DirectModule(t.graph)
            expected = module({k: torch.tensor(v) for k, v in inputs.items()})
            assert torch.allclose(torch.as_tensor(t.output, dtype=torch.float32),
                                  expected.to(torch.float32)), source

    def test_edges_flow_from_producer_to_consumer(self):
        t = trace(FIG2, FIG2_INPUTS)
        d = t.graph_diagram
        root = next(n for n in d.nodes if n.is_root)
        assert root.label == "*"
        assert all(e.src != root.id for e in d.edges)

    def test_constants_show_no_duplicate_value(self):
        d = trace(FIG2, FIG2_INPUTS).graph_diagram
        consts = [n for n in d.nodes if n.kind == "const"]
        assert consts and all(n.detail == "" for n in consts)

    def test_loop_body_is_a_cluster(self):
        d = trace(FACT_LOOP).graph_diagram
        assert len(d.clusters) == 1
        assert d.clusters[0].label.startswith("loop body of g2")
        loop = next(n for n in d.nodes if n.label == "loop")
        assert "= 120" in loop.detail
        labels = {e.label for e in d.edges if e.dst == loop.id}
        assert labels == {"n", "acc"}

    def test_recursive_function_is_drawn_once(self):
        d = trace(FIB, {"x": 7.0}).graph_diagram
        assert [c.label for c in d.clusters] == ["function fib (n)"]
        calls = [e for e in d.edges if e.label == "calls"]
        assert len(calls) == 3  # one from main, two recursive calls

    def test_missing_input_is_an_error(self):
        graph = trace(FIG2).graph
        with pytest.raises(ValueError, match="y"):
            graph_values(graph, {"x": 1.0})

    def test_graph_without_values(self):
        t = trace(FIG2)
        assert t.values == {}
        assert "=" not in to_text(graph_diagram(t.graph)).split("\n", 1)[1].replace("<-", "")


class TestFreeVariables:
    def test_simple(self):
        assert free_variables(parse(FIG2)) == ["x", "y"]

    def test_bound_names_are_not_free(self):
        assert free_variables(parse("(let ((a x)) (+ a b))")) == ["x", "b"]
        assert free_variables(parse(FACT_LOOP)) == []
        assert free_variables(parse(FIB)) == ["x"]

    def test_let_inits_see_outer_scope(self):
        assert free_variables(parse("(let ((a a)) a)")) == ["a"]


# ---------------------------------------------------------------------------
# Instructions
# ---------------------------------------------------------------------------


class TestInstructions:
    def test_figure2_listing(self):
        listing = trace(FIG2, FIG2_INPUTS).instruction_listing
        lines = [l.split(";")[0].rstrip() for l in listing.splitlines()[1:]]
        assert lines == [
            "slot[0] = x",
            "slot[1] = y",
            "slot[2] = 1",
            "slot[3] = slot[0] + slot[2]",
            "slot[4] = 2",
            "slot[5] = slot[1] - slot[4]",
            "slot[6] = slot[3] * slot[5]",
        ]
        assert listing.splitlines()[-1].endswith("= 25  <- output")

    def test_loop_body_is_listed(self):
        listing = instruction_listing(trace(FACT_LOOP).graph)
        assert "; loop body of node 2" in listing
        assert "recur(slot[5], slot[6])" in listing
        assert "<- result" in listing

    def test_comparisons_are_parenthesized(self):
        listing = instruction_listing(trace("(< x 1)").graph)
        assert "= (slot[0] < slot[1])" in listing


# ---------------------------------------------------------------------------
# Determinism
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("source,inputs", PROGRAMS)
def test_output_is_deterministic(source, inputs):
    first, second = trace(source, inputs), trace(source, inputs)
    for stage in ("ast", "anf", "anf_tco", "graph"):
        assert to_dot(first.diagram(stage)) == to_dot(second.diagram(stage))
        assert to_text(first.diagram(stage)) == to_text(second.diagram(stage))
    assert first.instruction_listing == second.instruction_listing


@pytest.mark.parametrize("source,inputs", PROGRAMS)
def test_no_unstable_names_are_shown(source, inputs):
    t = trace(source, inputs)
    texts = [to_dot(t.diagram(s)) for s in ("ast", "anf", "anf_tco", "graph")]
    texts.append(t.instruction_listing)
    for text in texts:
        assert not UNSTABLE.search(text)


def test_dot_is_well_formed():
    dot = to_dot(trace(FIB, {"x": 7.0}).graph_diagram)
    assert dot.startswith('digraph "Compute graph (evaluated)" {')
    assert dot.rstrip().endswith("}")
    assert dot.count("{") == dot.count("}")
    assert 'subgraph "cluster_gFfib"' in dot


# ---------------------------------------------------------------------------
# Output files and command line
# ---------------------------------------------------------------------------


def test_render_dot(tmp_path):
    path = render(to_dot(ast_diagram(parse(FIG2))), tmp_path / "ast.dot")
    assert path.read_text().startswith('digraph "AST"')


def test_render_rejects_unknown_format(tmp_path):
    with pytest.raises(ValueError):
        render("digraph {}", tmp_path / "ast.jpg")


@pytest.mark.skipif(shutil.which("dot") is None, reason="Graphviz not installed")
def test_render_svg(tmp_path):
    path = render(to_dot(ast_diagram(parse(FIG2))), tmp_path / "ast.svg")
    assert "<svg" in path.read_text()


def test_write_pipeline(tmp_path):
    paths = write_pipeline(FIG2, tmp_path, FIG2_INPUTS, formats=("txt", "dot"))
    names = [p.name for p in paths]
    assert names == [
        "1_ast.txt", "1_ast.dot",
        "2_anf.txt", "2_anf.dot",
        "3_anf_tco.txt", "3_anf_tco.dot",
        "4_graph.txt", "4_graph.dot",
        "5_instructions.txt",
    ]
    assert "let __arg0 = (+ x 1) in" in (tmp_path / "2_anf.txt").read_text()


def test_cli_all_stages(capsys):
    assert main([FIG2, "-i", "x=4", "-i", "y=7"]) == 0
    out = capsys.readouterr().out
    for title in ("AST", "ANF", "Compute graph (evaluated)", "Instructions"):
        assert title in out


def test_cli_single_stage_dot(capsys):
    assert main([FIG2, "--stage", "ast", "--format", "dot"]) == 0
    assert capsys.readouterr().out.startswith('digraph "AST"')


def test_cli_vector_input(capsys):
    assert main(["(dot v (vec 1 1 1))", "-i", "v=[1,2,3]", "--stage", "graph"]) == 0
    assert "= 6" in capsys.readouterr().out


def test_stage_names():
    assert STAGES == ("ast", "anf", "anf_tco", "graph", "instructions")
