# Task: Develop a Rubric for Evaluating Competing Workflow Solutions

I am considering multiple solutions to the same objective: developing an initial architecture and executable code loop for each workflow within this project.

Your objective is to develop a rigorous, reusable evaluation rubric for comparing these solutions, both at the individual workflow level and as complete systems.

First, read:

- `SPECIFICATION.md`
- `WORKFLOW_SKETCH_v2.md`
- `WORKFLOW_EVALUATION.md`
- Each workflow's `WORKFLOW_DESCRIPTION.md` and `EVALUATION_CRITERIA.md`

Understand the overall project objectives, scientific requirements, individual workflow responsibilities, and dependencies between workflows.

## Design and implementation principles

- Favor straightforward Python and existing reusable functionality.
- Introduce LLM inference, agentic execution, or additional tooling only where required or where they provide a specific, observable benefit.
- Prioritize the simplest sufficient implementation.
- Establish compatible interfaces and account for cross-workflow dependencies.
- Reuse functionality without prematurely generalizing it.
- Preserve scientific accuracy, reproducibility, provenance, and knowledge integrity.
- Identify and coordinate consequential cross-workflow design decisions.
- Document assumptions, unresolved decisions, and implementation limitations.
- Verify implementations against established evaluation criteria.

## Rubric development

Develop a hierarchical evaluation rubric consisting of three levels:

1. **General workflow criteria:** Criteria applicable consistently to every workflow, assessing general architectural, algorithmic, and implementation quality.
2. **Workflow-specific criteria:** Additional criteria derived from the functional responsibilities and established evaluation criteria of each individual workflow. Avoid duplicating general criteria unless a workflow-specific interpretation is necessary.
3. **System-level criteria:** Criteria assessing the workflows collectively, including integration, interface compatibility, shared functionality, end-to-end correctness, and overall architectural and computational complexity.

For each criterion, define what is being evaluated, the required evidence or evaluation method, numerical scoring anchors where meaningful, and relative importance.

Distinguish mandatory acceptance conditions from optimization criteria. Failures of mandatory conditions must not be concealed through score aggregation.

Determine how scores should be aggregated within workflows, across workflows, and at the system level. Consider differences in workflow complexity, importance, and scientific responsibility. Avoid double-counting criteria across evaluation levels.

The rubric should support both comparison of complete solutions and identification of the best-performing implementation of each individual workflow.

Account for missing evidence, uncertainty, and criteria that cannot yet be verified. Distinguish demonstrated functionality from anticipated performance.

Evaluate solutions relative to the current development objective: an initial architecture and executable workflow backbone, not a fully mature production system.

## Deliverable

Create `SOLUTION_EVALUATION_RUBRIC.md` in workflows/eval containing:

- Evaluation methodology.
- General workflow rubric.
- Additional rubric for each individual workflow.
- System-level rubric.
- Must-pass conditions.
- Scoring scales, anchors, weights, and aggregation rules.
- Evidence and verification requirements.
- Solution selection methodology.

Develop the rubric independently of the candidate solutions. Ensure that it is sufficiently explicit for independent evaluators to apply consistently.

Favor measurable criteria without introducing artificial numerical precision. Keep the rubric minimally sufficient, avoiding redundant criteria and unnecessary evaluation overhead.

Do not evaluate candidate solutions or modify existing project requirements at this stage.