# Release Checklist

Steps for publishing a new grammar release. Releases are tagged
`vYYYY.MM.REV` (see [Versioning](#versioning) below).

---

## 1. Pre-release

- [ ] All CI checks pass on `main` (`make ci`)
- [ ] Grammar compiles and all examples parse (`make test`)
- [ ] grammars-v4 contribution builds and verifies (`make contrib`)
- [ ] No grammar drift from generator output (`make lint`)

## 2. Bump version

```bash
make bump-revision          # e.g. 2026.01.0 → 2026.01.1; CHANGELOG.md [Unreleased] → [2026.01.1], new empty [Unreleased]
# watch-upstream resets to YYYY.MM.0 for a new year or month, or increments REV within the same month,
# and does the same with CHANGELOG.md, adding an entry naming the OMG release

make version                # confirm the new version
```

- [ ] Version bumped in `scripts/config.json`
- [ ] `CHANGELOG.md`'s `## [Unreleased]` section lists the version's changes, with migration notes for breaking changes; `make bump-revision` turns it into the version's section, which the release notes include, and adds a new, empty `[Unreleased]` above it

## 3. Update Patch.md

```bash
make generate
```

## 5. Commit changes

## 6. Merge to main

- [ ] Open a PR (or push directly if appropriate)
- [ ] CI passes on the PR
- [ ] Merge to `main`

## 7. Automated release

The `generate.yml` workflow handles the rest automatically on merge to `main`:

- [ ] GitHub Release created with tag `vYYYY.MM.REV`
- [ ] Grammar artifacts attached (`SysMLv2Parser.g4`, `SysMLv2Lexer.g4`, `SysMLv2Lexer.tokens`)
- [ ] Contribution artifact uploaded (`grammars-v4-sysmlv2-YYYY.MM.REV`)

## 8. Post-release (if updating grammars-v4)

- [ ] Copy `contrib/sysml/sysmlv2/` into your [antlr/grammars-v4](https://github.com/antlr/grammars-v4) fork
- [ ] Add `<module>sysml/sysmlv2</module>` to the root `pom.xml` (first submission only)
- [ ] Run `cd sysml/sysmlv2 && mvn clean test`
- [ ] Open/update PR against `antlr/grammars-v4:master`

---

## Versioning

Format: **`YYYY.MM.REV`**

| Segment   | Meaning                                                      |
|-----------|--------------------------------------------------------------|
| `YYYY.MM` | Derived from the OMG release tag (e.g. `2026-01` → `2026.01`) |
| `REV`     | Revision counter — starts at `0`, incremented per release    |

- `REV` resets to `0` when the OMG release year or month changes (handled by `watch-upstream.yml`).
  Same-month upstream updates (e.g., `2026-09.1`) increment the current grammar revision.
- Use `make bump-revision` (or `python scripts/bump_version.py`) to increment `REV`; it turns
  CHANGELOG.md's `## [Unreleased]` section into the new version's and adds a new, empty one
- Use `make bump-revision` with `--dry` flag to preview without writing changes

## When to release

| Scenario                          | Action                                  |
|-----------------------------------|-----------------------------------------|
| New OMG spec release detected     | `watch-upstream` opens PR → merge → auto-release (new year or month: `YYYY.MM.0`; same month: increment `REV`) |
| Grammar bug fix or improvement    | `make bump-revision` → `make generate` → merge → auto-release |
| Generator patch (no grammar change) | No release needed (grammar unchanged)  |
| CI/tooling-only change            | No release needed                       |
