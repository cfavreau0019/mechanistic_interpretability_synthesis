# Task: Evaluation-Driven Workflow Design and Implementation

Develop and implement each workflow using `SPECIFICATION.md`, the latest `WORKFLOW_SKETCH_v#.md`, the corresponding `WORKFLOW_DESCRIPTION.md` and `EVALUATION_CRITERIA.md`, and relevant forum discussions.

Use the workflow pseudocode as the functional backbone of the implementation.

Follow the development process below.

## 1. Establish interfaces and dependencies

Review the workflows collectively to establish compatible inputs, outputs, shared responsibilities, and dependencies.

Identify consequential design decisions that affect multiple workflows and coordinate their resolution before implementing dependent functionality.

## 2. Establish evaluation methods

For each workflow, determine how proposed implementations will be evaluated against its established evaluation criteria.

Develop appropriate test cases, representative inputs, expected outcomes, and evaluation methods before committing to an implementation approach. Distinguish criteria requiring deterministic verification from those requiring qualitative or scientific judgment.

## 3. Design the simplest sufficient solution

Create an `ARCHITECTURE.md` file in each workflow directory describing the proposed implementation of its constituent tasks, interfaces, dependencies, and consequential design decisions.

Begin with the simplest approach likely to satisfy the requirements. Favor basic Python and existing functionality. Consider LLM inference, external tooling, and more sophisticated approaches where they are necessary or offer a meaningful improvement against the evaluation criteria.

Treat architectural decisions as provisional until supported by evaluation.

## 4. Implement and evaluate

Create `workflow_#.py` in each workflow directory, following its pseudocode and proposed architecture.

Implement workflows incrementally, respecting their dependencies and testing their compatibility as development progresses.

Evaluate each implementation against the established criteria. Where deficiencies are identified, refine the implementation or consider alternative approaches. Retain additional complexity only when justified by requirements or demonstrable improvements.

## 5. Finalize and document

Ensure that each `ARCHITECTURE.md` accurately reflects the resulting implementation and explains consequential design decisions.

Record evaluation results, limitations, and unresolved issues in an `IMPLEMENTATION_EVALUATION.md` file within each workflow directory.

Verify that the workflows collectively satisfy the system specification.

## General principles

- Prioritize correctness, scientific rigor, and the simplest sufficient solution.
- Preserve established functional requirements and evaluation criteria.
- Evaluate alternatives where meaningful, but avoid unnecessary experimentation.
- Raise consequential cross-workflow issues in the forums.
- Preserve important decisions, evidence, and evaluation results in repository artifacts.
- Do not silently modify requirements or evaluation criteria to accommodate a solution.
- Keep development and refinement bounded by meaningful improvements rather than pursuing indefinite optimization.