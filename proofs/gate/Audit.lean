/-
The gate's audit, run as a separate process over the *compiled* environment:

    lake env lean --run Audit.lean <Base> <Module> <theorem>=<statement> ...

Moved out of S3's spike (weave task 1.8, P1.1). `<Base>` is the module whose
constants the gate trusts and does not replay: `Aeneas` for translated cores, `Init`
for a project without it. In the spike it was always `Aeneas`.

A statement constant `M.x` must be declared in module `M` (the pinned statements
module). The 5.9 adversarial review (20 December 2026) got a proof of a false pinned
statement accepted by a proof library that did not import `Statements` and declared
its own `Statements.spec : Prop := True`: the first audit checked the theorem's type
by name only. Now the audit imports each statements module beside the proofs (two
declarations of one name fail that import), checks the constant's module, and checks
it is identical to the one in an environment built from the statements module alone.

It never elaborates the proof file, so nothing the proof declares (a `macro_rules`
rewriting `#print axioms`, notation, options) can reach it. The adversarial review
of 18 November 2026 got `sorry` proofs past the first gate exactly that way.

For each pair it checks:
- the theorem exists, is a `theorem`, and its type is *literally* the statement
  constant, declared in its statements module and equal to that module's own;
- the axioms its value reaches, by walking the terms: only propext,
  Classical.choice and Quot.sound.
Then it replays every constant outside the base (Cores, Statements, the proof)
through the kernel, as lean4checker does, so a declaration added by a
metaprogram that skipped the kernel is caught.
Prints `AUDIT OK` and exits 0, or names the failure and exits 1.
-/
import Lean
open Lean

def allowed : List Name := [``propext, ``Classical.choice, ``Quot.sound]

partial def reach (env : Environment) (n : Name) : StateM (NameSet × NameSet) Unit := do
  let (seen, axs) ← get
  if seen.contains n then return
  set (seen.insert n, axs)
  match env.find? n with
  | some (.axiomInfo _) => modify fun (s, a) => (s, a.insert n)
  | some ci =>
    -- `allowOpaque := true`: without it `value?` returns nothing for a theorem, and
    -- the walk never looks inside a proof (the first draft's bug: it reported only
    -- `Classical.choice` where `#print axioms` reports three). Mirrors Lean's own
    -- `CollectAxioms.collect`, including an inductive's constructors.
    let deps := ci.type.getUsedConstants ++
      ((ci.value? (allowOpaque := true)).map (·.getUsedConstants)).getD #[]
    let ctors := match ci with | .inductInfo v => v.ctors.toArray | _ => #[]
    for d in deps ++ ctors do reach env d
  | none => modify fun (s, a) => (s, a.insert (`missing ++ n))

def main (args : List String) : IO UInt32 := do
  let baseStr :: modStr :: pairs := args | IO.eprintln "usage: Audit <Base> <Module> thm=stmt ..."; return 2
  initSearchPath (← findSysroot)
  -- No extensions: loading them would run the imported modules' initializers,
  -- including any the proof file declares. Constants are all the audit needs.
  -- The statements modules: each statement's root namespace (`Statements.x` → module
  -- `Statements`). Imported beside the proofs, so a proof library that declares one of
  -- their constants itself fails here, and alone, as the reference.
  let mut stmtMods : Array Name := #[]
  for pair in pairs do
    if let [_, stmtS] := pair.splitOn "=" then
      let m := stmtS.toName.getRoot
      if !stmtMods.contains m then stmtMods := stmtMods.push m
  let env ← try
      importModules ((stmtMods ++ #[modStr.toName]).map ({ module := · })) {} (trustLevel := 0)
    catch e =>
      IO.println s!"FAIL import: {e}"
      IO.println "AUDIT FAILED"
      return 1
  let ref ← importModules (stmtMods.map ({ module := · })) {} (trustLevel := 0)
  let mut ok := true
  for pair in pairs do
    let [thmS, stmtS] := pair.splitOn "=" | IO.eprintln s!"bad pair {pair}"; return 2
    let thm := thmS.toName
    let stmt := stmtS.toName
    match env.find? thm with
    | some (.thmInfo info) =>
      if info.type != .const stmt [] then
        IO.println s!"FAIL {thm}: its type is not the constant {stmt}"
        ok := false
      let home := (env.getModuleIdxFor? stmt).map (env.header.moduleNames[·.toNat]!)
      if home != some stmt.getRoot then
        IO.println s!"FAIL {stmt}: declared in {home}, not in the module {stmt.getRoot}"
        ok := false
      match env.find? stmt, ref.find? stmt with
      | some (.defnInfo a), some (.defnInfo b) =>
        if a.type != b.type || a.value != b.value then
          IO.println s!"FAIL {stmt}: not the statements module's own definition"
          ok := false
      | _, _ =>
        IO.println s!"FAIL {stmt}: not a definition of the statements module"
        ok := false
      let ((), (_, axs)) := (reach env thm).run ({}, {})
      let bad := axs.toList.filter (fun a => !allowed.contains a)
      IO.println s!"{thm}: axioms {axs.toList}"
      if !bad.isEmpty then
        IO.println s!"FAIL {thm}: disallowed axioms {bad}"
        ok := false
    | some _ => IO.println s!"FAIL {thm}: not a theorem"; ok := false
    | none => IO.println s!"FAIL {thm}: not found"; ok := false
  -- Kernel replay of everything not in the base (which the gate trusts).
  let base ← importModules #[{ module := baseStr.toName }] {} (trustLevel := 0)
  let mut fresh : Std.HashMap Name ConstantInfo := {}
  for (n, ci) in env.constants.toList do
    if (base.find? n).isNone then fresh := fresh.insert n ci
  try
    discard <| base.toKernelEnv.replay fresh
    IO.println s!"kernel replay: {fresh.size} constants re-checked"
  catch e =>
    IO.println s!"FAIL kernel replay: {e}"
    ok := false
  IO.println (if ok then "AUDIT OK" else "AUDIT FAILED")
  return if ok then 0 else 1
