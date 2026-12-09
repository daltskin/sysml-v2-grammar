# Grammar Patches

Post-generation patches applied to the ANTLR4 grammar to fix known issues in the
OMG SysML v2 KEBNF specification when translated to ANTLR4.

- **Grammar version**: `2026.09.2`
- **OMG release**: `2026-09.1`
- **Total patches**: 54
- **Applied**: 52
- **Skipped**: 2

## Expression scope ledger

The expression changes are limited to the generated `ownedExpression` precedence order and the directly required primary boundaries. Each row has a distinguishing regression; restoring the corresponding hunk reproduces the listed failure.
Non-empty `functionBodyPart` ambiguity is inherited from the base grammar and remains a separate body follow-up; this patch covers only empty-body postfix boundaries and makes no claim about non-empty body acceptance.

| Generated hunk | Official evidence | Distinguishing regression | Restore failure |
|---|---|---|---|
| `ownedExpression` tier order and final conditional alternative | [KEBNF operator productions](https://github.com/Systems-Modeling/SysML-v2-Release/blob/de1070ae8e79c21532b8004fc663d47b35d0e9fa/bnf/KerML-textual-bnf.kebnf#L932-L969); [OMG Table 6](https://www.omg.org/spec/KerML/1.0/PDF#page=124) | `a + b * c`; `a == b & c xor d | e implies f ?? g`; `if a ? b else c + d` | Base order groups lower-precedence operators inside higher-precedence operands and lets the trailing operator escape the `else` branch. |
| Right-associative exponentiation tier | [KEBNF associativity note](https://github.com/Systems-Modeling/SysML-v2-Release/blob/de1070ae8e79c21532b8004fc663d47b35d0e9fa/bnf/KerML-textual-bnf.kebnf#L1061-L1064) | `a * b ** c`; `a ** b * c`; `a ** b ** c`; `a ^ b ^ c` | Base emission places exponentiation below multiplication in the ANTLR alternative order, so adjacent-tier grouping is wrong; the explicit right-associative marker alone does not repair that precedence. |
| Classification/metaclassification and type-reference boundaries | [KEBNF classification productions](https://github.com/Systems-Modeling/SysML-v2-Release/blob/de1070ae8e79c21532b8004fc663d47b35d0e9fa/bnf/KerML-textual-bnf.kebnf#L979-L1037) | `a istype T + b`; `a istype T as U`; `a + b @@ T`; `a @@ T @@ U` | Restoring the boundary loses recursive raw-KEBNF forms or accepts the invalid chained metaclassification form. |
| `primaryExpression` postfix boundary | [KEBNF primary-expression productions](https://github.com/Systems-Modeling/SysML-v2-Release/blob/de1070ae8e79c21532b8004fc663d47b35d0e9fa/bnf/KerML-textual-bnf.kebnf#L1068-L1178); [official Pilot primary rules](https://github.com/Systems-Modeling/SysML-v2-Pilot-Implementation/blob/fa709f28dfd49dfdb7ee83e4e19da2f57e0eb3aa/org.omg.kerml.expressions.xtext/src/org/omg/kerml/expressions/xtext/KerMLExpressions.xtext#L300-L324) | `-a.f`; `not a.f`; `~a[1]`; `-a->F()`; `all T.f`; `istype T.f` | Restoring direct-left-recursive postfix alternatives changes the official grouping `-(a.f)` to `(-a).f`, and permits postfix continuation after `all` or classification operands. |
| Empty-parenthesized boundary | [KEBNF `NullExpression`](https://github.com/Systems-Modeling/SysML-v2-Release/blob/de1070ae8e79c21532b8004fc663d47b35d0e9fa/bnf/KerML-textual-bnf.kebnf#L1182-L1193) | `()` | The PR base reaches `()` through both `nullExpression` and optional `sequenceExpressionList`, producing one exact ambiguity; retaining one path preserves acceptance with zero ambiguity. |
| Skipped Fix 53 metadata-cast base alternative | [KEBNF classification production](https://github.com/Systems-Modeling/SysML-v2-Release/blob/de1070ae8e79c21532b8004fc663d47b35d0e9fa/bnf/KerML-textual-bnf.kebnf#L979-L985) | `(as T).isMandatory` | Restoring Fix 53 creates an exact ambiguity; the direct `AS` classification alternative accepts this form without the duplicate base production. |
| Sequence, invocation, and constructor primary boundaries | [KEBNF primary/base productions](https://github.com/Systems-Modeling/SysML-v2-Release/blob/de1070ae8e79c21532b8004fc663d47b35d0e9fa/bnf/KerML-textual-bnf.kebnf#L1068-L1233) | `a[1,]`; `a#(1,)`; `a.f.g()`; `new A.B()`; `a[]` | Base accepts empty sequence/index forms, does not preserve trailing commas, or rejects a qualified feature-chain invocation. |

## Spec BNF fix

| # | Summary | Rules | Applied |
|---|---------|-------|---------|
| 1 | Double-THEN in `entryTransitionMember` | entryTransitionMember | Yes |
| 2 | Double-THEN in `defaultTargetSuccession` (reserved) | defaultTargetSuccession | No |
| 3 | Make `NOT` optional in `satisfyRequirementUsage` | satisfyRequirementUsage | Yes |
| 4 | Make `STANDARD` optional in `libraryPackage` | libraryPackage | Yes |
| 6 | Add `allocationDefinition` to `definitionElement` | definitionElement | Yes |
| 7 | Make `ASSERT` optional before `SATISFY` | satisfyRequirementUsage | Yes |
| 8 | Add `ACTION` keyword support to `sendNode` | sendNode | Yes |
| 9 | Add `returnParameterMember` to `caseBodyItem` | caseBodyItem | Yes |

### Fix 1: Double-THEN in `entryTransitionMember`

`targetSuccession` expands to `sourceEndMember THEN connectorEndMember` where `sourceEndMember` is empty, producing a double `THEN` keyword. Replaced with `transitionSuccessionMember` which skips the empty source end.

**Affected rules**: entryTransitionMember

### Fix 2: Double-THEN in `defaultTargetSuccession` (reserved)

`defaultTargetSuccession` = `sourceEndMember THEN connectorEndMember`. When used as `THEN defaultTargetSuccession`, it creates a double `THEN`. No-op for now — only applied if tests expose the issue.

**Affected rules**: defaultTargetSuccession

### Fix 3: Make `NOT` optional in `satisfyRequirementUsage`

The KEBNF uses `isNegated ?= 'not'` without explicit `?`, but the `?=` boolean assignment semantically implies optionality.

**Affected rules**: satisfyRequirementUsage

### Fix 4: Make `STANDARD` optional in `libraryPackage`

The KEBNF uses `isStandard ?= 'standard'` without an explicit `?`, but a `?=` boolean assignment is optional: KerML 7.4.14's example `library package AddressBooks` has no `standard`.

**Affected rules**: libraryPackage

### Fix 6: Add `allocationDefinition` to `definitionElement`

An omission in the official SysML v2 BNF spec. `AllocationUsage` IS in `StructureUsageElement`, but `AllocationDefinition` was not added to `DefinitionElement`.

**Affected rules**: definitionElement

### Fix 7: Make `ASSERT` optional before `SATISFY`

The OMG reference model (2025-10 release) uses `satisfy` without `assert`. Made optional for backward compatibility with canonical examples.

**Affected rules**: satisfyRequirementUsage

### Fix 8: Add `ACTION` keyword support to `sendNode`

`AcceptNode` uses `ActionNodeUsageDeclaration?` (with `action` keyword) via `AcceptNodeDeclaration`. Apply same pattern to `sendNode`.

**Affected rules**: sendNode

### Fix 9: Add `returnParameterMember` to `caseBodyItem`

The canonical OMG reference model uses `return` inside analysis blocks. Since analysis extends calculation in the SysML metamodel, `returnParameterMember` should be valid in case bodies.

**Affected rules**: caseBodyItem

## SLL prediction fix

| # | Summary | Rules | Applied |
|---|---------|-------|---------|
| 11 | Merge `qualifiedName \| ownedFeatureChain` alternatives | specificType, generalType, conjugation, ownedConjugation, disjoining, ownedDisjoining, unioning, intersecting, differencing, chainingPart, ownedFeatureTyping, ownedSubsetting, ownedReferenceSubsetting, ownedCrossSubsetting, ownedRedefinition, featureInverting, ownedFeatureInverting, featureChainMember | Yes |
| 12 | Simplify `flowEnd` after feature chain merge | flowEnd | Yes |
| 22 | Merge expression alternatives in `baseExpression` | baseExpression | Yes |
| 25 | Factor `definitionBodyItem` for SLL prediction | definitionBodyItem, definitionBodyItemContent | Yes |

### Fix 11: Merge `qualifiedName | ownedFeatureChain` alternatives

ANTLR4's SLL prediction mode can't distinguish `qualifiedName` from `ownedFeatureChain` because they share the same prefix. Merged ~15 rules with `qualifiedName | ownedFeatureChain` patterns into `qualifiedName ( DOT qualifiedName )*`. Patterns A–H cover named rules, inline alternatives, and `featureChain` variants.

**Affected rules**: specificType, generalType, conjugation, ownedConjugation, disjoining, ownedDisjoining, unioning, intersecting, differencing, chainingPart, ownedFeatureTyping, ownedSubsetting, ownedReferenceSubsetting, ownedCrossSubsetting, ownedRedefinition, featureInverting, ownedFeatureInverting, featureChainMember

### Fix 12: Simplify `flowEnd` after feature chain merge

`ownedReferenceSubsetting` now consumes dots greedily (Fix 11), so the explicit `DOT` in `flowEnd` is never reached. Simplified to `qualifiedName ( DOT qualifiedName )*`.

**Affected rules**: flowEnd

### Fix 22: Merge expression alternatives in `baseExpression`

Merged `featureReferenceExpression`, `metadataAccessExpression`, and `invocationExpression` into a single alternative that avoids SLL prediction ambiguity on `qualifiedName` lookahead.

**Affected rules**: baseExpression

### Fix 25: Factor `definitionBodyItem` for SLL prediction

Replaced the 6-alternative `definitionBodyItem` with a factored version. After `memberPrefix` is consumed, the next token (`VARIANT`, keyword, or identifier) unambiguously selects the branch, reducing the SLL prediction DFA. `aliasMember` stays an alternative of its own (SysML 8.2.2.6.1), so an alias in a definition or usage body is an `aliasMember`, as in a package body.

**Affected rules**: definitionBodyItem, definitionBodyItemContent

## Extension compatibility

| # | Summary | Rules | Applied |
|---|---------|-------|---------|
| 13 | Rewrite `identification` to prevent empty match | identification | Yes |
| 14 | Optional `identification` in annotation rules | comment, documentation, textualRepresentation | Yes |
| 16 | Optional `identification` in namespace/type/classifier declarations | namespaceDeclaration, typeDeclaration, classifierDeclaration | Yes |
| 17 | Optional `identification` in relationship declarations | specialization, conjugation, disjoining, subclassification, featureTyping, subsetting, redefinition, typeFeaturing | Yes |
| 18 | Optional `identification` in definitions, packages, and other declarations | multiplicitySubset, multiplicityRange, metadataFeatureDeclaration, packageDeclaration, dependencyDeclaration, definitionDeclaration | Yes |
| 23 | Optional `usageDeclaration` and anonymous usages | usage, usageDeclaration | Yes |
| 24 | Optional `usageDeclaration` in `ownedCrossFeature` | ownedCrossFeature | Yes |
| 26 | Add `endFeatureUsage` rule; reorder `nonOccurrenceUsageElement` | endFeatureUsage, nonOccurrenceUsageElement | Yes |
| 27 | Optional `usageDeclaration` in connection/binding/succession | connectionUsage, bindingConnectorAsUsage, successionAsUsage | Yes |
| 28 | Optional `usageDeclaration` in interface/allocation/message | interfaceUsageDeclaration, allocationUsageDeclaration, messageDeclaration | Yes |
| 29 | Optional `usageDeclaration` in action rules | actionUsageDeclaration, performActionUsageDeclaration | Yes |
| 30 | Optional `usageDeclaration` in control nodes | mergeNode, decisionNode, joinNode, forkNode | Yes |
| 31 | Optional `identification` in payload parameter trigger | payloadParameter | Yes |
| 32 | Optional `usageDeclaration` in for-loop variables | forVariableDeclarationMember | Yes |
| 33 | Optional `usageDeclaration` in state/transition rules | guardedSuccession, exhibitStateUsage, transitionUsage | Yes |
| 34 | Optional `usageDeclaration` in constraint/requirement/use case | constraintUsageDeclaration, satisfyRequirementUsage, includeUseCaseUsage | Yes |
| 35 | Optional `usageDeclaration` in `flowDeclaration`; remove redundant alternative | flowDeclaration | Yes |

### Fix 13: Rewrite `identification` to prevent empty match

The generator produces `( LT name GT )? ( name )?` which can match the empty string. Rewritten to explicit alternatives that each require at least one component.

**Affected rules**: identification

### Fix 14: Optional `identification` in annotation rules

`Comment`, `Documentation` and `TextualRepresentation` have an `Identification` that may be empty (KerML 8.2.3.3.2, 8.2.3.1). With Fix 13 requiring a name or short name in `identification`, made it optional in comment, doc, and rep declarations.

**Affected rules**: comment, documentation, textualRepresentation

### Fix 16: Optional `identification` in namespace/type/classifier declarations

A namespace, type or classifier may be anonymous: its `Identification` is empty (KerML 8.2.3.1). With Fix 13 requiring a name or short name in `identification`, made it optional in `namespaceDeclaration`, `typeDeclaration`, and `classifierDeclaration`.

**Affected rules**: namespaceDeclaration, typeDeclaration, classifierDeclaration

### Fix 17: Optional `identification` in relationship declarations

Made `identification` optional in specialization, conjugation, disjoining, subclassifier, typing, subset, redefinition, and featuring declarations.

**Affected rules**: specialization, conjugation, disjoining, subclassification, featureTyping, subsetting, redefinition, typeFeaturing

### Fix 18: Optional `identification` in definitions, packages, and other declarations

Made `identification` optional in `definitionDeclaration`, `packageDeclaration`, `multiplicitySubset`, `multiplicityRange`, `dependencyDeclaration`, `metadataFeatureDeclaration`, and `metadataUsageDeclaration`.

**Affected rules**: multiplicitySubset, multiplicityRange, metadataFeatureDeclaration, packageDeclaration, dependencyDeclaration, definitionDeclaration

### Fix 23: Optional `usageDeclaration` and anonymous usages

Anonymous usages are common in SysML (e.g., `part :> Vehicle;`). Made `usageDeclaration` optional in `usage` and added `featureSpecializationPart` as a standalone alternative in `usageDeclaration`.

**Affected rules**: usage, usageDeclaration

### Fix 24: Optional `usageDeclaration` in `ownedCrossFeature`

Made `usageDeclaration` optional in the `basicUsagePrefix` alternative.

**Affected rules**: ownedCrossFeature

### Fix 26: Add `endFeatureUsage` rule; reorder `nonOccurrenceUsageElement`

Handles unnamed end features with specialization in connection/flow/interface definition bodies (e.g., `end :>> QualifiedName;`). Also repositions `defaultReferenceUsage` to end of `nonOccurrenceUsageElement`.

**Affected rules**: endFeatureUsage, nonOccurrenceUsageElement

### Fix 27: Optional `usageDeclaration` in connection/binding/succession

Made `usageDeclaration` optional in connection usage, binding connector, and succession as usage declarations.

**Affected rules**: connectionUsage, bindingConnectorAsUsage, successionAsUsage

### Fix 28: Optional `usageDeclaration` in interface/allocation/message

Made `usageDeclaration` optional in `interfaceUsageDeclaration`, allocation declaration, and `messageDeclaration`.

**Affected rules**: interfaceUsageDeclaration, allocationUsageDeclaration, messageDeclaration

### Fix 29: Optional `usageDeclaration` in action rules

Made `usageDeclaration` optional in `actionUsageDeclaration` and `performActionUsageDeclaration`.

**Affected rules**: actionUsageDeclaration, performActionUsageDeclaration

### Fix 30: Optional `usageDeclaration` in control nodes

Made `usageDeclaration` optional in `mergeNode`, `joinNode`, `forkNode`, and `decisionNode`.

**Affected rules**: mergeNode, decisionNode, joinNode, forkNode

### Fix 31: Optional `identification` in payload parameter trigger

Made `identification` optional for trigger payload parameters.

**Affected rules**: payloadParameter

### Fix 32: Optional `usageDeclaration` in for-loop variables

Made `usageDeclaration` optional in `forVariableDeclarationMember` and `forVariableDeclaration`.

**Affected rules**: forVariableDeclarationMember

### Fix 33: Optional `usageDeclaration` in state/transition rules

Made `usageDeclaration` optional in succession, exhibit state, and transition declarations.

**Affected rules**: guardedSuccession, exhibitStateUsage, transitionUsage

### Fix 34: Optional `usageDeclaration` in constraint/requirement/use case

Made `usageDeclaration` optional in `constraintUsageDeclaration`, requirement usage, and use case usage declarations.

**Affected rules**: constraintUsageDeclaration, satisfyRequirementUsage, includeUseCaseUsage

### Fix 35: Optional `usageDeclaration` in `flowDeclaration`; remove redundant alternative

Made `usageDeclaration` optional and removed the redundant `flowEndMember TO flowEndMember` alternative (already covered by the preceding alternative with optional parts).

**Affected rules**: flowDeclaration

## Structural optimization

| # | Summary | Rules | Applied |
|---|---------|-------|---------|
| 15 | Simplify `rootNamespace` to `packageBodyElement* EOF` | rootNamespace | Yes |
| 19 | Simplify `packageBody` alternatives | packageBody | Yes |
| 20 | Restructure `multiplicityPart` ordering keywords | multiplicityPart | Yes |
| 21 | Collapse redundant `resultExpressionMember` alternatives | resultExpressionMember | Yes |

### Fix 15: Simplify `rootNamespace` to `packageBodyElement* EOF`

The `namespaceBodyElement*` alternative is redundant since `packageBodyElement` encompasses all valid top-level elements. `EOF` ensures the parser consumes the entire input.

**Affected rules**: rootNamespace

### Fix 19: Simplify `packageBody` alternatives

Removed the `namespaceBodyElement | elementFilterMember` alternative. The extension uses only `packageBodyElement*` for package bodies.

**Affected rules**: packageBody

### Fix 20: Restructure `multiplicityPart` ordering keywords

Made the ordering keywords (`ORDERED`, `NONUNIQUE`) combinable with `ownedMultiplicity` in a single branch.

**Affected rules**: multiplicityPart

### Fix 21: Collapse redundant `resultExpressionMember` alternatives

The generator produces two alternatives where the second (`memberPrefix?`) subsumes the first (`memberPrefix`). Collapsed to a single alternative.

**Affected rules**: resultExpressionMember

## KerML/SysML merge fix

| # | Summary | Rules | Applied |
|---|---------|-------|---------|
| 18b | Remove bare-bracket alternative from `multiplicityRange` | multiplicityRange | Yes |
| 18c | Remove `multiplicityRange` from `ownedMultiplicity` | ownedMultiplicity | Yes |
| 18d | Merge `typedBy` alternatives | typedBy | Yes |
| 18e | Merge `typings` alternatives | typings | Yes |

### Fix 18b: Remove bare-bracket alternative from `multiplicityRange`

The KerML and SysML specs each define `MultiplicityRange`. The generator merges both into alternatives, but the bare-bracket form duplicates `ownedMultiplicityRange`, creating an ambiguity in `ownedMultiplicity`.

**Affected rules**: multiplicityRange

### Fix 18c: Remove `multiplicityRange` from `ownedMultiplicity`

`multiplicityRange` is a declaration-level rule (starts with `MULTIPLICITY` keyword), not an inline modifier like `ownedMultiplicityRange` (bare `[bounds]`).

**Affected rules**: ownedMultiplicity

### Fix 18d: Merge `typedBy` alternatives

KerML defines `TypedBy` with `(COLON | TYPED BY) ownedFeatureTyping`. SysML overrides with `(COLON | DEFINED BY) featureTyping`. Since `featureTyping` includes `ownedFeatureTyping`, the `COLON` prefix is ambiguous. Merged into one alternative.

**Affected rules**: typedBy

### Fix 18e: Merge `typings` alternatives

Same issue as 18d: `ownedFeatureTyping` vs `featureTyping` in comma-separated list. `featureTyping` is the superset, so use it for both.

**Affected rules**: typings

## ANTLR warning suppression

| # | Summary | Rules | Applied |
|---|---------|-------|---------|
| 38 | Remove redundant `?`/`*` on epsilon-capable sub-rules (warning 154) | featurePrefix, resultExpressionMember, endUsagePrefix, sendNode, returnParameterMember, requirementConstraintMember, framedConcernMember | Yes |

### Fix 38: Remove redundant `?`/`*` on epsilon-capable sub-rules (warning 154)

ANTLR warning(154) fires when an optional block `(…)?` or `(…)*` contains an alternative that can already match the empty string. Removed redundant markers in `featurePrefix`, `resultExpressionMember`, `endUsagePrefix`, `sendNode`, `returnParameterMember`, `requirementConstraintMember`, and `framedConcernMember`.

**Affected rules**: featurePrefix, resultExpressionMember, endUsagePrefix, sendNode, returnParameterMember, requirementConstraintMember, framedConcernMember

## Target compatibility

| # | Summary | Rules | Applied |
|---|---------|-------|---------|
| 39 | Rename `empty*` rules for Go target compatibility | emptyMultiplicityMember, emptyParameterMember, stateActionUsage, effectBehaviorUsage, emptyEndMember, emptyActionUsage_, emptyFeature_, emptyMultiplicity_, emptyUsage_ | Yes |

### Fix 39: Rename `empty*` rules for Go target compatibility

The Go ANTLR runtime generates exported methods from rule names. Rules named `empty*` collide with Go identifiers. Appended `_` to: `emptyFeature` → `emptyFeature_`, `emptyMultiplicity` → `emptyMultiplicity_`, `emptyUsage` → `emptyUsage_`, `emptyActionUsage` → `emptyActionUsage_`.

**Affected rules**: emptyMultiplicityMember, emptyParameterMember, stateActionUsage, effectBehaviorUsage, emptyEndMember, emptyActionUsage_, emptyFeature_, emptyMultiplicity_, emptyUsage_

## Conformance fix

| # | Summary | Rules | Applied |
|---|---------|-------|---------|
| 40 | Add `endOccurrenceUsageElement` for `end [mult] port/item/part` | definitionBodyItem, endOccurrenceUsageElement, interfaceOccurrenceUsageElement | Yes |
| 41 | Allow bare `NOT SATISFY` without `ASSERT` prefix | satisfyRequirementUsage | Yes |
| 42 | Handle `//*..*/` block comments in `REGULAR_COMMENT` lexer rule | REGULAR_COMMENT (lexer rule) | Yes |
| 43 | Allow optional name and `nonunique` in `endOccurrenceUsageElement` | endOccurrenceUsageElement | Yes |
| 44 | SysML's unreserved keywords are names | name, unreservedKeyword | Yes |
| 45 | Reorder `actionNodeMember` before `behaviorUsageMember` in `actionBehaviorMember` | actionBehaviorMember | Yes |
| 46 | Track cascading parse errors in `SysML.sysml` metadata defs | (cascading — no rule change needed) | Yes |
| 47 | Allow `send` without inline payload/receiver in `sendNode` | sendNode | Yes |
| 48 | Allow prefix metadata annotations on enumeration value members | enumerationUsageMember | Yes |
| 49 | Allow `REF` in body parameter declarations for `{in ref ...}` blocks | feature | Yes |
| 50 | Allow `REGULAR_COMMENT` as a no-op expression in `baseExpression` | baseExpression | Yes |
| 51 | Allow `definitionBodyItem` in `functionBodyPart` for body expressions | functionBodyPart | Yes |
| 54 | Allow typed ends in shared non-behavior body items | nonBehaviorBodyItem | Yes |

### Fix 40: Add `endOccurrenceUsageElement` for `end [mult] port/item/part`

Official SysML v2 training and validation models use `end [1] port p : P`, `end [0..1] item c : C`, and `end port sp : OutPort` inside connection, interface, and flow definition bodies. Added `endOccurrenceUsageElement : END (ownedCrossMultiplicityMember)? occurrenceUsageElement` and referenced it from `definitionBodyItem` and `interfaceOccurrenceUsageElement`.

**Affected rules**: definitionBodyItem, endOccurrenceUsageElement, interfaceOccurrenceUsageElement

### Fix 41: Allow bare `NOT SATISFY` without `ASSERT` prefix

The official OMG example `RequirementTest.sysml` uses `not satisfy r1 by p;` without an `assert` prefix. Fix 3 made `NOT` optional inside `ASSERT (NOT)?`, and Fix 7 made `ASSERT` optional, but `( ASSERT ( NOT )? )?` does not allow bare `NOT SATISFY`. Changed to `( ASSERT ( NOT )? | NOT )?`.

**Affected rules**: satisfyRequirementUsage

### Fix 42: Handle `//*..*/` block comments in `REGULAR_COMMENT` lexer rule

Official OMG SysML v2 training/validation files use `//* ... */` to comment out code blocks. `REGULAR_COMMENT` is `'/*' .*? '*/' | '//*' .*? '*/'`, so it also matches the `//*` form. ANTLR's longest match makes `REGULAR_COMMENT` win over `SINGLE_LINE_NOTE` for a `//* ... */`.

**Affected rules**: REGULAR_COMMENT (lexer rule)

### Fix 43: Allow optional name and `nonunique` in `endOccurrenceUsageElement`

Official OMG standard library and examples use `end theCauses [*] occurrence theCause :> causes`, `end inCart[0..1] item cart : ShoppingCart`, and `end [0..*] nonunique item selectedProduct`. Added optional `name` after END and optional `NONUNIQUE` before the occurrence keyword.

**Affected rules**: endOccurrenceUsageElement

### Fix 44: SysML's unreserved keywords are names

A reserved keyword cannot be used as a basic name (KerML 8.2.2.6), and SysML reserves the words of its list (SysML 8.2.2.1.2). The lexer has a token for each keyword of the KerML and SysML productions, so a word SysML doesn't reserve, such as `class` or `type`, would be a token no name accepts. Added an `unreservedKeyword` alternative to the `name` rule, whose alternatives the generator fills in: the lexer's keywords not in the `RESERVED_KEYWORD` production of the SysML KEBNF file. That production also lists `new`, the keyword of the constructor expression (KerML 7.4.9.3), which neither specification list names; it stays a keyword, as in the KerML grammar.

**Affected rules**: name, unreservedKeyword

### Fix 45: Reorder `actionNodeMember` before `behaviorUsageMember` in `actionBehaviorMember`

The official ActionTest.sysml uses `action snd send { ... }`. Previously `behaviorUsageMember` (via `actionUsage`) matched `action snd` first and then failed on `send`. Moving `actionNodeMember` before `behaviorUsageMember` in `actionBehaviorMember` lets the parser try the send-node interpretation first.

**Affected rules**: actionBehaviorMember

### Fix 46: Track cascading parse errors in `SysML.sysml` metadata defs

SysML.sysml contains chained `subsets` and `redefines` patterns inside sequential `metadata def` blocks (e.g. `subsets step, usage subsets Metadata::metadataItems`). These fail due to ANTLR error recovery from earlier constructs, not a missing grammar rule. Individual patterns parse correctly. Resolves when all other conformance fixes are applied.

**Affected rules**: (cascading — no rule change needed)

### Fix 47: Allow `send` without inline payload/receiver in `sendNode`

ActionTest.sysml uses `action snd send { in :>> payload = s; }` where the payload is specified inside the body. The `sendNode` rule required either `nodeParameterMember` or `emptyParameterMember senderReceiverPart` after SEND, but the second branch mandated `senderReceiverPart` (VIA/TO). Made it optional.

**Affected rules**: sendNode

### Fix 48: Allow prefix metadata annotations on enumeration value members

MetadataTest.sysml uses `#Security enum secret : ClassificationLevel = 2;` inside an enum def body. The `enumerationUsageMember` rule only allowed `memberPrefix enumeratedValue`, without prefix metadata support. Added `( prefixMetadataMember )*` to allow metadata annotations like `#Security`.

**Affected rules**: enumerationUsageMember

### Fix 49: Allow `REF` in body parameter declarations for `{in ref ...}` blocks

TradeStudies, 7b-Variant Configurations, and 15_05-Unification use `->forAll {in ref w; ...}` and `->selectOne {in ref a { ... } ...}`. The `feature` rule uses `basicFeaturePrefix featureDeclaration` but `basicFeaturePrefix` has no `REF` keyword. Added optional `( REF )?` between `basicFeaturePrefix` and `featureDeclaration`.

**Affected rules**: feature

### Fix 50: Allow `REGULAR_COMMENT` as a no-op expression in `baseExpression`

Analysis Case Usage Example.sysml uses `= ( //* ... */ )` where the entire expression is a commented-out placeholder. After Fix 42 unified `//*` into `REGULAR_COMMENT`, the token appears inside parenthesized expressions. Added `REGULAR_COMMENT` as an alternative in `baseExpression`.

**Affected rules**: baseExpression

### Fix 51: Allow `definitionBodyItem` in `functionBodyPart` for body expressions

VehicleGeometryAndCoordinateFrames.sysml uses `private attribute` inside a `->forAll { ... }` body expression. The `functionBodyPart` rule only allowed `typeBodyElement` which routes through `featureMember` — too limited for usage elements like `attributeUsage` with visibility modifiers. Added `definitionBodyItem` as an alternative.

**Affected rules**: functionBodyPart

### Fix 54: Allow typed ends in shared non-behavior body items

The 2026-09 library declares `end occurrence source/target` inside `Flows::messages`, an action usage. Formal SysML 2.0 8.2.2.6.2 defines `EndUsagePrefix`, but 8.2.2.9.2 and 8.2.2.17 do not admit it on occurrence usages in `NonBehaviorBodyItem`. The [Pilot's `OccurrenceUsagePrefix`](https://github.com/Systems-Modeling/SysML-v2-Pilot-Implementation/blob/a9676a3c4825201b270b59289bf284154842bde1/org.omg.sysml.xtext/src/org/omg/sysml/xtext/SysML.xtext#L836-L843) does admit `EndUsagePrefix`. This intentional BNF compatibility extension reuses `endOccurrenceUsageElement` from Fixes 40/43, with the same visibility and optional source-succession prefix as ordinary structure members. It applies to all shared body contexts, not just the `messages` declaration. Tracked in [PR #18](https://github.com/daltskin/sysml-v2-grammar/pull/18). Remove this alternative when the upstream BNF supplies an equivalent typed-end route, retaining the positive/negative regressions in `scripts/EndOccurrenceGrammarTest.py`. Generation fails visibly if the expected upstream body rule changes.

**Affected rules**: nonBehaviorBodyItem

## Extension

| # | Summary | Rules | Applied |
|---|---------|-------|---------|
| 53 | Add metadata cast expression `(as Type)` to `baseExpression` | baseExpression | No |

### Fix 53: Add metadata cast expression `(as Type)` to `baseExpression`

Skipped because the direct ``AS`` classification alternative covers the same parenthesized form without a duplicate base production.

**Affected rules**: baseExpression

## Dead rule removal

| # | Summary | Rules | Applied |
|---|---------|-------|---------|
| 52 | Remove 45 unreachable parser rules | (45 rules removed) | Yes |

### Fix 52: Remove 45 unreachable parser rules

Removed 45 parser rules unreachable from `rootNamespace`: definitions that other fixes left behind, or that no production references.

**Affected rules**: (45 rules removed)

---

*Auto-generated by `scripts/generate_grammar.py`.*
