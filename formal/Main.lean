/- Executable for the narrow ContractReview evidence-gate model.

   Usage:
     contractreview check <file>
     contractreview check-stdin

   Reads JSON with:
     clause_evidence: array of 1..100 status strings
     parties_authority, execution_method, governing_law_review,
     approval_decision: status strings

   Status strings are exactly: confirmed, missing, unknown, contradictory.
   Prints exactly `conditions_satisfied` or `blocked`.
   Exits 2 on invalid input.

   This program models supplied labels only. It does not authorise any
   signature, notice, payment, waiver, termination, or other external action. -/
import Lean.Data.Json
import ContractReview

open ContractReview

def parseEvidenceStatus (s : String) : Except String Evidence :=
  match Evidence.parse s with
  | some e => pure e
  | none => throw s!"invalid status: {s}"

def parseGate (j : Lean.Json) (key : String) : Except String Evidence := do
  let v ← j.getObjVal? key
  let s ← v.getStr?
  parseEvidenceStatus s

def parseReviewInput (input : String) : Except String ReviewInputs := do
  let j ← Lean.Json.parse input
  let clauseJson ← j.getObjVal? "clause_evidence"
  let arr ← clauseJson.getArr?
  if arr.isEmpty then
    throw "clause_evidence must not be empty"
  if arr.size > 100 then
    throw "clause_evidence must contain at most 100 items"
  let clauses ← arr.toList.mapM fun item => do
    let s ← item.getStr?
    parseEvidenceStatus s
  let parties ← parseGate j "parties_authority"
  let execution ← parseGate j "execution_method"
  let governing ← parseGate j "governing_law_review"
  let approval ← parseGate j "approval_decision"
  pure
    { clauseEvidence := clauses,
      partiesAuthority := parties,
      executionMethod := execution,
      governingLawReview := governing,
      approvalDecision := approval }

def reportResult (input : String) : IO UInt32 := do
  match parseReviewInput input with
  | .error msg =>
    IO.eprintln s!"invalid input: {msg}"
    pure 2
  | .ok review =>
    if modeledConditions review then
      IO.println "conditions_satisfied"
    else
      IO.println "blocked"
    pure 0

partial def readStdinAll (stream : IO.FS.Stream) (acc : String := "") : IO String := do
  let line ← stream.getLine
  if line.isEmpty then
    pure acc
  else
    readStdinAll stream (acc ++ line)

def main (args : List String) : IO UInt32 := do
  match args with
  | ["check", path] =>
    try
      let input ← IO.FS.readFile path
      reportResult input
    catch _ =>
      pure 2
  | ["check-stdin"] =>
    let stdin ← IO.getStdin
    let input ← readStdinAll stdin
    reportResult input
  | _ =>
    IO.eprintln "usage: contractreview check <file> | contractreview check-stdin"
    pure 2
