# Exchange with the Epistemic Engine

NyeStack can use the completed Phase 0 calculus directly. The receiver chooses the question, ordered history and permission. It can also construct a new answer, give it to the Engine and read the resulting proof back. The common interface is a typed application in a particular context.

Use a trusted checkout and an independently obtained matching release. The [replay command](README.md#engine-replay) checks all 29 package members and consumes only the combined source and binary fixtures. The separate Engine archive and any personal history stay outside this repository. No network access or Atlas export is needed. Run this locally with Lean 4.37.1. The repository gate uses the same compiler and covers the public modules. It cannot certify these external applications.

## What crosses the boundary

| Input | Checked conclusion | What stays with the recipient |
|---|---|---|
| A host law with open premises | An abstract Engine proof tree can be interpreted after every premise is filled. | A representation theorem is required before treating a host proposition as a native term. |
| A typed term at the exact question | The receiving checker validates it and the two-event intake constructs a live row. Legacy questions retain their syntax restriction. | Keep the original authorization and history. Standalone intake does not preserve a dependency list. |
| A term with imported arguments | The prepared ports, ordered sources and open body determine the exact substituted term, normal result and replayable row. | Authority to issue the administrative events stays external. |
| A detached bundle | The recipient can preview and simulate fresh identifiers under the same discipline. | Simulation does not commit its plan. Check the requested generation in the chosen history before live use. |
| A live bundle | The complete request, current fragment and local permission yield a typed use. | Recheck after every policy or history change. Version, generation and key alone cannot distinguish two forks. |

The local one-byte record profile concatenates three canonical frames in order, the original request, current proof bundle and standalone record. Their boundaries are unique on successful transfers. This envelope is for the bounded storage example. It has no new Engine message kind. The sample writer keeps a maximum of 4,096 one-byte records and accepts at most 65,536 input bytes at its parser. A logically valid proof can exceed either bound. The history used for a live check must remain authoritative at the time of any external action. There is no distributed transaction between an independently changing ledger and SQLite.

## Checking the clients

The loader reads the following seven named Lean blocks exactly once. It checks each digest in [engine-pins.json](engine-pins.json). It also reads the three [A1 clients](../capability/Interop.md), confirms the old digests and redirects only their external imports to the combined release. This avoids defining earlier languages twice. The unchanged public section example is staged as FiberSelector to keep its module name distinct.

The pin file lists the audited declarations and exact axiom sets. The core application, live witness, withdrawal, composition, migration, byte comparison and outbound proofs are checked without axioms. Some host examples and the executable recipe and storage results use the indicated standard Lean axioms. The host checker, IO, Python and SQLite lie outside those proofs.

### AssuranceClient

```lean
import TransferClient
import PhaseZeroComplete
import TriangleRules
import FreshConsumer
import FiberSelector

namespace NyeStack.EngineRules
open PhaseFive TriangleRules Assurance
universe u v w x

/-- A family of host laws yields an Engine rule presentation. A checked
    open tree gives a host proof only after filling the original hypotheses. -/
theorem applyChecked {R : Type u} (lib : R → Law) {I : Type v} {Γ : I → Prop}
    (inputs : ∀ i, Γ i) (t : Tree (Transfer.theory lib) I) (q : Prop)
    (h : Checks (Transfer.theory lib) Γ t q) : q :=
  (Transfer.interpret lib (fun i => ⟨inputs i⟩) t q h).down

/-- Pointwise import of translated proofs. No choice of target template
    is inferred from a statement about semantic preservation. -/
def imported {A : Theory} {R : Type u} {lib : R → Law}
    (F : Morphism A (Transfer.theory lib)) {I : Type v} {Γ : I → A.J}
    {p : A.J} (d : Evidence A Γ p) :
    Transfer.Proof (B := Transfer.theory lib) (fun i => F.on (Γ i)) (F.on p) :=
  ⟨F.send d.val,F.transfer d.property⟩

def T := Transfer.theory library

def path (p : Provider) {I : Type u} : Tree T I :=
  .node .lift fun _ => .node (.verify p) fun _ => .node (.certificate p) Empty.elim

theorem accepted (p : Provider) {I : Type u} (Γ : I → T.J) : Checks T Γ (path p) goal := by
  exact Checks.node (A := T) (Γ := Γ) TriangleRules.Id.lift fun _ =>
    Checks.node (A := T) (.verify p) fun _ => Checks.node (A := T) (Γ := Γ) (.certificate p) (f := Empty.elim) fun i => Empty.elim i

def source (p : Provider) (_ : Unit) : Law := fact (consumer p)

def compile (p : Provider) : Morphism (Transfer.theory (source p)) T where
  on := id
  code _ := path p
  valid _ := accepted p _

def batch (p : Provider) : Evidence T (fun i : Empty => nomatch i) goal :=
  imported (lib := library) (compile p)
    (Γ := fun i : Empty => nomatch i) (p := goal)
    ⟨.node () Empty.elim, Checks.node (A := Transfer.theory (source p))
      (Γ := fun i : Empty => nomatch i) () (f := Empty.elim) fun i => Empty.elim i⟩

theorem received (p : Provider) : ∀ x, ¬ CNF.Triangle.legal x :=
  applyChecked library (Γ := fun i : Empty => nomatch i)
    (fun i => nomatch i) (batch p).val goal (batch p).property

theorem composed (F : Morphism T T) (p : Provider) :
    Tree.Same (((Morphism.unit T).comp F).send (batch p).val)
      (F.send ((Morphism.unit T).send (batch p).val)) :=
  Morphism.reuse (Morphism.unit T) F (fun i : Empty => nomatch i) (fun _ : Unit => goal)
    (fun _ => batch p) ()

theorem separate : ¬ Tree.Same (path (I := Empty) .resolution) (path .enumeration) := by
  intro e
  cases e with
  | node _ kids => cases kids ()

theorem wrongGoal (p : Provider) :
    ¬ Checks T (fun i : Empty => nomatch i) (path p) (CNF.Unsat CNF.Triangle.relaxed) :=
  fun bad => scope (applyChecked library (Γ := fun i : Empty => nomatch i)
    (fun i => nomatch i) (path p) _ bad)

def game (_ : Unit) : Law := fact Observatory.throughPorts

theorem heldOut :
    (Cube.words 3).countP (Observatory.better Observatory.utility Observatory.rush 0) = 2 :=
  applyChecked game (Γ := fun i : Empty => nomatch i) (fun i => nomatch i)
    (.node () Empty.elim) _ (Checks.node (A := Transfer.theory game)
      (Γ := fun i : Empty => nomatch i) () (f := Empty.elim) fun i => Empty.elim i)

theorem fibers {A : Type u} {B : Type v} (f : A → B)
    (s : (b : B) → {a : A // f a = b}) :
    Function.RightInverse (FiberSection.selected f s) f ∧ Function.Injective (FiberSection.selected f s) :=
  ⟨FiberSection.right_inverse f s,FiberSection.injective f s⟩

#print axioms applyChecked
#print axioms received
#print axioms composed
#print axioms separate
#print axioms wrongGoal
#print axioms heldOut
#print axioms fibers
end NyeStack.EngineRules

```

The two triangle certificates give distinct proof trees for one question. Import an open tree only with evidence for each open slot. These host propositions use the Engine’s abstract presentation interface.

### LiveClient

```lean
import PhaseZeroComplete
import CheckedUse
import Binding

/- A recipient chooses its own question, history, scope, key and permission.
   Transport does not give authority to mutate that history. -/
namespace NyeStack.Live
open PhaseFour.Data Discovery Discovery.Ledger ProofProtocol
open Interchange

def calculus (S : Store) : Kernel where
  Ctx := Ctx
  Tm := Tm
  has Γ t A := PhaseFour.Data.Valid S ∧ Telescope S Γ ∧ Has S Γ t A
  check := PhaseFour.Data.check S
  decides _ _ _ := PhaseFour.Data.checked
  pi := Tm.pi
  app := Tm.app
  sub x := Tm.sub x 0
  applyLaw _ _ _ _ _ f a := ⟨f.1,f.2.1,.app f.2.2 a.2.2⟩

def binding (S : Store) : Kernel.Binding (calculus S) where
  univ := Tm.univ
  extend := List.cons
  lam := Tm.lam
  intro _ _ _ _ _ _ a b t := ⟨a.1,a.2.1,.lam a.2.2 b.2.2 t.2.2⟩
  cut _ _ _ _ _ t x := ⟨x.1,x.2.1,substitution x.1 t.2.2 x.2.2⟩

def pairs (S : Store) : Kernel.Pairs (binding S) where
  sigma := Tm.sig
  pair := Tm.pair
  fst := Tm.fst
  snd := Tm.snd
  intro _ _ _ _ _ _ _ a b x y := ⟨a.1,a.2.1,.pair a.2.2 b.2.2 x.2.2 y.2.2⟩
  split _ _ _ _ t := ⟨⟨t.1,t.2.1,.fst t.2.2⟩,⟨t.1,t.2.1,.snd t.2.2⟩⟩

variable {x : Scope} {q : Question} {v : Nat} {p : Post (engine v)}
  {h : List Event} {d : Delivered (engine v)} {b : Bytes}

abbrev Query (x : Scope) := (calculus x.store).Request x.target.assumptions

def ask (x : Scope) (c : (calculus x.store).Catalog x.target.assumptions)
    (permission : Kernel.Key → Bool) : Query x :=
  ⟨x.target.type,c,permission⟩

/-- A recipient's catalog and permissions determine what can be assembled.
    The legacy fragment still requires its own syntax check. -/
theorem submit (r : q.Resolves x) {c permission} (u : Kernel.Use (ask x c permission)) :
    q.checkProof u.term = true ↔ (q.claim.legacy = true → Legacy.term u.term = true) := by
  refine ⟨fun k => (Question.witness (Question.check_iff.mp k) r).1,?_⟩
  exact fun f => Question.check_iff.mpr ⟨x,r,f,u.proof.valid.2.2⟩

theorem issue (v k : Nat) (r : q.Resolves x) {c permission}
    (u : Kernel.Use (ask x c permission)) :
    (∃ n, filled (recorded v k q u.term n) ∈
      (cold (engine v) (standalone v k q u.term)).rows) ↔
    (q.claim.legacy = true → Legacy.term u.term = true) :=
  (intake v k q u.term).symm.trans (submit r u)

/-- Indexed by the exact recipient history and request. A detached check
    cannot construct this witness. -/
structure Admission (h : List Event) (p : Post (engine v)) (b : Bytes) where
  item : Delivered (engine v)
  verified : checkCurrent (cold (engine v) h).rows (request p) b = some item

theorem bound (a : Admission h p b) :
    b = fragment (cold (engine v) h).rows p.pin ∧
    a.item.1 = p ∧ filled a.item ∈ (cold (engine v) h).rows := by
  have e := a.verified
  rw [checkCurrent, request, Codec.roundTrip] at e
  exact (compared (ProofProtocol.sound _ _).1).mp e

def read (h : List Event) (p : Post (engine v)) (b : Bytes) : Option (Admission h p b) :=
  match k : checkCurrent (cold (engine v) h).rows (request p) b with
  | some d => some ⟨d,k⟩
  | none => none

theorem exactRead : (read h p b).isSome = true ↔
    b = fragment (cold (engine v) h).rows p.pin ∧
    ∃ d : Delivered (engine v), d.1 = p ∧ filled d ∈ (cold (engine v) h).rows := by
  unfold read
  split
  · rename_i d k
    have f := bound (h := h) (p := p) (b := b) ⟨d,k⟩
    exact ⟨fun _ => ⟨f.1,d,f.2⟩,fun _ => rfl⟩
  · rename_i no
    refine ⟨fun t => (by cases t),?_⟩
    rintro ⟨e,d,r,m⟩
    have y := (compared (ProofProtocol.sound _ _).1).mpr ⟨e,r,m⟩
    rw [checkCurrent, request, Codec.roundTrip] at no
    change compareFragment _ _ _ = none at no
    rw [y] at no
    cases no

def key (p : Post (engine v)) : Kernel.Key := ⟨v,p.pin.generation,p.pin.key⟩

theorem atPin {w : Nat} (a : Post (engine v)) (z : Post (engine w)) :
    key a = key z ↔ v = w ∧ a.pin = z.pin := by
  constructor
  · intro e
    have ver := congrArg Kernel.Key.library e
    have gen := congrArg Kernel.Key.revision e
    have loc := congrArg Kernel.Key.slot e
    refine ⟨ver,?_⟩
    exact (show ∀ i j : Pin, i.key = j.key → i.generation = j.generation → i = j from by
      rintro ⟨_,_⟩ ⟨_,_⟩ e f
      cases e; cases f; rfl) _ _ loc gen
  · rintro ⟨rfl,e⟩
    unfold key
    rw [e]

#print axioms submit
#print axioms issue
#print axioms exactRead
#print axioms atPin
end NyeStack.Live

namespace NyeStack.Live
open PhaseFour.Data Discovery Discovery.Ledger ProofProtocol Interchange
variable {v : Nat} {h : List Event} {p : Post (engine v)} {b : Bytes} {x : Scope}

theorem Admission.proves (a : Admission h p b) (r : (question p).Resolves x) :
    (question p).Proved x (result a.item).1 := by
  obtain ⟨_,_,c,_⟩ := Discovery.Ledger.live (bound a).2.2
  have j := c.judgment
  rw [(bound a).2.1] at j
  exact j.proof r

def declaration (r : (question p).Resolves x) (a : Admission h p b) :
    (calculus x.store).Declaration x.target.assumptions :=
  ⟨x.target.type,(result a.item).1,r.ready.1,r.formed.1,(a.proves r).2⟩

/-- Permit and exact evidence are both required. The sender cannot query
    a different post by supplying an alternative key in the recipe. -/
def catalog (h : List Event) (r : (question p).Resolves x) (b : Bytes) :
    (calculus x.store).Catalog x.target.assumptions :=
  fun k => if k = key p then (read h p b).map (declaration r) else none

def query (h : List Event) (r : (question p).Resolves x) (b : Bytes)
    (allow : Kernel.Key → Bool) := ask x (catalog h r b) allow

theorem selected (a : Admission h p b) (r : (question p).Resolves x)
    {allow : Kernel.Key → Bool} (yes : allow (key p) = true) :
    (query h r b allow).view (key p) = some (declaration r a) := by
  unfold Kernel.Request.view query ask catalog
  dsimp only
  rw [ite_eq_left yes,ite_eq_left rfl]
  unfold read
  split
  · rename_i d e
    have eq := Option.some.inj (e.symm.trans a.verified)
    cases a
    cases eq
    rfl
  · rename_i e
    cases e.symm.trans a.verified

def consume (a : Admission h p b) (r : (question p).Resolves x)
    {allow : Kernel.Key → Bool} (yes : allow (key p) = true) :
    Kernel.Use (query h r b allow) :=
  ⟨.use (key p),(result a.item).1,.use (selected a r yes) (declaration r a).valid⟩

theorem canUse (r : (question p).Resolves x) (allow : Kernel.Key → Bool) :
    (∃ t, Kernel.Recipe.Derives (query h r b allow).view (.use (key p)) x.target.type t) ↔
      allow (key p) = true ∧ (read h p b).isSome = true := by
  constructor
  · rintro ⟨_,d⟩
    obtain ⟨_,e⟩ := Kernel.Recipe.present d (key p) rfl
    unfold Kernel.Request.view query ask catalog at e
    dsimp only at e
    split at e
    · rename_i yes
      refine ⟨yes,?_⟩
      cases k : read h p b with
      | some => rfl
      | none => rw [ite_eq_left (show key p = key p from rfl),k] at e; cases e
    · cases e
  · rintro ⟨yes,t⟩
    unfold read at t
    split at t
    · rename_i d k
      let u := consume (h := h) (b := b) ⟨d,k⟩ r yes
      exact ⟨_,u.proof⟩
    · cases t

theorem eligible (r : (question p).Resolves x) (allow : Kernel.Key → Bool) :
    (Kernel.Use.accept (query h r b allow) (.use (key p))).isSome = true ↔
      allow (key p) = true ∧ (read h p b).isSome = true :=
  (Kernel.Use.success _ _).trans (canUse r allow)

/-- A fresh use can survive an unrelated append. Compare the original
    packet, not just the normalized answer or a name. -/
theorem survives (a : Admission h p b) (j : List Event) :
    checkCurrent (cold (engine v) (h ++ j)).rows (request p) b = some a.item ↔
      ∃ z, z ∈ (cold (engine v) (h ++ j)).rows ∧ z.post.pin = p.pin := by
  have e := bound a
  have k := (transferable e.2.2).2.2 j
  rw [e.2.1,← e.1] at k
  exact k

/-- The old detached witness survives a withdrawal. The old post is
    ineligible for a new application at every subsequent history. -/
theorem withdrawn {d : Delivered (engine v)} {c : Control (engine v)}
    {t : State (engine v)} (m : filled d ∈ (cold (engine v) h).rows)
    (op : Controlled (cold (engine v) h) c t)
    (f : Affected (cold (engine v) h).rows c.2.key d.1.pin)
    (r : (question d.1).Resolves x) (j k : List Event)
    (after : cold (engine v) k = play t j) (allow : Kernel.Key → Bool) :
    readProof v (request d.1) (fragment (cold (engine v) h).rows d.1.pin) = some (asRecord d) ∧
    ∀ packet, ¬ ∃ a : Kernel.Use (query k r packet allow), a.code = .use (key d.1) := by
  refine ⟨(transferable m).1,?_⟩
  rintro packet ⟨a,ok⟩
  have valid := a.proof
  rw [ok] at valid
  have got := ((canUse (h := k) (b := packet) r allow).mp ⟨_,valid⟩).2
  have no := (withdrawnProof (ProofProtocol.sound _ _) m op f j).2 packet
  unfold read at got
  split at got
  · rename_i d' e
    rw [after,checkCurrent,request,Codec.roundTrip] at e
    change compareFragment _ _ _ = some _ at e
    cases no.symm.trans e
  · cases got

#print axioms Admission.proves
#print axioms consume
#print axioms canUse
#print axioms eligible
#print axioms survives
#print axioms withdrawn
end NyeStack.Live
```

Use the indexed calculus as the receiver for application, substitution and dependent pairs. Check the complete question, evidence, version, generation, key and history. A valid detached proof can survive a withdrawal. Live use cannot.

### CompositionClient

```lean
import LiveClient

namespace NyeStack.Live
open PhaseFour.Data Discovery Discovery.Arguments Discovery.Ledger ProofProtocol Interchange
variable {v k : Nat} {h : List Event} {p : Post (engine v)} {bytes : Bytes}
  {x : Scope} {u : ArgumentList} {ds : List (Delivered (engine v))}
  {s : Specification} {pins : List Pin}

/-- The temporary application is open over exactly the routed input
    telescope. The theorem below supplies the actual imported terms. -/
def openGoal (u : ArgumentList)
    (c : (calculus u.1.store).Catalog (frame u.1.target.assumptions u.2))
    (permission : Kernel.Key → Bool) :
    (calculus u.1.store).Request (frame u.1.target.assumptions u.2) :=
  ⟨liftOver u.2 u.1.target.type,c,permission⟩

theorem body {c permission} (a : Kernel.Use (openGoal u c permission))
    (old : s.question.claim.legacy = true →
      Legacy.term a.term = true ∧ Legacy.term (fill u.2 a.term) = true) :
    Produces s.question u (some a.term) (fill u.2 a.term) :=
  .provided ⟨old,a.proof.valid.2.2⟩

/-- These are real administrative and submission events. Executing the
    composed use requires authority over the administrative channel. -/
theorem composed (sources : Sources (prune k (cold (engine v) h).rows) pins ds)
    (plan : s.Prepared (visible ds) u) {c permission}
    (a : Kernel.Use (openGoal u c permission))
    (old : s.question.claim.legacy = true →
      Legacy.term a.term = true ∧ Legacy.term (fill u.2 a.term) = true) :
    let base := cold (engine v) h
    let events := ProofProtocol.pair base k s pins ds (some a.term)
    let post := ProofProtocol.issue base k s pins
    ∃ n, let answer := (fill u.2 a.term,n)
         let next := posted base k s pins (some a.term) answer
         let row : Delivered (engine v) := (post,some a.term,answer)
         cold (engine v) (h ++ events) = next ∧ rebuild base events = some next ∧
         filled row ∈ (cold (engine v) (h ++ events)).rows ∧
         PortableResult v (h ++ events) row := by
  obtain ⟨n,p,r⟩ := readySolution (ProofProtocol.sound _ _) sources plan (body a old)
  refine ⟨n,(cold_append _ _ _).trans p,r,?_⟩
  have m : filled (D := engine v) (ProofProtocol.issue (cold (engine v) h) k s pins,
      some a.term,(fill u.2 a.term,n)) ∈
      (cold (engine v) (h ++ ProofProtocol.pair (cold (engine v) h) k s pins ds
        (some a.term))).rows := by
    rw [cold_append,p]
    exact .head _
  exact ⟨m,transferable m⟩

/-- Genuine reissuance of a detached proof. No shared names, no default
    destination permission and no automatic change to the receiver. -/
theorem reissue {b x : Bytes} {d : Delivered (engine v)}
    (localProof : checkProof (engine v) b x = some d) (receiver : List Event) :
    ∃ a t token, Reissue.preview (engine v) receiver b x = some token ∧
      Reissue.simulate (engine v) receiver b x token = some (a,t) ∧
      ProofProtocol.Subset (cold (engine v) receiver).rows t.rows ∧
      ∃ p : Post (engine v), ∃ z : Admission (receiver ++ a.events) p a.proof,
        a.query = request p ∧ p.subject = d.1.subject ∧ z.item.2 = d.2 ∧
        Absent p.pin.key (cold (engine v) receiver).rows := by
  have checked : readProof v b x = some (asRecord d) := by rw [readProof,localProof]; rfl
  obtain ⟨a,t,token,e,m,_⟩ := (exchange receiver).mp checked
  obtain ⟨g,j,_,_,y,z,k,l,same,value,fresh⟩ := Reissue.simulated m
  cases Option.some.inj (k.symm.trans localProof)
  rw [g] at l
  obtain ⟨requestEq,_,_⟩ := (checkCurrent_iff (ProofProtocol.sound _ _).1).mp l
  rw [requestEq] at l
  exact ⟨a,t,token,e,m,j,z.1,⟨z,l⟩,requestEq,same,value,fresh⟩

#print axioms Discovery.Ledger.phaseZero
#print axioms body
#print axioms composed
#print axioms reissue
end NyeStack.Live
```

Fill an open application with the exact routed inputs. Keep all their pins. Reissue under the receiver’s discipline with a fresh key, an explicit plan and unchanged existing rows.

### MigrationClient

```lean
import JointClient
import LiveClient

/- Preserve the original pairs client's complete resolved context. An
   apparently empty local telescope can still have global parameters. -/
namespace NyeStack.Migration
open PhaseFour Discovery

def term (t : Pairs.Tm) := Data.Lift.term (Paths.Lift.term t)
def store (S : Pairs.Store) := Data.Lift.store (Paths.Lift.store S)
def ctx (Γ : Pairs.Ctx) := Data.Lift.ctx (Paths.Lift.ctx Γ)

variable {p : Pairs.Plan} {M : Pairs.Manifest} {S : Pairs.Store} {Δ Γ : Pairs.Ctx}
  {t A : Pairs.Tm} {i : Nat}

theorem same (pinned : p.receiver = some (S,Δ)) (Γ : Pairs.Ctx) (t A : Pairs.Tm) :
    Data.check (store S) (ctx (Γ ++ Δ)) (term t) (term A) = p.check Γ t A := by
  unfold term store ctx Pairs.Plan.check
  rw [pinned,Data.Lift.sameDecision,Paths.Lift.sameDecision]

def transfer (ok : p.run = some M) (pinned : p.receiver = some (S,Δ)) :
    Kernel.Transport (Engine.kernel ok) (Live.calculus (store S)) where
  env Γ := ctx (List.append Γ Δ)
  map _ := term
  preserves g x B v := Data.checked.mp
    ((same pinned g x B).trans ((Pairs.Plan.checkedAt ok).mpr v))

def ask (S : Pairs.Store) (Γ : Pairs.Ctx) (A : Pairs.Tm) (i : Nat) : Question :=
  ⟨⟨true,store S,[]⟩,(ctx Γ).isEmpty,.identity ⟨ctx Γ,term A,i⟩⟩

def scope (S : Pairs.Store) (Γ : Pairs.Ctx) (A : Pairs.Tm) (i : Nat) : Scope :=
  ⟨store S,⟨ctx Γ,term A,i⟩⟩

theorem resolves (pinned : p.receiver = some (S,Δ)) (f : p.check Γ A (.univ i) = true) :
    (ask S (Γ ++ Δ) A i).Resolves (scope S (Γ ++ Δ) A i) := by
  have a := Data.checked.mp ((same pinned _ _ _).trans f)
  refine ⟨⟨True.intro,a.1,True.intro,rfl⟩,.identity _,?_,?_,a.2⟩
  · change (ctx _).isEmpty = true → ctx _ = []
    cases ctx (Γ ++ Δ) with
    | nil => exact fun _ => rfl
    | cons => exact fun k => nomatch k
  · intro _
    have k := Earlier.embedded (Paths.Lift.store S)
    exact ⟨Data.Polarity.split.mpr ⟨k,rfl⟩,k,Data.Polarity.split.mpr
      ⟨Earlier.bound (Paths.Lift.ctx _),Legacy.earlier (Paths.Lift.term _)⟩⟩

/-- Reflect the verdict on this submitted term. No equivalence of all
    possible inhabitants in the two languages is needed. -/
theorem receipt (pinned : p.receiver = some (S,Δ)) (f : p.check Γ A (.univ i) = true)
    (v k : Nat) :
    let q := ask S (Γ ++ Δ) A i
    p.check Γ t A = true ↔ ∃ n, ProofProtocol.filled (Ledger.recorded v k q (term t) n) ∈
      (ProofProtocol.cold (engine v) (Ledger.standalone v k q (term t))).rows := by
  have r := resolves pinned f
  refine Iff.trans ?_ (Ledger.intake v k _ _)
  constructor
  · intro a
    have x := Data.checked.mp ((same pinned _ _ _).trans a)
    exact Question.check_iff.mpr ⟨_,r,(fun _ => Legacy.earlier _),x.2.2⟩
  · intro a
    exact (same pinned _ _ _).symm.trans (Data.checked.mpr
      ⟨r.ready.1,r.formed.1,(Question.witness (Question.check_iff.mp a) r).2⟩)

open Pairs.Consumer in
theorem migrated (a : left.check [] idK idType = true)
    (b : right.check [] (.var 0) (.var 1) = true) (v k : Nat) :
    ∃ S Δ i, client.receiver = some (S,Δ) ∧
      client.check [] (.var 2) (.univ i) = true ∧
      let q := ask S Δ (.var 2) i
      ∃ n, ProofProtocol.filled (Ledger.recorded v k q (term useRight) n) ∈
        (ProofProtocol.cold (engine v) (Ledger.standalone v k q (term useRight))).rows := by
  obtain ⟨s,f,_⟩ := Pairs.Plan.received (Pairs.Plan.parse admitted)
  have checked : client.check [] useRight (.var 2) = true := (Joint.roundTrip a b).2
  have x := checked
  rw [Pairs.Plan.check,f] at x
  have h := Pairs.checked.mp x
  obtain ⟨i,u⟩ := Pairs.regularity h.1 h.2.1 h.2.2
  have g : client.check [] (.var 2) (.univ i) = true := by
    rw [Pairs.Plan.check,f]
    exact Pairs.checked.mpr ⟨h.1,h.2.1,u⟩
  exact ⟨s,_,i,f,g,(receipt f g v k).mp checked⟩

#print axioms same
#print axioms transfer
#print axioms receipt
#print axioms migrated
end NyeStack.Migration
```

Embed the resolved A1 client, including the receiver’s global parameters. Preserve each checking decision, even when the submitted term is wrong.

### ByteClient

```lean
import CompositionClient
import Recipient

namespace NyeStack.Exchange
open Discovery Discovery.Ledger ProofProtocol Interchange

variable {v : Nat} {p : Post (engine v)} {h : List Event} {b x y : Bytes}

def take (h : List Event) (p : Post (engine v)) (x : Bytes)
    (allow : Kernel.Key → Bool) : Option Bytes :=
  if ok : allow (Live.key p) = true then
    match Live.read h p x with
    | none => none
    | some a =>
      match r : (question p).run with
      | none => none
      | some _ =>
        let u := Live.consume a (Question.exact.mp r) ok
        some (Standalone.record (question p) u.term (result a.item).2)
  else none

theorem atRequest (allow : Kernel.Key → Bool) :
    take h p x allow = some y ↔
    allow (Live.key p) = true ∧ readCurrent v h (request p) x = some y := by
  unfold take
  split
  · rename_i ok
    cases e : Live.read h p x with
    | none =>
      refine ⟨fun k => (by cases k),?_⟩
      rintro ⟨_,k⟩
      obtain ⟨d,g,f,m,_⟩ := current_exact.mp k
      have z := (engine v).post.inject g
      have t := (Live.exactRead (p := p) (h := h) (b := x)).mpr
        ⟨by rw [z]; exact f,d,z.symm,m⟩
      rw [e] at t
      cases t
    | some a =>
      obtain ⟨_,_,c,_⟩ := Discovery.Ledger.live (Live.bound a).2.2
      obtain ⟨w,r,_⟩ := c.judgment
      have z := (Live.bound a).2.1
      rw [z] at r
      have same : readCurrent v h (request p) x =
          some (Standalone.record (question p) (result a.item).1 (result a.item).2) := by
        rw [readCurrent,a.verified]
        exact congrArg some (congrArg (fun j => Standalone.record (question j)
          (result a.item).1 (result a.item).2) z)
      rw [same]
      dsimp only
      split
      · rename_i no
        cases no.symm.trans (Question.exact.mpr r)
      · exact ⟨fun t => ⟨ok,t⟩,fun t => t.2⟩
  · rename_i no
    exact ⟨fun k => (by cases k),fun k => (no k.1).elim⟩

def receive (v : Nat) (h : List Event) (b x : Bytes) (allow : Kernel.Key → Bool) :
    Option Bytes :=
  ((engine v).post.decode v 10 b).bind fun p => take h p x allow

theorem exact (allow : Kernel.Key → Bool) :
    receive v h b x allow = some y ↔
    ∃ d : Delivered (engine v), b = request d.1 ∧ allow (Live.key d.1) = true ∧
      x = fragment (cold (engine v) h).rows d.1.pin ∧
      filled d ∈ (cold (engine v) h).rows ∧ y = asRecord d := by
  constructor
  · intro e
    unfold receive at e
    cases g : (engine v).post.decode v 10 b with
    | none => rw [g] at e; cases e
    | some p =>
      rw [g] at e
      obtain ⟨ok,k⟩ := (atRequest (h := h) (x := x) (p := p) allow).mp e
      obtain ⟨d,f,u,m,z⟩ := current_exact.mp k
      have same := (engine v).post.inject f
      cases same
      exact ⟨d,(engine v).post.exact.mp g,ok,u,m,z⟩
  · rintro ⟨d,rfl,ok,u,m,z⟩
    unfold receive request
    change ((engine v).post.decode v 10 ((engine v).post.encode v 10 d.1)).bind _ = _
    rw [Codec.roundTrip]
    exact (atRequest allow).mpr ⟨ok,current_exact.mpr ⟨d,rfl,u,m,z⟩⟩

/-- The payload retains the exact pinned request, live fragment and
    computed result. It is a local envelope, never a new Engine opcode. -/
def envelope (b x y : Bytes) := b ++ (x ++ y)

def send (v : Nat) (h : List Event) (b x : Bytes) (allow : Kernel.Key → Bool)
    (state : Recipient.State) (owner : Recipient.Key) (tick : Nat)
    (writer : Recipient.Stamp) : Recipient.Reply :=
  match receive v h b x allow with
  | none => .denied
  | some y => Recipient.respond state ⟨owner,tick,.submit ⟨1,envelope b x y⟩ writer⟩

theorem stored {allow state owner tick writer receipt}
    (ok : send v h b x allow state owner tick writer = .stored receipt) :
    ∃ d : Delivered (engine v), b = request d.1 ∧ allow (Live.key d.1) = true ∧
      x = fragment (cold (engine v) h).rows d.1.pin ∧
      filled d ∈ (cold (engine v) h).rows ∧
      receipt.body = ⟨1,envelope b x (asRecord d)⟩ ∧
      Recipient.Authorized state ⟨owner,tick,.submit receipt.body writer⟩ receipt := by
  unfold send at ok
  split at ok
  · cases ok
  · rename_i y e
    obtain ⟨d,l,g,t,m,rfl⟩ := (exact allow).mp e
    have a := Recipient.authorized ok
    have eq := a.2.2.2.2.2.1
    change Recipient.Call.submit _ _ = .submit _ _ at eq
    have z := (Recipient.Call.submit.inj eq).1
    refine ⟨d,l,g,t,m,z.symm,?_⟩
    rw [← z]
    exact a

/-- No two successful transfers can split an identical payload differently. -/
theorem unique {w : Nat} {h' : List Event} {b' x' y' : Bytes} {allow allow'}
    (left : receive v h b x allow = some y)
    (right : receive w h' b' x' allow' = some y')
    (e : envelope b x y = envelope b' x' y') :
    v = w ∧ b = b' ∧ x = x' ∧ y = y' := by
  obtain ⟨d,rfl,_,rfl,_,_⟩ := (exact allow).mp left
  obtain ⟨z,rfl,_,rfl,_,_⟩ := (exact allow').mp right
  have g := (engine v).post.delimit (engine w).post e
  obtain ⟨i,j⟩ := Interchange.separate e
  obtain ⟨k,l⟩ := Interchange.separate j
  exact ⟨g.1,congrArg Interchange.frame i,congrArg Interchange.frame k,l⟩

def run (v : Nat) (observed b x : Bytes) (allow : Kernel.Key → Bool) : Option Bytes :=
  (ProofProtocol.event.list.decode v 8 observed).bind fun h => receive v h b x allow

theorem fromFiles {observed : Bytes} (allow : Kernel.Key → Bool) :
    run v observed b x allow = some y ↔
      ∃ h, observed = tape (engine v) h ∧ receive v h b x allow = some y := by
  unfold run
  constructor
  · intro e
    cases k : ProofProtocol.event.list.decode v 8 observed with
    | none => rw [k] at e; cases e
    | some h => rw [k] at e; exact ⟨h,Codec.exact _ |>.mp k,e⟩
  · rintro ⟨h,rfl,e⟩
    change ((ProofProtocol.event.list.decode v 8
      (ProofProtocol.event.list.encode v 8 h)).bind _) = _
    rw [Codec.roundTrip]
    exact e

#print axioms unique
#print axioms fromFiles
#print axioms atRequest
#print axioms exact
#print axioms stored
end NyeStack.Exchange
```

Bind the imported term to the request bytes and exact proof fragment. A write additionally requires the owner, writer, tick and empty job at the recipient.

### OutboundClient

```lean
import ByteClient

/- A new dependent result emitted through the receiving calculus.
   The two producers have separate keys. The receiver chooses the endpoint. -/
namespace NyeStack.Outbound
open PhaseFour.Data Discovery Discovery.Ledger ProofProtocol Interchange

def bit := Tm.fin 0 2
def on := Tm.tag 0 2 1
def off := Tm.tag 0 2 0
def family := Tm.idn bit (.var 0) (.var 0)
def diagonal := Tm.lam bit (.rf bit (.var 0))
def applied := Tm.app diagonal on
def direct := Tm.rf bit on
def target (y : Tm) : Target := ⟨[],.idn bit on y,0⟩
def goal (y : Tm) : Question := ⟨⟨true,[],[]⟩,true,.indexed (target y)⟩
def home (y : Tm) : Scope := ⟨[],target y⟩

theorem arg : Has [] [] on bit := .tag (by decide)
theorem localBit : Has [] [bit] (.var 0) bit := .var (A := bit) rfl
theorem resolves {y} (a : Has [] [] y bit) : (goal y).Resolves (home y) :=
  ⟨⟨True.intro,.empty,True.intro,rfl⟩,.indexed _,fun _ => rfl,
    (fun no => nomatch no), .nil,.idn .fin arg a⟩

def K := Live.calculus []
def fn : Kernel.Key := ⟨4,1,0⟩
def input : Kernel.Key := ⟨4,1,1⟩
def rule : K.Declaration [] := ⟨Tm.pi bit family,diagonal,.empty,.nil,
  .lam .fin (.idn .fin localBit localBit) (.rf .fin localBit)⟩
def value : K.Declaration [] := ⟨bit,on,.empty,.nil,arg⟩
def source : K.Catalog [] :=
  fun j => if j = fn then some rule else if j = input then some value else none
def ask := Live.ask (home on) source (fun _ => true)
def recipe : Kernel.Recipe K := .call bit family (.use fn) (.use input)
def useBoth : Kernel.Use ask :=
  let f : Kernel.Recipe.Derives ask.view (.use fn) rule.target diagonal :=
    .use (d := rule) rfl rule.valid
  let a : Kernel.Recipe.Derives ask.view (.use input) bit on :=
    .use (d := value) rfl value.valid
  let p := K.applyLaw [] diagonal on bit family f.valid a.valid
  ⟨recipe,applied,.call f a p p⟩

theorem admitted : (goal on).checkProof applied = true :=
  (Live.submit (resolves arg) useBoth).mpr (fun no => nomatch no)

theorem impossible (t : Tm) : (goal off).checkProof t ≠ true := by
  intro e
  have f := Question.witness (Question.check_iff.mp e)
    (resolves (y := off) (.tag (by decide)))
  have h : 1 = 0 := PhaseFour.Data.noConfusion .empty .nil (flatNil []) f.2
  cases h

def history (t : Tm) := standalone 1 17 (goal on) t
def post := ProofProtocol.issue (empty (engine 1)) 17 (single (goal on)) []
def packet (t : Tm) := fragment (cold (engine 1) (history t)).rows post.pin
def record (t n : Tm) := Standalone.record (goal on) t n
def receive (t : Tm) := Exchange.receive 1 (history t) (request post) (packet t)
  fun j => decide (j = Live.key post)

theorem checkedAgain {t} (ok : (goal on).checkProof t = true) :
    ∃ n, receive t = some (record t n) := by
  obtain ⟨n,m⟩ := (intake 1 17 (goal on) t).mp ok
  refine ⟨n,(Exchange.exact _).mpr ?_⟩
  exact ⟨recorded 1 17 (goal on) t n,rfl,decide_eq_true rfl,rfl,m,rfl⟩

theorem both :
    (∃ n, receive applied = some (record applied n)) ∧
    (∃ n, receive direct = some (record direct n)) :=
  ⟨checkedAgain admitted,checkedAgain (Question.check_iff.mpr
    ⟨_,resolves arg,(fun no => nomatch no),.rf .fin arg⟩)⟩

theorem noSwap {t u} (i : (goal on).checkProof t = true)
    (j : (goal on).checkProof u = true) (ne : t ≠ u)
    (allow : Kernel.Key → Bool) (y : Bytes) :
    Exchange.receive 1 (history u) (request post) (packet t) allow ≠ some y := by
  intro e
  obtain ⟨d,f,_,g,_⟩ := (Exchange.exact allow).mp e
  have pin := (engine 1).post.inject f
  rw [← pin] at g
  obtain ⟨n,m⟩ := (intake 1 17 (goal on) t).mp i
  obtain ⟨k,l⟩ := (intake 1 17 (goal on) u).mp j
  have one := fromFragment (ProofProtocol.sound _ _).1 m
  have two := fromFragment (ProofProtocol.sound _ _).1 l
  have same := fragmentUnique one two g
  exact ne (congrArg (fun a => (result a).1) same)

#print axioms noSwap
#print axioms admitted
#print axioms impossible
#print axioms checkedAgain
#print axioms both
end NyeStack.Outbound
```

Instantiate a dependent function on a separately supplied element. A literal equality proof normalizes to the same term. Switching their evidence fails even though their goals coincide.

### FileClient

```lean
import OutboundClient

/- Executable comparison only. The issuer's history and authority must
   come from the receiving application. Test rows use synthetic grants. -/
namespace NyeStack.Files
open ProofProtocol Discovery Interchange

def pin (v : Nat) (b : Bytes) : Option Kernel.Key :=
  ((engine v).post.decode v 10 b).map Live.key

def selected (k : Kernel.Key) (observed b x : Bytes) :=
  Exchange.run k.library observed b x fun j => decide (j = k)

def bytes (path : String) : IO Bytes := do
  return (← IO.FS.readBinFile path).data.toList

def emit (path : String) (result : Option Bytes) : IO Unit := do
  match result with
  | none => IO.FS.writeFile (path ++ ".status") "refused"
  | some r =>
    IO.FS.writeBinFile (path ++ ".bin") (ByteArray.mk r.toArray)
    IO.FS.writeFile (path ++ ".status") "accepted"

def trial (path : String) : IO Unit := do
  let obs ← bytes (path ++ ".history")
  let b ← bytes (path ++ ".request")
  let x ← bytes (path ++ ".fragment")
  let mode ← IO.FS.readFile (path ++ ".mode")
  let v := 1
  if mode == "review" then
    let token ← bytes (path ++ ".token")
    let some h := event.list.decode v 8 obs | throw (IO.userError "invalid test history")
    let D := engine v
    let some (a,t) := Reissue.simulate D h b x token | throw (IO.userError "review failed")
    emit (path ++ ".snapshot") (some (snapshot t))
    emit (path ++ ".plan") (some (tape D a.events))
    emit (path ++ ".new-request") (some a.query)
    emit (path ++ ".new-bundle") (some a.proof)
    let some k := pin v a.query | throw (IO.userError "invalid new request")
    emit path (selected k (tape D (h ++ a.events)) a.query a.proof)
    emit (path ++ ".changed") ((Reissue.simulate D h b (0::x) token).map fun r => snapshot r.2)
  else
    emit (path ++ ".detached") (Ledger.readProof v b x)
    emit path (Exchange.run v obs b x (fun _ => true))
    if mode == "positive" then
      let some k := pin v b | throw (IO.userError "invalid pinned request")
      emit (path ++ ".selected") (selected k obs b x)
      emit (path ++ ".expired") (selected {k with revision := k.revision + 1} obs b x)
      emit (path ++ ".wrongSlot") (selected {k with slot := k.slot + 1} obs b x)
      emit (path ++ ".wrongVersion") (selected {k with library := 2} obs b x)
      emit (path ++ ".trailing") (selected k (obs ++ [0]) b x)
      emit (path ++ ".truncated") (selected k obs b (x.take (x.length - 1)))
      emit (path ++ ".denied") (Exchange.run v obs b x fun _ => false)
      let some h := event.list.decode v 8 obs | throw (IO.userError "invalid test history")
      let owner : Recipient.Key := ⟨1,2,3,4,5⟩
      let stamp : Recipient.Stamp := ⟨1,6,7⟩
      let state : Recipient.State := ⟨owner,1,stamp,true,4,none⟩
      match Exchange.send v h b x (fun j => decide (j = k)) state owner 2 stamp with
      | .stored r => emit (path ++ ".stored") (some r.body.data)
      | .malformed => emit (path ++ ".stored") none
      | _ => throw (IO.userError "unexpected recipient state")

open Outbound in
def outward : IO Unit := do
  let b := request post
  emit "out.request" (some b)
  let some k := pin 1 b | throw (IO.userError "invalid publication")
  IO.FS.writeFile "out.key" (toString [k.library,k.revision,k.slot])
  for (label,t,other) in [("application",applied,direct),("literal",direct,applied)] do
    let x := packet t
    let h := tape (engine 1) (history t)
    emit (label ++ ".history") (some h)
    emit (label ++ ".fragment") (some x)
    emit (label ++ ".reference") (some (record t direct))
    emit (label ++ ".challenge") (some (Standalone.challenge (goal on)))
    emit (label ++ ".proposal") (some (Standalone.answer (goal on) t))
    emit (label ++ ".received") (selected k h b x)
    emit (label ++ ".swapped") (selected k h b (packet other))
    emit (label ++ ".wrong")
      (Standalone.run (Standalone.challenge (goal off)) (Standalone.answer (goal off) t))

end NyeStack.Files

open NyeStack.Files in
def main (args : List String) : IO Unit := do
  match args with
  | ["fixtures",count] =>
    let some n := count.toNat? | throw (IO.userError "invalid case count")
    for i in [:n] do trial (toString i)
    outward
  | ["receive",v,g,k] =>
    let some version := v.toNat? | throw (IO.userError "invalid engine version")
    let some generation := g.toNat? | throw (IO.userError "invalid request generation")
    let some slot := k.toNat? | throw (IO.userError "invalid request key")
    emit "result" (selected ⟨version,generation,slot⟩ (← bytes "history")
      (← bytes "request") (← bytes "fragment"))
  | _ => throw (IO.userError "select fixtures or receive")
```

Run the file comparison. IO, the issuer of the event order and caller authentication remain outside the calculus.
