# Changelog

## [Unreleased]

### Fixed

- SysML: `then` with no source is accepted before a decision, merge or action in an action body, as in SysML 7.17.4 (`then decide decision1;`, `then decide;`, `then merge merge1;`, `then action a2 { }`). Before, these did not parse.

## [2026.10.0]

### Changed

- The `watch-upstream` workflow checks for a new OMG release daily at 06:17 UTC instead of weekly, away from top-of-hour scheduling load.
- The SysML and KerML grammars are regenerated from OMG release `2026-10`.

## [2026.09.3]

### Added

- Every grammar version gets its `CHANGELOG.md` section, which the release notes include (`scripts/changelog.py`). `CHANGELOG.md` always starts with a `## [Unreleased]` section, where a pull request adds its changes. `make bump-revision` turns it into the new version's section and adds a new, empty `[Unreleased]` above it, and stops without changing anything if it has no entries. The `watch-upstream` workflow adds an entry naming the new OMG release to it before doing the same.

### Migrating from 2026.09.2

- SysML parsers must be regenerated: rule numbers change, and the SysML grammar no longer has the KerML rules it reached only through KerML's alternatives of a production SysML defines itself (`relationshipOwnedElement`, `ownedRelatedElement`, `payloadFeatureMember`, `prefixMetadataFeature`, `metadataBodyElement`, `metadataBodyFeatureMember`, `metadataBodyFeature`, `ownedMultiplicityRange`, `multiplicityBounds`).
- Text with KerML notation in a SysML document no longer parses: `typed by`, a feature typing declared on its own, KerML elements in a relationship body (a dependency's, alias's or import's), `flow all`, and KerML features in a metadata body. SysML writes `:` or `defined by`, and a relationship body holds annotations only.
- SysML: a name `crosses`, `language` or `locale` must now be quoted (`'language'`).
- SysML: the rules `endFeatureUsage` and `endOccurrenceUsageElement` are removed. An end occurrence usage has its `end` and owned cross feature in its `occurrenceUsagePrefix` (`endUsagePrefix`); an end without a kind keyword is a `defaultReferenceUsage` that starts with `END`; an owned cross feature that is a usage prefix only (`end ref part c;`) is an `ownedCrossFeaturePrefix`.
- SysML: KerML's feature declaration in an end no longer parses (`end all c;`, `end c chains a.b;`, `end c ~ A;`), nor an owned cross feature without a kind keyword after it (`end e c : A;`), nor `individual` or a portion kind after `end`.

### Fixed

- **Breaking:** in the SysML grammar, a production the SysML KEBNF defines replaces KerML's production of the same name instead of adding its alternatives to KerML's (SysML 8.1, 8.2.2). A production only the KerML KEBNF defines stays. The KerML grammar and the lexers are unchanged: a lexical rule both define keeps the alternatives of both, so the reserved keywords of both KEBNF files stay in the SysML lexer. Generation stops with an error if a KEBNF file defines a rule twice.
- A relationship body in SysML holds annotations only (SysML 8.2.2.2); before, a sequence of bare names (`alias R for a { x y z }`) parsed as feature typings.
- SysML: the keywords accepted as names follow SysML's reserved-keyword list (SysML 8.2.2.1.2, KerML 8.2.2.6). The 33 words only KerML reserves, such as `class`, `struct` and `namespace`, are now names; `crosses`, `language` and `locale` are reserved. `new` stays reserved (KerML 7.4.9.3). The parse tree shape of `name` is unchanged.
- **Breaking:** SysML: ends are declared as SysML 7.13.2 declares them, with `EndUsagePrefix` (SysML 8.2.2.6.2). An owned cross feature, a usage prefix and a usage declaration, goes between `end` and the kind keyword (`end e : A part c;`, `end in e part c : A;`, `end [0..*] ordered part c : A;`, `end ref part c;`), and an end without a kind keyword is a reference usage named by the end (`end c : A;`). Before, an end without a kind keyword had KerML's feature declaration after an owned cross feature that took the end's name, and an end occurrence usage took only a name, a multiplicity and `nonunique` after `end`.
- SysML: a generated parser's first parse of a model is much faster: usage declarations no longer need full-context prediction, which the former end without a kind keyword caused in every usage declaration.
- SysML: an alias in a definition or usage body, and in a requirement, view definition, view or body expression body, is an `aliasMember`, as in a package body (SysML 8.2.2.6.1). Fix 25 no longer copies its tokens into `definitionBodyItemContent`, which loses its `ALIAS` alternative.

### Changed

- Fixes 11, 12, 15, 24 and 35 are rewritten against SysML's productions, with the same effect; Fix 35 no longer removes an alternative. Fix 15 now only adds `EOF` to `rootNamespace`.
- Fixes 60 and 61 add ends to occurrence usages and to default reference usages, as additions to the BNF of SysML 8.2.2.9.2 and 8.2.2.6.3 citing 7.13.2; Fix 62 lets an owned cross feature be a usage prefix only. Fixes 24, 26, 40, 43 and 54, and Fix 38's `endUsagePrefix` and `featurePrefix` items, are removed. `scripts/EndUsageGrammarTest.py` replaces `scripts/EndOccurrenceGrammarTest.py`.
- Fixes 18b, 18c, 18d, 18e, 19 and 21 are removed: they undid or merged the union of KerML's and SysML's alternatives, which the generator no longer makes.
- Fix 44 generates the `unreservedKeyword` rule from the SysML KEBNF's `RESERVED_KEYWORD` production instead of a hand-written list. Generation fails if upstream changes the `name` rule.

### Compatibility notes

- A payload with a value only, with or without a name, parses, as in the SysML v2 Pilot Implementation (Fix 59): a flow's or message's payload (`flow of v = 1 from a.x to b.y;`, `flow of = 1 …`) and an accept action's payload parameter (`accept = 1;`, `accept = 1 via p;`). This is a departure from SysML 8.2.2.16, whose `PayloadFeature` has no such alternative.
- SysML: a name `crosses`, `language` or `locale` must now be quoted (`'language'`).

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

## [2026.09.0]

### Compatibility notes

- Typed ends in action bodies now parse, including the September library's
  `Flows::messages` source and target ends. The same support applies to shared
  non-behavior body items in states, calculations and cases.
- This is an explicit departure from the published SysML 2.0 BNF
  (8.2.2.9.2 and 8.2.2.17), consistent with the OMG library and the Pilot's
  `OccurrenceUsagePrefix`. It extends the existing end-occurrence support,
  rather than changing the downloaded library or excluding it from conformance.
  [PR #18](https://github.com/daltskin/sysml-v2-grammar/pull/18) tracks the
  discrepancy. Remove the compatibility alternative when the upstream BNF
  provides the equivalent route; generation fails if the expected body rule
  changes. See generated [Fix 54](https://github.com/daltskin/sysml-v2-grammar/blob/v2026.09.2/grammar/SysML-PATCHES.md#fix-54-allow-typed-ends-in-shared-non-behavior-body-items)
  for the evidence and regression tests.
