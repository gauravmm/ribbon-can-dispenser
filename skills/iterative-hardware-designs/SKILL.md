---
name: iterative-hardware-designs
description: Improve physical hardware through parametric CAD, geometric checks, failure-seeking simulation, matched design branches and held-out validation. Use for mechanism optimization, fit and clearance, printability, regression testing, or documenting how a design evolved across prototypes.
---

# Iterative hardware design

Use the [dispenser example](references/dispenser.md) for concrete test definitions, time budgets, branch decisions and repository commands. Adapt those numbers to the brief.

## Define success before tuning

1. State the physical job, user actions, operating sequence, constraints and permitted design variables. Separate hard limits such as envelope and interfaces from preferences such as part count and cost. Ask only about unresolved decisions that would change the design.
2. Choose a measurable outcome per scenario. Define initial poses, valid inputs, scoring window, settling criterion, tolerances, scenario weights, minimum sample size, control requirements and stop condition. Record which violations veto a design regardless of its mean score. Decide whether the target describes an observed fraction or a statistical lower bound.
3. Preserve the baseline CAD, print orientation, assembly notes, solver settings, seeds and known outcomes. Commit or checkpoint before editing. Give each candidate a parent and a feature delta. Never overwrite a failed branch or quietly alter the scorer.
4. Establish three distinct datasets. Keep an immutable reference bank with controls, a changing discovery corpus, and an untouched validation set. Freeze the validation rule before seeing outcomes. Choose a time or resource budget and a plan for unsuccessful rounds.

## Turn observations into executable checks

- A **test** makes a deterministic assertion without simulating dynamics. Rebuild in isolation. Check body count, closed solids, dimensional bounds, fastener and tool access, assembly interference, structural thickness and manufacturing limits. Check the exported geometry and the delivered package too.
- For a moving part, prescribe a continuous route from entry through release. Sweep the actual envelope or a conservative gauge, including both ends, through each transition. Log the closest point, counterpart, section and clearance. Bound sampling error or refine around minima. Distinguish allowed rolling contact, mesh tolerance and real clearance. Include a deliberately bad fixture to exercise the rejection path.
- An **eval** runs a specific reproducible physical scenario. Store the exact sampled inputs, starting state, geometry digest, seed, timestep, solver and success predicate. Freeze a failing replay before trying a fix. Preserve the triggering action and the contact or pose that distinguishes the mode. Replaying an old failure on its original design and fixing it on a new design have different expected outcomes.
- Cross-check CAD datums with collision geometry. Call out simplified surfaces, friction, fluid or joint assumptions. Recheck decisive cases with smaller timesteps or finer meshes. If rankings change, report sensitivity and plan a bench measurement. Never improve a score by silently restricting user behavior or reducing the modeled envelope.

## Search for failures

Use a bounded coarse sweep to locate difficult regions. Include manufacturing variation, operating conditions and placement errors. Keep the nominal design variables separate from these nuisance variables.

- Seed **every** campaign with original controls and reference inputs, new independent draws, and prior failures stratified by action, location and mechanism. Keep rare modes and slow passes. Deduplicate by full inputs and geometry, retaining provenance.
- Explore both sides of a failure boundary. Mutate one variable at a time for diagnosis, then combine variables and test paired extremes. Use smaller local perturbations near persistent failures and larger jumps to escape a single family.
- A useful starting target is **40–50% failures in discovery**. Below that range revisit failing parents more often or narrow the radius. Above it widen the radius and add fresh draws or nearby successes. Preserve broad coverage and all results. Log impossible starts and numerical errors separately. Never delete successes or count correlated mutations as a reliability sample.
- Persist each result as it completes. On resume check the input and model digests, skip completed identities, advance past duplicate proposals and honor elapsed wall time. Save panels before launching comparisons.

## Branch, compare and decide

For each mode, inspect the last moving frames, first lost contact, offending surfaces and reaction forces. Use perspective and top views for tilt, skew or wedging. Test competing causes with matched counterfactuals.

1. Sketch more than one remedy. Start with independent feature branches and a baseline. Prefer a physical affordance where a human action is part of the problem.
2. Compare single changes and their combination on the same panel of controls, old failures, recent discoveries and representative ordinary cases. Track newly introduced failures, peak loads, contact margins and collateral regressions across other actions.
3. Spend two or three focused rounds per search when practical. Widen the panel for finalists. Prefer simpler construction and larger margins when performance is comparable. Record why each feature was retained, changed, abandoned or revisited.
4. Rebuild the selected CAD and rerun geometry tests, then the entire reference gate. Lock one candidate before opening validation. If validation fails, report it, move the exposed sample into development and reserve a new seed. Retain the original bank. Continue within the agreed stopping policy.

## Deliver evidence

Report counts and denominators by scenario, controls, unsafe outcomes, sensitivity and remaining prototype risks. Keep discovery, targeted comparisons and validation separate. State repeated selection and shared-seed limitations. Archive the source, exact manufacturing exports, assembly instructions, test commands, full records and minimal annotated failure replays. Show feature lineage with fork, merge and rejection decisions. Preserve existing links and publish only when authorized.

End with physical checks tied to the least certain assumptions. Use measured results to calibrate the next iteration while preserving the prior model and its evidence.
