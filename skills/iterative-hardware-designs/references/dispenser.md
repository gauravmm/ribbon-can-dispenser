# Worked example · Ribbon dispenser

Paths below are relative to the repository root. The [policy](../../../sim/FUZZING.md) and [trial report](../../../studies/search/README.md) contain the decisions and records.

## Objective and evidence

The task was to load and dispense thirteen cans in a 418 mm deep, 165 mm high envelope with two print pieces and the existing joint. Keep the nominal lane at 144 mm. Guide a misaligned placement mechanically and preserve the original release distribution.

A loads four cans onto five, B removes one from thirteen, C removes two from eight. Each action allows eight seconds, a 5 mm gap and 0.4 seconds of settling. The normal integration step is 0.125 ms. At least 359 of 360 historical randomized sequences and all six controls must pass. Only then open 200 fresh inputs per scenario plus three controls. Require at least 597/600 and all controls. Escape, invalid start, numerical failure or height above 165 mm blocks acceptance. Shared rack draws across scenarios mean the aggregate is an observed equal-weight fraction.

## Experiments and branches

- Save closed-wall v9 at 8e13b2a. Earlier comparisons rejected the rounded pickup in favor of the flat seat. The steep heel and rear guide tied at 353/360. The guide helped double pickups but introduced loading failures. Keep the simpler heel and test a closed return separately.
- Spend about ten minutes per fuzz campaign and roughly three minutes per focused comparison, with two or three comparisons per campaign. Keep seeds 100325 and 100326. In sim/refuzz.py mix original failures, ordinary inputs, previous families and fresh draws. Vary pitch, twist, seam step, rolling resistance and yaw within sim/first.json. Change one quantity at small radius to localize a cause. Combine extremes to find interactions. Four campaigns yielded 1,335 failures among 3,107 valid discovery inputs and two invalid starts. Campaign four alone reached 33.8%. Keep it intact.
- v11 cleared all six baseline failures but scored 349/360. v12 fixed loading, then pinched the last can at the narrow tolerance and caught another on the pickup brace. v13 relieved that brace and passed 359/360. It failed seed 720101 at 593/600. Retire that seed, preserve all seven failures and do not reuse it for independent validation.
- Contact replay separated a seam catch from two-ended sill contact. In screen 10 the lead-in alone passed 43/50, relief alone 44/50, both at the same settings 46/50, and the deeper combination 48/50. Branch the entrance bevel separately. Moving its peak from 100 to 94 mm with 1.65 mm projection and 1.2 mm rise cleared 166/168 final stress cases. Do not silently center the cans.
- v14 passed 360/360 and 597/600 on 720102. The three fresh failures were loads. A mutated A-056 still stalled at half the timestep. Test real shelf clearance, the printed 140.7 mm bevel throat, seam flare and damp surfaces. Neither seed is unseen any longer.

## Reproduction

Use the repository simulation environment, SolidCraft CLI, NumPy and MuJoCo. Run from the root.

```sh
make test
make evals
```

The first command includes an isolated CAD rebuild, 25 joint checks, 44 inlet and wall measurements and a centered 58 × 140 mm gauge following 5,010 path samples. The 0.05 mm mesh allowance is for tessellation. A single centered sweep cannot establish skew performance.

The second command runs sim/accept.py on the four frozen panels and sim/witnesses.py on historical failures. Use a new output directory for a new run, or supply EVAL_DIR to resume identical inputs. For new designs, use sim/validate.py and an unexposed seed according to the policy. Do not treat replaying 720102 as new evidence. The archived mutations include full inputs because a seed and case number alone can identify multiple variants.

Use sim/lineage_movie.py on the generated history directory to render perspective excerpts. Clip labels identify the case and highlighted can. The [version history](../../../studies/index.html) connects the physical features, their results and the archived studies.
