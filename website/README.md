# Cascade cost audit: website

Static Vite/TypeScript viewer of saved aggregate results, with 32 comparison cases, pinned-case comparison, deterministic playback and JSON exports.

## Public viewer build

The public source intentionally excludes private rerun workspaces, dataset rows, model responses and gold labels. Use the explicit aggregate mode:

```
npm ci
SITE_URL=https://harsh-cascade-cost-audit.dhruv249983.chatgpt.site npm run build:public
npm run check
npm run preview
```

Tested with Node 24.24.0 and Python 3.14.7. The build's Python scripts use the standard library. `build:public` verifies 17 pinned aggregate/released-table inputs and every displayed study value. It does not claim raw-output or timestamp-window validation.

## Strict original-input integrity

With access to the complete original package and its matching relative cache layout, use `ABC_VALIDATION_INPUT_ROOT=/absolute/original/package npm run build`. This mode preserves all 90 historical input hash checks and fails if an original is absent or changed. It never silently falls back to aggregate mode. Both modes reproduce the same data.json bytes. Neither mode executes model generation or reruns A6 timeline checks.

The current extracted-archive audit remains partial: 865 of 883 A6 checks pass, and 18 modification-time checks remain failed. The original saved 883/883 record is kept as historical evidence. The current status is shown on the page and served under verification/current-a6-status.json.

The noindex/robots policy is retained. Font, icon and motion licenses are served under licenses/. Released prices and accuracies are historical points, not current provider quotes. Public-source and hosting proofs are recorded separately.

## Public viewer build

See [PUBLIC_BUILD.md](PUBLIC_BUILD.md) for the saved-viewer build and the separate research regeneration commands.
