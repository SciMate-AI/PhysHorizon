module

public import PhysHorizon.Audit
public import Lean.Meta.Tactic.Apply
public import Lean.Meta.Tactic.Assumption

public meta section
open Lean Meta Elab Command

private def binderKind : BinderInfo → String
  | .default => "explicit"
  | .implicit => "implicit"
  | .strictImplicit => "strict_implicit"
  | .instImplicit => "instance"

elab "physhorizon_describe " declaration:ident " key " key:str : command => do
  let name ← liftCoreM <| realizeGlobalConstNoOverloadWithInfo declaration
  let out ← liftTermElabM do
    let info ← getConstInfo name
    let .thmInfo ti := info | throwError "Expected a theorem"
    let env ← getEnv
    let lctx ← getLCtx
    match Kernel.check env lctx ti.value with
    | .error e => throwError "Kernel rejected declaration: {e.toMessageData (← getOptions)}"
    | .ok type => unless ← isDefEq type ti.type do throwError "Unexpected declaration type"
    let axioms ← Lean.collectAxioms name
    for ax in axioms do
      unless #[``propext,``Classical.choice,``Quot.sound].contains ax do
        throwError "Forbidden axiom: {ax}"
    let (binders,conclusion) ← forallTelescope ti.type fun xs body => do
      let mut rows := #[]
      for x in xs do
        let d ← x.fvarId!.getDecl
        rows := rows.push <| Json.mkObj [
          ("name",toJson d.userName.toString),
          ("binder_kind",toJson (binderKind d.binderInfo)),
          ("is_proposition",toJson (← isProp d.type)),
          ("type",toJson (← ppExpr d.type).pretty)]
      pure (rows,(← ppExpr body).pretty)
    pure <| Json.mkObj [("key",toJson key.getString),
      ("declaration",toJson name.toString),("type",toJson (← ppExpr ti.type).pretty),
      ("binders",Json.arr binders),("conclusion",toJson conclusion),
      ("axioms",toJson (axioms.map Name.toString)),("kernel_checked",toJson true)]
  logInfo ("PHYSHORIZON_DESCRIPTOR " ++ out.compress)

/-- One explicit application; remaining goals stay obligations. -/
elab "physhorizon_match " declaration:ident " goal " goalName:ident : command => do
  let name ← liftCoreM <| realizeGlobalConstNoOverloadWithInfo declaration
  let goalName ← liftCoreM <| realizeGlobalConstNoOverloadWithInfo goalName
  let out ← liftTermElabM do
    let info ← getConstInfo goalName
    let target := info.value?.getD info.type
    unless ← isProp target do throwError "The matching goal must be a proposition"
    forallTelescope target fun xs body => do
      let goal ← mkFreshExprSyntheticOpaqueMVar body
      let value ← mkConstWithFreshMVarLevels name
      let goals ← goal.mvarId!.apply value
      let mut openGoals := #[]
      for g in goals do
        unless ← g.isAssigned do
          let saved ← saveState
          try
            g.assumption
          catch _ =>
            saved.restore
            let type ← instantiateMVars (← g.getType)
            openGoals := openGoals.push <| Json.mkObj [
              ("type",toJson (← ppExpr type).pretty),
              ("is_proposition",toJson (← isProp type))]
      let proof ← instantiateMVars goal
      let closed ← mkLambdaFVars xs proof
      let complete := openGoals.isEmpty && !closed.hasMVar
      if complete then
        let env ← getEnv
        let lctx ← getLCtx
        match Kernel.check env lctx closed with
        | .error e => throwError "Kernel rejected application: {e.toMessageData (← getOptions)}"
        | .ok actual => unless ← isDefEq actual target do throwError "Application type mismatch"
      let mut contextRows := #[]
      for x in xs do
        let d ← x.fvarId!.getDecl
        contextRows := contextRows.push <| Json.mkObj [
          ("name",toJson d.userName.toString),("type",toJson (← ppExpr d.type).pretty),
          ("is_proposition",toJson (← isProp d.type))]
      pure <| Json.mkObj [("matched",toJson true),("complete",toJson complete),
        ("quantified_context",Json.arr contextRows),
        ("remaining_obligations",Json.arr openGoals),
        ("kernel_checked",toJson complete)]
  logInfo ("PHYSHORIZON_MATCH " ++ out.compress)
