"""Run an actual Foundry generator against the AE2 WASM energy acceptor.

Use the unmodified release archives. This checks FE and idle ME demand, not
storage I/O, the terminal UI, pattern providers or autocrafting.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tomllib
import zipfile

from smoke import require
from test_dedicated import Dedicated, POS
from test_foundry_save_migration import NEW_PACKAGE, NEW_PIN, digest, provenance

RELEASES = {
    "af4b3aed451fe68c8c6af1a38a94aea70d475779fdd2cbb05cde64d78dbcbeb4": ("ae2", "0.8.0"),
    "dc7ac7ec89a38b4cff7c3d47c95f1d4882d637e216e174a50a8437be03c4c8c4": ("ae2_horizon", "0.8.2-preview.6"),
}


def exercise(s, receipt):
    def checkpoint(label, stored, remaining, accepted):
        s.condition(f"if data block {POS} {{energy:{stored},GeneratorRemaining:{remaining}}}")
        s.slot(6, "coal", 0)
        if accepted is None:
            s.condition("unless data block 5 200 2 energy")
        else:
            s.condition(f"if data block 5 200 2 {{energy:{accepted}}}")
        s.condition("if block 5 200 2 ae2:energy_acceptor")
        s.condition('if data block 6 200 2 Items[{Slot:0b,id:"ae2:item_storage_cell_1k",count:1}]')
        s.condition("if block 7 200 2 ae2:terminal")
        # Preserve the result even when the command-visible state disagrees
        # with measured consumption. This is not proof of an operable UI.
        probe = {state: s.probe_condition(f"if block 7 200 2 ae2:terminal[powered={state}]")[0]
                 for state in ("true", "false")}
        receipt["checks"][label] = dict(generator_fe=stored, fuel_remaining_fe=remaining,
                                        acceptor_fe=accepted, terminal_powered_probe=probe)

    s.start()
    for x, block in enumerate(("ironfurnaces:iron_furnace", "ae2:energy_acceptor",
                               "ae2:drive", "ae2:terminal"), 4):
        s.command(f"setblock {x} 200 2 {block}")
        s.condition(f"if block {x} 200 2 {block}")
    s.sprint(2)
    s.command(f"item replace block {POS} container.5 with ironfurnaces:augment_generator 1")
    s.command("item replace block 6 200 2 container.0 with ae2:item_storage_cell_1k 1")
    s.sprint(2)
    s.command(f"data merge block {POS} {{Side0:0,Side1:0,Side2:0,Side3:0,Side4:0,Side5:0}}")
    s.command(f"item replace block {POS} container.6 with minecraft:coal 1")
    s.sprint(20)
    checkpoint("disabled", 800, 31200, None)
    # The drive and terminal together consume 1.5 AE/t at 2 FE per AE.
    s.command(f"data merge block {POS} {{Side5:2}}")
    s.sprint(40)
    checkpoint("connected", 0, 29600, 2400 - 40 * 3)
    s.stop()
    s.start()
    s.sprint(20)
    checkpoint("restart", 0, 28800, 2280 + 20 * (40 - 3))
    s.command(f"data merge block {POS} {{Side5:0}}")
    s.sprint(2400)
    checkpoint("drained", 28800, 0, 0)
    s.command(f"data merge block {POS} {{Side5:2}}")
    s.sprint(40)
    checkpoint("restored", 0, 0, 28800 - 40 * 3)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("engine", "resources", "package", "ae2", "run-dir"):
        parser.add_argument("--" + arg, type=lambda p: Path(p).resolve(), required=True)
    parser.add_argument("--accept-eula", action="store_true")
    args = parser.parse_args()
    if not args.accept_eula or args.run_dir.exists():
        parser.error("Requires --accept-eula and a fresh --run-dir")
    receipt = provenance(args.engine, args.resources, args.package, NEW_PIN, NEW_PACKAGE, "0.3.4")
    archive_hash = digest(args.ae2)
    require(archive_hash in RELEASES, "Wrong AE2 release")
    project, version = RELEASES[archive_hash]
    with zipfile.ZipFile(args.ae2) as archive:
        metadata = tomllib.loads(archive.read("horizon-mod.toml").decode())
        require(metadata["id"] == project and metadata["version"] == version, "Wrong AE2 manifest")
        require(hashlib.sha512(archive.read("mod.wasm")).hexdigest() == metadata["wasm"]["sha512"],
                "AE2 module does not match manifest")
    s = Dedicated(args)
    folder = s.world / "horizon-mods"
    folder.mkdir()
    shutil.copyfile(args.ae2, folder / f"{project}.hmod")
    (s.world / "horizon-mods.txt").write_text(f"mod.{project}:true\n", encoding="ascii")
    receipt.update(ae2_sha256=archive_hash, ae2_project=project, ae2_version=version, checks={}, status="incomplete")
    try:
        try:
            exercise(s, receipt)
        finally:
            s.stop()
        receipt["status"] = "FE checks passed"
    finally:
        (s.root / "results.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
