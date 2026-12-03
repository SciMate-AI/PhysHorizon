module

public import Lean
import Lean.Util.CollectAxioms

/-! Exact theorem-type equality, explicit kernel rechecking and an axiom allowlist.
The certificate is emitted only after these checks. -/

public meta section

open Lean Meta Elab Command

elab "physhorizon_audit " theoremName:ident " expected " expectedName:ident " binding " binding:str : command => do
  let name ← liftCoreM <| realizeGlobalConstNoOverloadWithInfo theoremName
  let expected ← liftCoreM <| realizeGlobalConstNoOverloadWithInfo expectedName
  let result ← liftTermElabM do
    let info ← getConstInfo name
    let .thmInfo theoremInfo := info | throwError "PhysHorizon requires a theorem declaration"
    let expectedInfo ← getConstInfo expected
    let expectedExpr := mkConst expected (expectedInfo.levelParams.map Level.param)
    unless ← isProp expectedExpr do
      throwError "Expected statement must be a closed proposition"
    let env ← getEnv
    let lctx ← getLCtx
    match Kernel.isDefEq env lctx theoremInfo.type expectedExpr with
    | .ok true => pure ()
    | _ => throwError "PhysHorizon theorem type does not match the expected statement"
    match Kernel.check env lctx theoremInfo.value with
    | .error error => throwError "PhysHorizon kernel rejected proof: {error.toMessageData (← getOptions)}"
    | .ok inferred =>
      match Kernel.isDefEq env lctx inferred theoremInfo.type with
      | .ok true => pure ()
      | _ => throwError "PhysHorizon proof has an unexpected kernel type"
    let axioms ← Lean.collectAxioms name
    let allowed := #[``propext, ``Classical.choice, ``Quot.sound]
    for axiomName in axioms do
      unless allowed.contains axiomName do
        throwError "PhysHorizon forbidden axiom: {axiomName}"
    let statement ← ppExpr (← withTransparency .all <| whnf expectedExpr)
    pure <| Json.mkObj [
      ("format", toJson "physhorizon.lean.audit/0.1"),
      ("theorem", toJson name.toString),
      ("expected_declaration", toJson expected.toString),
      ("statement", toJson statement.pretty),
      ("axioms", toJson (axioms.map Name.toString)),
      ("binding_digest", toJson binding.getString),
      ("kernel_checked", toJson true)]
  logInfo ("PHYSHORIZON_CERTIFICATE " ++ result.compress)
