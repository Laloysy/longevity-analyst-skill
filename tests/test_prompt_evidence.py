"""prompt-evidence: masked OpenGenes / SynergyAge prompt parsers (no DB)."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "skills" / "longevity-analyst"
sys.path.insert(0, str(ROOT / "scripts"))

from lalib import prompt_evidence as PE  # noqa: E402


def test_opengenes_decrease_option_b():
    text = (
        "Animal model evidence:\nNo model organism data available for this gene.\n"
        "Functional annotations: cytoskeletal motor activity, microtubule binding, apoptotic process.\n"
        "In muscle of male humans between ages 21 and 67 years, Gene X mRNA expression:\n"
        "Options: A. increases with age B. decreases with age"
    )
    out = PE.run("opengenes-masked", text)
    assert out["status"] == "ok"
    assert out["suggested_letter"] in ("A", "B", None)
    # motor/apoptosis cues lean decrease → B when A=increase B=decrease
    assert out["option_map"]["decrease_letter"] == "B"
    # Options must not count as both explicit increase and decrease
    assert not (
        out["totals"]["explicit_decrease_with_age"]
        and out["totals"]["explicit_increase_with_age"]
    )


def test_opengenes_options_not_evidence():
    text = (
        "Model organism data:\nNo model organism data available for this gene.\n"
        "GO term annotations:\n"
        "This gene has molecular functions including cytoskeletal motor activity, "
        "microtubule binding, ATP hydrolysis activity; participates in apoptotic process.\n"
        "PPI network:\nThis gene interacts with KIF1A in humans.\n"
        "Protein Atlas expression:\nMost expressed in brain.\n"
        "In CD8+ T cells of humans between ages 23 and 65 years, Gene X mRNA:\n"
        "Options: A. decreases with age B. increases with age"
    )
    out = PE.run("opengenes-masked", text)
    assert out["status"] == "ok"
    assert out["version"] == 3
    assert out["totals"]["explicit_decrease_with_age"] is False
    assert out["totals"]["explicit_increase_with_age"] is False
    assert not out["segments"]["functional_annotations"].get("empty")
    assert out["suggested_letter"] in ("A", "B")
    assert out["confidence"] in ("medium", "high")


def test_opengenes_animal_between_ages_before_verb():
    text = (
        "Animal model evidence:\n"
        "In the brain of rhesus monkeys between ages 5 and 31 years, "
        "a gene decreased gene expression by 43.0%.\n"
        "Functional annotations: metal ion binding.\n"
        "Options: A. decreases with age B. increases with age"
    )
    out = PE.run("opengenes-masked", text)
    assert out["totals"]["explicit_decrease_with_age"] is True
    assert out["totals"]["explicit_increase_with_age"] is False
    assert out["suggested_letter"] == "A"
    assert out["confidence"] == "high"


def test_synergyage_additive():
    text = (
        "Which intervention results in longer mean lifespan?\n"
        "Options: A. Pink1(KO) B. Pink1(KO);Snca(KO)\n"
        "Known individual effects:\n"
        "Pink1(KO): +8.6% lifespan (592 days vs 545 days WT) | "
        "Snca(KO): -39.2%, -39.2%. Mean: -39.2% (226 days vs 372 days WT)"
    )
    out = PE.run("synergyage-pairwise", text)
    assert out["status"] == "ok"
    assert out["suggested_letter"] == "A"
    assert out["confidence"] in ("high", "medium")


def test_cli_prompt_evidence():
    text = (
        "Options: A. Foo(KO) B. Bar(KO)\n"
        "Foo(KO): +10% lifespan | Bar(KO): -5% lifespan"
    )
    p = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "la.py"),
            "prompt-evidence",
            "--kind",
            "synergyage-pairwise",
            "--text",
            text,
        ],
        capture_output=True,
        text=True,
    )
    assert p.returncode == 0, p.stderr
    out = json.loads(p.stdout)
    assert out["suggested_letter"] == "A"
