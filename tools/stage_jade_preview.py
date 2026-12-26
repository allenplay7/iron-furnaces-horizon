"""Stage a private test adaptation of Pierddev's Jade for Horizon 0.1.3.

Original project and adaptation use CC-BY-NC-SA-4.0. Retain all notices.
Changes for Foundry testing: retarget the SDK, recognize CookTotal and
optionally report progress for up to six simultaneously active factory lanes.
Rebuild with cargo horizon-mod build --wasm before running the fixture.
"""
import argparse
import hashlib
from pathlib import Path
import zipfile


def stage(package, dest):
    if hashlib.sha256(package.read_bytes()).hexdigest() != "5f845a73d672479d703c5b042b153403b8f97bff01c5afa103ad25c4db508fe0":
        raise ValueError("Expected the pinned registry file for Jade for Horizon 0.1.3")
    dest.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(package) as archive:
        for name in archive.namelist():
            archive.extract(name, dest)
    for file, before, after in (
        ("Cargo.toml", b"7ec3f5b46c2cd06bff377e8080bffef3e7edff19", b"c666da0ce8ba97d5542e9d321d40f9df10455e29"),
        ("src/server.rs", b'int(&data, "CookTimeTotal")',
         b'int(&data, "CookTimeTotal").or_else(|| int(&data, "CookTotal"))'),
    ):
        path = dest / file
        data = path.read_bytes()
        if data.count(before) != 1:
            raise ValueError(f"Unexpected contents of {file}")
        path.write_bytes(data.replace(before, after))


def add_factory_overlay(dest):
    """Use a separate payload ID because the block reply has an additional field."""
    def edit(file, before, after):
        path = dest / file
        data = path.read_text(encoding="utf-8")
        if data.count(before) != 1:
            raise ValueError(f"Unexpected contents of {file}")
        path.write_text(data.replace(before, after), encoding="utf-8", newline="\n")

    for file in ("horizon-mod.toml", "Cargo.toml", "Cargo.lock"):
        edit(file, 'version = "0.1.3"', 'version = "0.1.3+foundry.6"')
    for key in ("peek_block", "block_info"):
        edit("src/lib.rs", f'"jade_horizon:{key}"', f'"jade_horizon:{key}_foundry6"')
    edit("src/payloads.rs", "    pub cooking: Option<f32>,",
         "    pub cooking: Option<f32>,\n    pub foundry_lanes: Vec<f32>,")
    edit("src/server.rs", "        cooking,\n        brewing,", """        cooking,
        foundry_lanes: if locked {
            Vec::new()
        } else {
            (0..6).filter_map(|slot| {
                let paid = int(&data, &format!("LaneProgress{slot}"))?;
                let total = int(&data, &format!("LaneTotal{slot}"))?;
                (paid > 0 && total > 0).then(|| paid.min(total) as f32 / total as f32)
            }).collect()
        },
        brewing,""")
    edit("src/client.rs", "            if let Some(f) = info.cooking {", """            if namespace == "ironfurnaces" && !info.foundry_lanes.is_empty() {
                let values = info.foundry_lanes.iter().copied().map(percent).collect::<Vec<_>>();
                push("jade_horizon.foundry_lanes", &[&values.join(" / ")], Role::Info);
            } else if let Some(f) = info.cooking {""")
    for locale, label in (("en_us", "Active lanes"), ("fr_fr", "Voies actives")):
        edit(f"assets/jade_horizon/lang/{locale}.json", '"jade_horizon.cooking":',
             f'"jade_horizon.foundry_lanes": "{label}: %s",\n  "jade_horizon.cooking":')
    with (dest / "NOTICE").open("a", encoding="utf-8", newline="\n") as notice:
        notice.write("\nLocal Foundry test adaptation of Pierddev's Jade 0.1.3, CC-BY-NC-SA-4.0.\n"
                     "Retargeted to c666da0. Added CookTotal and factory lane progress,\n"
                     "distinct block payload IDs and English and French labels.\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--factory", action="store_true",
                        help="Use the paired Foundry factory overlay on both client and server")
    args = parser.parse_args()
    stage(args.package, args.destination)
    if args.factory:
        add_factory_overlay(args.destination)
