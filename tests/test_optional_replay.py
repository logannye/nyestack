"""Exercise optional replay boundaries with synthetic observations. Never run Lean here."""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"))

import proof_optional as optional  # noqa: E402
from engine_io import encode, key, sha  # noqa: E402


def observed(imports, edges):
    rows = [encode(dict(name=name, kind="theorem", internal=False, axioms=[],
                        requires=req, signature="mock " + name, body="")) for name, req in edges.items()]
    return b"\n".join([encode(imports), *rows]) + b"\n"


class OptionalReplay(unittest.TestCase):
    def test_hidden_dependency_through_native_helper(self):
        target, via, hidden = "NyeStack.Client.result", "NyeStack.Base.via", "NyeStack.Base.hidden"
        source = b"import Base\n"
        native = observed(["Init"], {via: [hidden], hidden: []})
        local = observed(["Init", "Base"], {target: [via]})
        _, base, graph = optional.observation("Base", native)
        _, exports, _ = optional.observation("Client", local)
        case = dict(theorem=target, requires=[via], excludes=[hidden])
        row = dict(core={"Base": dict(path="Base.lean")}, imports=["Base"], sha256=sha(source),
                   targets=exports, declarations=key(exports), cases=[case])
        lib = SimpleNamespace(source=lambda path: b"", modules={"Base.lean": {"exports": base}},
                              asset=lambda path: b"```lean\n" + source + b"```")
        args = SimpleNamespace(lean=Path("unused"))
        with patch.object(optional.Reader, "module"), patch.object(optional.Reader, "invoke") as invoke:
            invoke.side_effect = [native, local]
            with self.assertRaisesRegex(ValueError, "forbidden.*NyeStack.Base.hidden"):
                optional.replay(lib, {"modules": {"Client": row}}, args, [])
        case.update(requires=[hidden], excludes=[])
        record, edges = optional.compare("Client", row, local, {"Base": graph})
        self.assertEqual(record["cases"][target], key(sorted([target, via, hidden])))
        self.assertEqual(optional.dependencies(edges, target), {target, via, hidden})

    def test_receiver_pins_each_supplier_and_rejects_cycles(self):
        source = dict(imports=[], sha256=sha(b"source"))
        adapter = dict(imports=["Supplier"], sha256=sha(b"adapter"), clients={"Supplier": source["sha256"]})
        modules = dict(Adapter=adapter, Supplier=source)
        self.assertEqual(optional.import_order(modules), ["Supplier", "Adapter"])
        for pins in ({}, {"Supplier": sha(b"old")}, {"Unknown": source["sha256"]}):
            with self.subTest(pins=pins), self.assertRaisesRegex(ValueError, "source hashes"):
                optional.import_order(dict(modules, Adapter=dict(adapter, clients=pins)))
        source.update(imports=["Adapter"], clients={"Adapter": adapter["sha256"]})
        with self.assertRaisesRegex(ValueError, "cyclic import"):
            optional.import_order(modules)

    def test_private_names_preserve_exact_contracts(self):
        old = "_private.Spec.0.Q.h"
        new = "_private.Base.0.Q.h"
        public = "Q.Spec.h"
        spec = {old: {"shape": "immutable"}, public: {"shape": "other"}}
        expected = optional.native_contract("Base", spec)
        self.assertEqual(expected, {new: spec[old], public: spec[public]})
        with self.assertRaisesRegex(ValueError, "colliding"):
            optional.native_contract("Base", {**spec, new: spec[old]})

    def test_invalid_observer_header_and_hidden_axiom(self):
        bad = observed({"Init": 1}, {"NyeStack.Client.result": []})
        with self.assertRaisesRegex(ValueError, "ordered list"):
            optional.observation("Client", bad)
        with self.assertRaisesRegex(ValueError, "declaration rows"):
            optional.observation("Client", b'["Init"]')
        axiom = observed([], {"NyeStack.Base.hidden": []}).replace(b'"axioms":[]', b'"axioms":["sorryAx"]')
        with self.assertRaisesRegex(ValueError, "sorryAx"):
            optional.observation("Base", axiom)

    def test_signature_belongs_to_exporting_module(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path = "Mathlib/X.lean"
            (root / path).parent.mkdir()
            (root / path).write_bytes(b"reviewed")
            name = "Example.good"
            row = dict(name=name, term="P", conclusion="P", universes=[], arguments=[])
            spec = dict(sha256=sha(b"reviewed"), signatures={name: row})
            notes = {path: spec}
            policy = {"modules": {"Client": {"imports": ["Mathlib.X"], "core": {"Base": {"path": "Base.lean"}}}}}
            lib = SimpleNamespace(table=lambda _: notes, source=lambda _: b"reviewed",
                                  modules={"Base.lean": {"exports": {}}})
            self.assertIn(name, optional.suppliers(lib, policy, root, observe=lambda _: observed([], {name: []})))
            with self.assertRaisesRegex(ValueError, "compiled source"):
                optional.suppliers(lib, policy, root, observe=lambda _: observed([], {"Other": []}))
            notes["Base.lean"] = notes.pop(path)
            with self.assertRaisesRegex(ValueError, "native signature"):
                optional.suppliers(lib, policy)

    def test_search_paths_do_not_mix_profiles(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            dep = root / ".lake/packages/dep"
            dep.mkdir(parents=True)
            manifest = encode(dict(packages=[dict(name="dep", url="uri", rev="rev")]))
            (root / "lake-manifest.json").write_bytes(manifest)
            (root / "lean-toolchain").write_text(optional.release.POLICY["toolchain"] + "\n")
            for base in (root, dep):
                (base / "LICENSE").write_bytes(b"license")
            lock = dict(packages={"dep": dict(rev="rev", url="uri")},
                        manifest=sha(manifest), commit="rev", repo="uri")
            policy = dict(licenses={n: sha(b"license") for n in ("dep", "Mathlib")}, lock=key(lock),
                          modules={"Client": dict(imports=["Mathlib.X"], core={"Base": {}})})

            def git(base, *argv):
                return {"--show-toplevel": str(base), "HEAD": "rev", "origin": "uri", "--ignore-submodules=none": ""}[argv[-1]]

            wrong = dep / ".lake/build/lib/lean/Mathlib/X.olean"
            right = root / ".lake/build/lib/lean/Mathlib/X.olean"
            wrong.parent.mkdir(parents=True)
            right.parent.mkdir(parents=True)
            wrong.write_bytes(b"object")
            with patch.object(optional, "git", git), patch.dict(optional.release.POLICY, optional={"mathlib": lock}):
                with self.assertRaisesRegex(ValueError, "Mathlib build"):
                    optional.environment(root, policy)
                wrong.rename(right)
                self.assertEqual(optional.environment(root, policy)[1]["members"], 1)
                for name in ("Base", "Client", "Probe", "Combined"):
                    shadow = wrong.parents[1] / (name + ".olean")
                    shadow.write_bytes(b"shadow")
                    with self.assertRaisesRegex(ValueError, "shadowed"):
                        optional.environment(root, policy)
                    shadow.unlink()


if __name__ == "__main__":
    unittest.main()
