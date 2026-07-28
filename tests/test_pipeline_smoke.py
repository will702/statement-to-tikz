"""Pipeline smoke tests (offline, no LLM)."""

from __future__ import annotations

from pathlib import Path

from helpers import load_fixture

from statement_to_tikz.formalize import formalize_offline
from statement_to_tikz.ir import SolveMode
from statement_to_tikz.pipeline import load_ir, run_pipeline


def test_pipeline_from_ir(tmp_path: Path) -> None:
    ir, _ = load_fixture("equilateral.json")
    result = run_pipeline(
        ir=ir,
        out_dir=tmp_path,
        basename="eq",
        compile_pdf=False,
    )
    assert result["mode"] == "exact"
    assert (tmp_path / "eq.tex").is_file()
    assert (tmp_path / "eq.ir.json").is_file()
    assert (tmp_path / "eq.report.json").is_file()
    tex = (tmp_path / "eq.tex").read_text(encoding="utf-8")
    assert "tikzpicture" in tex


def test_pipeline_offline_statement(tmp_path: Path) -> None:
    stmt = (
        "In triangle ABC, AB = AC, and D is the midpoint of BC. Draw the median AD."
    )
    result = run_pipeline(
        stmt,
        out_dir=tmp_path,
        basename="median",
        compile_pdf=False,
        allow_offline_formalizer=True,
    )
    assert result["mode"] == "exact"
    assert set(result["coordinates"]) >= {"A", "B", "C", "D"}


def test_pipeline_underconstrained_schematic(tmp_path: Path) -> None:
    result = run_pipeline(
        "Draw triangle ABC.",
        out_dir=tmp_path,
        basename="tri",
        compile_pdf=False,
    )
    assert result["mode"] == SolveMode.schematic.value


def test_load_ir_roundtrip() -> None:
    ir, _ = load_fixture("parallelogram.json")
    assert "O" in ir.point_names()


def test_formalize_offline_none_for_unknown() -> None:
    assert formalize_offline("Prove that the radical axis is unique.") is None


def test_emit_only_path(tmp_path: Path) -> None:
    ir, _ = load_fixture("isosceles_median.json")
    ir_path = tmp_path / "in.ir.json"
    ir_path.write_text(ir.model_dump_json(indent=2), encoding="utf-8")
    loaded = load_ir(ir_path)
    result = run_pipeline(ir=loaded, out_dir=tmp_path, basename="from_ir", compile_pdf=False)
    assert result["mode"] == "exact"
