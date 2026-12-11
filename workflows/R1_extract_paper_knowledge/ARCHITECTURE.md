# R1_extract_paper_knowledge — Architecture

Implementation: `workflow_r1.py`. LLM task: `r1_extract`.

| Task | Approach |
|---|---|
| Reuse | `state.extractions["<paper_id>@<version>"]` points to `state/extractions/<paper_id>__<version>.json`. If present, it is returned with no LLM call. A new paper version has a new key. |
| T.R1.1–T.R1.6 | **One structured call** with the PDF as a document block. The schema covers context (questions, assumptions, models, data and tasks, methods) and findings. Each finding has a statement, kind, conditions, verbatim numbers, locator, `evidence_types` (multi-label), strength, demonstrated/interpreted status and critique. The schema also covers limitations, negative results, alternative explanations, generalisation bounds and relations to prior work. |
| No full text | The abstract is used, the extraction is marked `partial` ("abstract only"), and every finding defaults to `interpreted` unless the abstract reports the establishing experiment. With neither text nor abstract, it raises an error: nothing is fabricated. |
| T.R1.7 | Atomic write plus a state pointer and a provenance event. |

## Decisions and alternatives

- **One call, not six.** The sub-tasks read the same text and must agree with each other (e.g. a finding's
  status and its critique). Six calls would re-send the PDF six times.
- **Multi-label evidence types**, resolving the overlap flagged in the description: `replicated` and
  `circuit_level` combine with intervention or decodability classes. `theoretical` and `methodological` were
  added so that non-empirical findings are not forced into empirical classes.
