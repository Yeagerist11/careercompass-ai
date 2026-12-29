# Competition submission checklist

- [x] Review the [eight-stage evidence index](evidence-pack.md), [README](../../../README.md), screenshots and synthetic evaluation.
- [x] Run local regression tests, browser journeys, audits and MLflow verification. Record limitations.
- [x] Verify the automation candidate ZIP and sidecar. Extract it into a fresh directory, migrate SQLite, seed the synthetic demo and build the frontend.
- [ ] Confirm the final ZIP checksum and run the judging walkthrough on the submission machine.
- [ ] Confirm model, reasoning effort and human review in the [usage log](../codex-usage-log.md) wherever the interface provides them.
- [ ] Review the Git email disclosure and authorize the exact commit and repository before pushing. Check repository visibility and licensing choices.
- [ ] Inspect actual GitHub Actions results for the release revision, including PostgreSQL and Docker. Record run links and verify the downloaded source artifact.
- [ ] If using a hosted demo, obtain separate deployment approval and verify HTTPS, storage, restores and monitoring. Otherwise use the local archive.
- [ ] Check the current competition form and eligibility rules. Confirm repository access, demo instructions, evidence links and any required video or declarations before submitting.
