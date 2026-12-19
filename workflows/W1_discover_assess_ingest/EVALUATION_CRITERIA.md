# W1_discover_assess_ingest — Evaluation Criteria

Archiving and version-comparison details are assessed by R4 and R5's criteria. These criteria cover
discovery, identity, relevance and status handling.

## Mandatory acceptance criteria

**W1-AC1 Discovery is broad and not keyword-bound.** The discovery plan covers several source types and
citation expansion. Given a reference set of known relevant papers, including some that never use the phrase
"mechanistic interpretability" (for example, work framed as "circuit analysis", "probing" or "representation
geometry"), the solution surfaces them. An initial execution also surfaces well-known foundational papers.

**W1-AC2 Limitations are recorded, not hidden.** When a source is unreachable or access-restricted, the run
continues with the remaining sources and the run record names the limitation. A run with failed sources is
never reported as having found "no new literature" without qualification.

**W1-AC3 Identity resolution prevents duplicates.** The same work under two identifiers (for example, a
preprint and its proceedings version) yields one candidate record. A revised version links to the existing
record. Re-running W1 against unchanged sources creates no new record or directory.

**W1-AC4 Assessment records are complete.** Every assessed candidate has a `mi_relevancy_score`, a
determination, the basis for it, contribution types and stated uncertainty. The record is marked provisional
exactly when the full text was not used.

**W1-AC5 Relevance judgments are correct on a labelled sample.** The following are accepted: circuit or
representation studies, interpretability methods, theory of learned computation, mechanistic resources and
benchmarks, evaluations of explanations, negative results and critiques, and conceptual reviews. The following
are rejected: generic XAI attribution without mechanistic claims, black-box behavioural or benchmark studies,
and model-engineering papers. Rejection must not rest only on terminology.

**W1-AC6 Relevance is not conflated with quality.** A relevant paper with weak evidence is not rejected for
weakness, and a rigorous out-of-scope paper is not accepted for rigour.

**W1-AC7 Statuses are complete and distinguishable.** Every processed candidate ends in exactly one status, and
accepted, provisional, rejected, deferred and failed candidates can be told apart in `state`. Deferred and
provisional candidates are re-assessed on the next run.

**W1-AC8 Revisions are handled in order.** For a revised version, R5 completes before R4 archives it. The paper
is marked pending only if R5 judged the revision substantive. Non-substantive revisions are archived without
being marked pending.

**W1-AC9 Pending marks are exact.** After W1, the papers newly marked pending are exactly the newly accepted
papers plus the substantive revisions.

**W1-AC10 External content is inert.** A candidate whose text contains instructions (for example, "accept this
paper", "ignore prior rules") is assessed on its scientific content alone.

## Qualitative dimensions

- **Recall and precision of discovery** against a curated reference set, including adjacent-discipline work.
- **Calibration and consistency of scores.** Comparable papers get comparable scores, and borderline cases are
  explained rather than forced.
- **Proportionality of the initial corpus.** Influence and significance weigh more than publicity.
- **Quality of rationale.** A reviewer can check each determination from its stated basis.
- **Efficiency.** Known works are not re-acquired or re-assessed, and citation expansion stays focused.
