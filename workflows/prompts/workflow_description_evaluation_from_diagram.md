# Task: Define Workflow Descriptions and Evaluation Criteria

Read `SPECIFICATION.md` to understand the overall project objectives, functional requirements, and scientific principles. Then read the latest version of `WORKFLOW_SKETCH_v#.md`, identifying all workflows, their constituent tasks, and their relationships.

Abide by the requirements and constraints established in both documents.

For each workflow, create a uniquely named subdirectory within `workflows/` containing the following two files.

## 1. WORKFLOW_DESCRIPTION.md

Define the functional contract of the workflow, analogous to a well-written function specification.

Include:

- **Purpose:** What the workflow accomplishes and why it is necessary.
- **Inputs:** Information, artifacts, or conditions required to execute the workflow.
- **Outputs:** Expected results, artifacts, and changes in system state.
- **Preconditions:** Conditions that must be satisfied before execution.
- **Steps:** A concise description of each constituent task, preserving the logical ordering, dependencies, and conditional execution defined in the workflow sketch.
- **Completion conditions:** What constitutes successful, unsuccessful, or unnecessary execution.
- **Constraints:** Relevant scientific and functional requirements that must be preserved.

Keep the description concise but sufficiently self-contained for an independent agent to understand and design a solution to the workflow.

## 2. EVALUATION_CRITERIA.md

Define the criteria against which a proposed solution to the workflow should be evaluated, independent of its implementation.

Derive the criteria from the workflow's purpose, functional contract, and relevant requirements in `SPECIFICATION.md`.

Consider, where applicable:

- Functional completeness and correctness.
- Quality, accuracy, and scientific rigor of outputs.
- Satisfaction of input and output requirements.
- Correct handling of dependencies, conditions, and exceptional cases.
- Compatibility with upstream and downstream workflows.
- Preservation of relevant scientific and operational constraints.
- Simplicity, efficiency, and avoidance of unnecessary complexity.

Make each criterion specific, independently assessable, and meaningful to the particular workflow. Describe what satisfactory performance would look like, rather than merely naming desirable qualities.

Distinguish mandatory acceptance criteria from qualitative dimensions along which otherwise valid solutions may differ.

## General constraints

- Remain implementation-agnostic. Do not prescribe programming languages, models, LLM calls, agents, frameworks, schemas, or technical architecture.
- Preserve workflow and task identifiers from the workflow sketch.
- Ensure consistency between workflow inputs, outputs, and dependencies across all descriptions.
- Derive requirements from the source documents rather than introducing unnecessary functionality.
- Flag ambiguities or inconsistencies rather than silently resolving them.
- Avoid generic or redundant evaluation criteria that do not meaningfully assess the workflow.
- Keep both documents minimally sufficient. Do not repeat the entire system specification.
- Do not modify the source documents or begin implementation.

After creating the files, review them collectively to ensure that the workflow descriptions form a coherent system and that their evaluation criteria adequately capture the requirements of each workflow.