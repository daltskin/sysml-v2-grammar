# Changelog

## [2026.09.2]

### Migrating from 2026.09.1

- SDKs: each target's SysML files moved from `<Language>/` to `<Language>/sysml/`; the KerML files are in `<Language>/kerml/`. `manifest.json` names each grammar's folder, lexer, parser and packages under `grammars`.
- PHP SDKs: the SysML classes moved from the global namespace to `SysML\`, and their contexts from `Context\` to `SysML\Context\` (for example `SysML\SysMLv2Parser`, `SysML\Context\NameContext`); the KerML classes are in `KerML\`.
- `grammar/PATCHES.md` is now `grammar/SysML-PATCHES.md`.

### Fixed

- The conformance runner always tests the current grammar of each language.

### Changed

- **Breaking:** the SDKs have one folder per grammar, `<Language>/sysml/` and `<Language>/kerml/`.
- **Breaking:** the PHP SDKs have one namespace per grammar, `SysML\` and `KerML\`, so both can be loaded in one PHP process; `sdk_packages` in `scripts/config.json` sets them.
- **Breaking:** `grammar/PATCHES.md` is renamed `grammar/SysML-PATCHES.md`.
- The patches are in `scripts/patches.json`, each with the languages it applies to; `scripts/config.json` has a `sysml` and a `kerml` section.

### Added

- A KerML grammar (`KerMLLexer.g4`, `KerMLParser.g4`), generated from the KerML KEBNF, with its SDKs and conformance tests. It reads strings, names, white space, notes and comments exactly as the SysML grammar does.
