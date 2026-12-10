# Task: Derive Algorithmic Workflows from the System Specification

## Background

This repository is intended to implement a continuously evolving mechanistic interpretability (MI) research synthesis system.

The system should discover relevant scientific literature, curate a research corpus, extract and synthesize scientific knowledge, maintain an evolving research summary, critically evaluate changes to that summary, and refine its representation of scientific knowledge over time.

The longer-term vision is for this repository to serve as a scientific knowledge foundation for a broader AI research harness, potentially supporting:

- Research knowledge graphs.
- Mechanistic interpretability methodologies and tooling.
- Scientific hypothesis generation.
- Experimental design.
- Dataset development.
- Identification of research gaps and opportunities.
- Other research agents consuming the accumulated scientific knowledge.

The system should be modular, reproducible, extensible, and capable of operating repeatedly without degrading the integrity of its scientific knowledge.

The intention is not necessarily to build a conventional autonomous agent. Rather, the system may combine deterministic operations, probabilistic inference, scientific reasoning, and agentic capabilities wherever appropriate.

## Development philosophy

I want the development process itself to be explicitly represented through persistent, self-contained repository artifacts, rather than having important design reasoning exist only within agent conversations.

The intended progression is broadly:

1. System specification — what the system must accomplish.
2. Workflow and task decomposition — what operations are required and how they relate.
3. Architectural design — how those operations should be implemented.
4. Implementation — the executable realization of the design.
5. Testing and evaluation — verification that the implementation satisfies the specification.

Each stage should inform subsequent stages, while remaining independently inspectable and revisable.

We are currently concerned with the second stage: workflow and task decomposition.

## Instructions

Read `SPECIFICATION.md` in its entirety and independently derive the algorithmic workflows necessary to satisfy its requirements.

Before making architectural or implementation decisions, consider:

- What distinct workflows are required?
- What discrete tasks constitute each workflow?
- Which tasks can be reused across workflows?
- What dependencies exist between tasks?
- Where are conditional branches, iterations, or termination conditions required?
- What information or artifacts flow between tasks?
- How does the system behave during its initial execution versus subsequent executions?
- How should unsuccessful, incomplete, or unnecessary operations affect the workflow?
- Are all substantive requirements in the specification represented?

Decompose the system at a meaningful functional granularity. Avoid both overly broad tasks that conceal important operations and excessively granular tasks that prematurely prescribe implementation details.

Do not assume that the entire workflow should be performed by one agent, one prompt, or one program. Equally, do not prematurely assume that multiple agents are necessary.

## Deliverable

Create a file named `WORKFLOW_SKETCH.md` containing a concise algorithmic representation of the system's workflows using YAML-formatted pseudocode within Markdown.

The representation should:

- Identify the main execution workflow.
- Identify distinct, reusable subordinate workflows where appropriate.
- Assign stable identifiers to workflows and tasks.
- Express task ordering, conditional execution, iteration, and termination.
- Make important dependencies explicit.
- Use approximately one line per task.
- Use descriptive, action-oriented task names.
- Remain easy for both humans and AI agents to inspect and modify.
- Be sufficiently self-contained to inform subsequent architectural design without requiring access to this conversation.

Use YAML as a lightweight representational format, not as an executable workflow configuration or a commitment to a particular orchestration framework.

## Constraints

- Keep the document lightweight and concise.
- Treat `SPECIFICATION.md` as the authoritative source of functional requirements.
- Independently derive the workflow rather than simply reproducing any existing task decomposition.
- Do not prescribe programming languages, software libraries, models, inference strategies, agent frameworks, or specific implementation mechanisms.
- Do not design detailed schemas, prompts, skills, classes, or scoring rubrics at this stage.
- Do not modify the specification or begin implementing the system.
- Distinguish requirements derived from the specification from additional assumptions or proposed operations.
- Briefly identify any significant ambiguities, missing requirements, or unresolved workflow decisions outside the YAML sketch.

Before finalizing, review the proposed workflows against the specification to identify omissions, redundancies, unnecessary complexity, and incorrect dependencies.

The objective is to establish a minimal but sufficiently complete algorithmic skeleton upon which the subsequent architectural design can be based.
