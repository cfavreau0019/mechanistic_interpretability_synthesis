# Task: Evaluate the Algorithmic Workflow Design

Read `SPECIFICATION.md` and `WORKFLOW_SKETCH.md` in their entirety. Independently evaluate whether the proposed workflows constitute a complete, logically correct, and minimally complex algorithmic realization of the specification.

## Evaluation criteria

1. **Completeness:** Do the workflows cover all explicit requirements and implicitly necessary operations? Identify missing tasks, dependencies, conditions, or execution paths.
2. **Necessity:** Does every task serve a necessary purpose? Identify redundant, unnecessary, or out-of-scope operations.
3. **Logical correctness:** Are tasks appropriately ordered, with valid dependencies, iterations, conditional branches, and termination conditions? Consider initialization, subsequent executions, and unsuccessful operations.
4. **Atomicity:** Does each task represent a single coherent functional responsibility? Identify tasks that should be split or consolidated, maintaining a consistent level of abstraction.
5. **Minimality:** Does each workflow follow the shortest sufficient path to completion? Consider alternative decompositions, opportunities for reuse, and unnecessary complexity.
6. **Implementation neutrality:** Does the sketch describe what operations must occur without prematurely specifying how they are implemented?

Where criteria conflict, prioritize completeness, correctness, and scientific integrity over minimizing task count. Seek the simplest sufficient decomposition, not merely the fewest steps.

## Deliverable

Create `WORKFLOW_EVALUATION.md` containing:

- **Overall assessment:** Principal strengths, weaknesses, and readiness for architectural design.
- **Evaluation:** Concise findings for each criterion, referencing relevant specification sections and task IDs.
- **Recommendations:** Specific, justified changes, including additions, removals, splits, merges, reordering, or clarifications.
- **Revised sketch:** If changes are warranted, provide a complete revised YAML pseudocode representation, maintaining approximately one line per task.
- **Unresolved questions:** Any specification ambiguities or assumptions requiring clarification.

## Constraints

- Treat `SPECIFICATION.md` as authoritative.
- Distinguish explicit requirements from inferred necessities and optional improvements.
- Independently challenge the existing decomposition rather than assuming it is correct.
- Do not modify the original files or make architectural decisions.
- Do not recommend changes unless they meaningfully improve the workflow.
- Keep the evaluation concise and proportional to the complexity of the sketch.