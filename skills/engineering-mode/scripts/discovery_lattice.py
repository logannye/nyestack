"""An optional cross-library development question with its own receiving application."""

from pathlib import Path

import discovery_search as search
import proof_optional

ROOT = Path(__file__).resolve().parents[1] / "references"
MODULE = "DiscoveryLattice"
POLICY = dict(sha256="c98ee102518be54e609bc9482e8730c6d68842ad9b96046548c524193486abfd", core={"DiscoveryRoute": {}},
              imports=["DiscoveryRoute", "Mathlib.Order.FixedPoints"])


def example():
    route = (ROOT / "DiscoveryRoute.lean").read_text(encoding="utf-8")
    lattice = proof_optional.unpack((ROOT / "discovery-lattice.md").read_bytes(), POLICY, MODULE)
    q = search.example()
    law = "NyeStack.Discovery.fits_iff"
    context = """{X Y A : Type*} [CompleteLattice A] (obs : X → Y → Prop) (lo hi : X → A)
    (f : Reach obs → A →o A)"""
    goal = """(∃ act : Reach obs → A, (∀ y, f y (act y) ≤ act y) ∧
      ∀ (y : Reach obs) x, obs x y.val → lo x ≤ act y ∧ act y ≤ hi x)"""
    use = context + " (h : " + goal + ") (y : Reach obs) (x : X) (hx : obs x y.val) : "
    q.update(profile="mathlib", providers=[dict(module="DiscoveryRoute", source=route),
                                          dict(module=MODULE, source=lattice.decode())],
             imports=[MODULE], opens=["NyeStack.Discovery"], rules=[law],
             requires=[law, "NyeStack.Discovery.feasible_iff"], owners={law: MODULE},
             target=context + " :\n    " + goal +
             " ↔\n    ∀ y : Reach obs, (extend obs lo f y).lfp ≤ ⨅ x, ⨅ _ : obs x y.val, hi x",
             receiver=dict(target=use + "(extend obs lo f y).lfp ≤ hi x",
                           term="((nyAnswer obs lo hi f).mp h y).trans (iInf_le_of_le x (iInf_le_of_le hx le_rfl))",
                           reject=use + "(extend obs lo f y).lfp < hi x"))
    q["budget"].update(seconds=240, per_step=80000, total=800000)
    return search.validate(q)
