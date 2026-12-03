# Add a Horizon link

A link is a claim about a relationship between two model interpretations. It
must preserve the identity of the modeled system and state which observations
are compared. Contributing an adapter without this semantic relationship is
not enough.

## Specify the relationship

Record source and target model references, their shared or explicitly mapped
context, admissible domains, observation alignment, units, and error metric.
Give either an exact relationship or a bound with its assumptions. Distinguish
an instantaneous state projection from a bound on an entire trajectory.

A useful small contribution can be a rigid-body center projection, a verified
parameter perturbation, or a finite-particle moment closure. General micro/macro
relationships may be relations rather than invertible functions.

## Implement and verify

Use the existing `HorizonLinkPlugin` and `TheoremChecker` protocols. Validate
exact input bindings, enumerate obligations, and call an actual checker. Return
independent check results, exact contracts, and evidence references. Preserve
passed dimensions when another dimension remains pending or fails acceptance.

Test a correct chain, incompatible observation/unit/domain cases, stale inputs,
and an understated error. If assumptions are weakened or removed, the checker
must not reuse the original proof as though nothing changed.

`find_contract_paths` only proposes paths over supplied compatible contracts.
The step adapters and composition checker must run before a proposed path is
accepted. No path found is not a theorem that no relationship exists.
