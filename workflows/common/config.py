"""System configuration: code defaults, optionally overridden by `config/system.json`."""
from __future__ import annotations

import copy
from pathlib import Path

from . import fsutil

DEFAULTS: dict = {
    "discovery": {
        # Deliberately broader than the phrase "mechanistic interpretability" (§5.1). Illustrative, not a taxonomy.
        "queries": [
            "mechanistic interpretability",
            "circuit analysis transformer language model",
            "sparse autoencoder features language model",
            "superposition polysemantic neurons",
            "activation patching causal mediation neural network",
            "probing internal representations linear representation hypothesis",
            "induction heads in-context learning mechanism",
            "causal abstraction neural network interpretability",
            "automated interpretability neuron explanations",
            "representation engineering steering vectors",
            "grokking mechanism learned algorithm",
            "attribution graphs transcoders",
            "vision model features circuits interpretability",
            "faithfulness evaluation of interpretability methods",
        ],
        "arxiv_categories": ["cs.LG", "cs.CL", "cs.AI", "cs.CV", "stat.ML"],
        "sources": ["arxiv", "semantic_scholar", "openalex"],
        "results_per_query": 25,
        "overlap_days": 7,
        "citation_expansion": {"depth": 1, "max_seed_papers": 20, "max_new_candidates": 100},
        # Initial runs only. Expected titles guard against a wrong identifier being ingested.
        "seed_works": [
            {"arxiv": "2209.10652", "expected_title": "Toy Models of Superposition"},
            {"arxiv": "2209.11895", "expected_title": "In-context Learning and Induction Heads"},
            {"arxiv": "2211.00593", "expected_title": "Interpretability in the Wild"},
            {"arxiv": "2301.05217", "expected_title": "Progress measures for grokking via mechanistic interpretability"},
            {"arxiv": "2202.05262", "expected_title": "Locating and Editing Factual Associations in GPT"},
            {"arxiv": "2304.14997", "expected_title": "Towards Automated Circuit Discovery for Mechanistic Interpretability"},
            {"arxiv": "2309.08600", "expected_title": "Sparse Autoencoders Find Highly Interpretable Features in Language Models"},
        ],
    },
    "relevance": {  # PLACEHOLDER rubric thresholds until the rubric is defined (§5.2, sketch Q13)
        "scale_max": 10,
        "screen_reject_below": 3,  # abstract-only screen; such rejections are recorded as provisional
        "accept_at": 7,
        "defer_at": 5,
    },
    "licences_storable": ["cc-by", "cc-by-sa", "cc-by-nc", "cc-by-nc-sa", "cc-by-nd", "cc-by-nc-nd", "cc0",
                          "public-domain"],
    "max_pdf_bytes": 30_000_000,
    "evaluation": {"max_pdfs_per_call": 12},
    "effort": {"screen": "low", "relevance": "medium", "extract": "high", "compare_versions": "medium",
               "synthesize": "high", "verify": "medium", "diff": "medium", "evaluate": "high", "refine": "high",
               "validate": "high"},
    # Which model backend to use: "claude_code" runs the Claude Code CLI on the user's Claude subscription login;
    # "api" calls the Anthropic API (needs Claude Console credentials). Default chosen because the owner has a
    # subscription and no API access.
    "reasoner": "claude_code",
    "model": "claude-opus-5-5",                      # API backend model
    "claude_code": {"executable": None, "model": None, "timeout_s": 1800},  # model None = the account's default
}


def _merge(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (override or {}).items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load(path: Path | None) -> dict:
    return _merge(DEFAULTS, fsutil.read_json(path, {}) if path else {})
