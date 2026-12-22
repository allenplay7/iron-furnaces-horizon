"""Create a one-time Foundry server build for copies of verified 0.3.2 saves."""
import argparse
import hashlib
from pathlib import Path
import zipfile

FOUNDRY = "32ce06a0108184e4ea88db43c037f71ca66fe23e33a19aa3da93847caf4581ce"
BRIDGE_VERSION = "0.3.5-dev.5+legacy.032"
HOOK = b"""    // Explicit migration build only. Retain Horizon's missing-mod gate
    // for other mod IDs, unknown releases, extra mismatches and clients.
    fn mod_mismatch(&self, side: HostSide, event: &mut ModMismatchEvent<'_>) {
        if !matches!(side, HostSide::Server(_)) || event.mismatches.len() != 1 {
            return;
        }
        let saved = &event.mismatches[0];
        if saved.mod_id == "ironfurnaces"
            && saved.saved_version == "0.3.2"
            && saved.current_version.is_none()
        {
            event.resolved.push("ironfurnaces".to_owned().into());
        }
    }

"""


def stage(original, folder):
    if hashlib.sha256(original.read_bytes()).hexdigest() != FOUNDRY:
        raise ValueError("Expected Foundry dev.5")
    folder.mkdir(parents=True, exist_ok=False)
    package = folder / "legacy-bridge.hmod"
    with zipfile.ZipFile(original) as source, zipfile.ZipFile(package, "x") as target:
        for name in sorted(source.namelist()):
            data = source.read(name)
            if name == "horizon-mod.toml":
                data = data.replace(b'0.3.5-dev.5', BRIDGE_VERSION.encode(), 1)
                data = data.replace(b'Iron Furnaces: Foundry Edition', b'Foundry 0.3.2 migration only')
            elif name == "src/lib.rs":
                anchor = b"impl Hooks for IronFurnaces {\n"
                if data.count(anchor) != 1:
                    raise ValueError("Unexpected hooks implementation")
                data = data.replace(anchor, anchor + HOOK)
            elif name == "NOTICE-MODIFICATIONS.md":
                data += b"\nOne-time legacy migration build. Adds a server-only migration hook for ironfurnaces 0.3.2.\n"
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            target.writestr(info, data)
    with zipfile.ZipFile(package) as archive:
        archive.extractall(folder / "source")
    print(hashlib.sha256(package.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    stage(args.original, args.destination)
