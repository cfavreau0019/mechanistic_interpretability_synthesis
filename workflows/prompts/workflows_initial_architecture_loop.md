# Task: Design and Implement the Workflows

Develop an implementation of each workflow using the following sources as context:

- `SPECIFICATION.md`
- The latest `WORKFLOW_SKETCH_v#.md`
- The corresponding `WORKFLOW_DESCRIPTION.md`
- The corresponding `EVALUATION_CRITERIA.md`
- Relevant forum discussions and established project decisions

For each workflow, create the following files in a respective workflow directory, one directory for each workflow inside the workflows folder.

## ARCHITECTURE.md

Describe the proposed technical realization of the workflow, using its algorithmic pseudocode as the control-flow backbone.

For each constituent task, identify:

- The proposed implementation approach and its rationale.
- Relevant inputs, outputs, and interfaces.
- Required dependencies, tools, or inference capabilities.

Consider alternative approaches where meaningful. Justify consequential design decisions against the established evaluation criteria.

Keep the architecture concise and sufficiently detailed to guide implementation.

## workflow_#.py

Implement the workflow according to its architecture, preserving the functional responsibilities, logical ordering, and conditions established in the workflow sketch.

Favor straightforward Python and existing reusable functionality. Introduce LLM inference, agentic execution, or additional tooling only where required or where there is a specific, observable benefit relative to the evaluation criteria.

## Design and implementation principles

- Prioritize the simplest sufficient implementation rather than unnecessary abstraction or agentic complexity.
- Consider dependencies across workflows and establish compatible interfaces before implementing dependent components.
- Identify opportunities to reuse functionality without prematurely generalizing it.
- Preserve scientific accuracy, reproducibility, provenance, and knowledge integrity.
- Raise consequential cross-workflow issues or design proposals in the forums and coordinate their resolution.
- Document assumptions, unresolved decisions, and implementation limitations.
- Verify each implementation against its established evaluation criteria, creating appropriate tests and documenting any criteria that cannot yet be verified.

Establish architectural decisions before implementing the corresponding workflow. Review the architectures collectively for compatibility and consistency, and revise them where necessary.

Do not silently modify functional requirements, workflow definitions, or evaluation criteria to accommodate an implementation. Where changes appear necessary, raise and justify them separately.