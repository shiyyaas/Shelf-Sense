# BioTrack agent instructions

## Research policy (required)

Before starting any research task, read [CORE.md](CORE.md) for BioTrack's scope. Search the repository for related terms and read relevant studies, linked sources, documentation, code, and Git history. Check any research and evidence indexes that exist. If repository access is unavailable, disclose the limitation.

- If current work fully answers the question, summarize the findings and link the relevant files. Explain why further research was unnecessary.
- If evidence is missing, outdated, or disputed, or the user requests deeper investigation, identify the gap and focus on it. Update the existing study when practical. Create a separate study for a distinct question and link it from any relevant indexes.
- Distinguish prior findings, newly verified evidence, proposals, and measured BioTrack results. Cite sources and describe the conditions of any experiment performed.
- For wildlife studies, check how well the evidence applies to Kerala and the Western Ghats. For example, report which species and lighting conditions a camera-trap benchmark covers. For detection rates, document the encounter interval and active camera-trap nights.
- After completing each research task, commit useful findings and supporting notes to the repository alongside the study. Only when they add genuine clarity or analytical value, also generate and commit supporting visuals and data—such as images, graphs, maps, diagrams, tables, or datasets. Store these assets in `docs/research/assets/<study>/` and embed or link them in the study with captions explaining what they show.
- Cite each source and record reuse terms. If redistribution is restricted or unclear, link to the original and summarize the relevant information. For original graphs, include the shareable data or calculations and label illustrative examples clearly.
- Remove identifying details and sensitive wildlife locations from files and embedded metadata before committing.

Apply this policy across BioTrack, including ecological methods, datasets, models, GIS, alert reliability, interface design, technology choices, and field hardware.

## Remote builds and releases (required)

Run all official BioTrack builds, automated build validation, research builds, and releases remotely through GitHub Actions. Do not compile or package BioTrack on the owner's laptop.

- Use the local checkout for editing, design review, and Git operations. Commit and push changes to GitHub, then trigger or monitor the relevant workflow.
- When a component needs a new build target, add or extend a workflow and choose a runner suited to that target. Apply this rule to future implementation plans.
- Check the workflow result and logs before reporting success. Fix failures in the source or workflow, push the correction, and rerun remotely.
- Use workflow artifacts for development and research testing. Download them to the target device when manual validation is needed. Report CI results separately from camera compatibility, offline processing, inference speed, and alert delivery tests. Use test recipients for simulated alerts.
- Keep credentials, identifiable field footage, and sensitive wildlife coordinates out of public artifacts and logs. Publish a release only when the owner requests one.
