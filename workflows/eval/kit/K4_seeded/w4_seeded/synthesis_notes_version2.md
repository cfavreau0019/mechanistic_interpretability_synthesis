# Synthesis notes: version 2

Mode: incremental. Baseline: version 1 (approved).

## Input papers

| Paper | Status in candidate |
|---|---|
| nanda2023emergent | Integrated (§3, §4) |
| lindner2023tracr | Integrated (§6, §7) |

## Changes to the baseline

1. §3: added Nanda et al.'s linear board representation and steering result.
2. §4: revised the statement of Li et al.'s conclusion. Justification: Nanda et al. show that linear probes for the
   board colours (black, white, empty) reach over 99% accuracy (their Table 1), so Li et al.'s linear-probe error
   rates were incorrect and their nonlinearity conclusion no longer holds.
3. §2: reworded the sentence on evaluation criteria for concision.
4. §6: added Tracr as a source of ground truth. New term: "compiled transformer". It fits the existing section on
   evaluating interpretations, so no new section was created.
5. §5: added a sentence on superposition at scale.
6. §7: added an open question on transfer from compiled to trained models.

## Structural limitations

None identified.
