# Evidence and release policy

- Proposed: an idea or implementation that has not been executed.
- Checked: static validation completed; runtime behavior remains unknown.
- Tested: include exact command, tool version, environment, date and result.
- Released: verify the remote commit and public availability; local archives are not releases.

For performance claims, compare identical tasks, inputs, model settings and hardware. Report baseline, metric, repetitions and observed variation. Do not infer token savings from character counts alone. For local models, check licenses for weights separately from runtime code and test only within available memory.

Use a new, sanitized export for public repositories. Never make an existing private repository public as a shortcut. Scan Git history as well as current files. Avoid paid services or external side effects unless explicitly approved.
