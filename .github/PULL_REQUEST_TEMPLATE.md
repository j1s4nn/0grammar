# Pull request

## What changed

<!-- one paragraph, imperative mood -->

## Phase

<!-- P0..P7, or "docs" for cross-phase changes -->

## Checklist

- [ ] Every TODO for this phase in `docs/PLAN.md` is checked, or the PR explains why not
- [ ] Gate metrics are recorded with an artifact path or CI run id (not prose)
- [ ] `cargo fmt --all -- --check` passes
- [ ] `cargo clippy --workspace --all-targets -- -D warnings` passes
- [ ] `cargo test --workspace` passes
- [ ] `docs/REQUIREMENTS.md` updated if behaviour changed
- [ ] `tracker.md` updated
- [ ] No secret, token, key, model weight, or dataset is included
- [ ] If this is a phase completion: audit written and the user has been asked to start the next phase

## Evidence

<!-- benchmark JSON, CI run URL, screenshot, test output -->

## Risks / rollback

<!-- what breaks if this is wrong, how to revert -->
