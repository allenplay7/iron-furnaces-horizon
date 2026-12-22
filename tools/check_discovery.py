"""Run the isolated Horizon registration codec check with a prepared local SDK."""
import argparse
import json
import shutil
import subprocess
from pathlib import Path

PIN = "c666da0ce8ba97d5542e9d321d40f9df10455e29"


def run(sdk, dest):
    build = json.loads((sdk / "sdk.json").read_text(encoding="utf-8"))["build"]
    if build["commit"] != PIN:
        raise ValueError(f"Use the signed {PIN} SDK for this historical reproduction")
    api = sdk / "api"
    deps = []
    for package in ("horizon-mod-api", "horizon-mod-vocab"):
        folder = api / "crates" / package
        if not (folder / "Cargo.toml").is_file():
            raise FileNotFoundError(folder)
        feature = ', features = ["wasm-guest"]' if package == "horizon-mod-api" else ""
        deps.append(f"{package} = {{ path = {json.dumps(folder.as_posix(), ensure_ascii=False)}{feature} }}")
    dest.mkdir(parents=True, exist_ok=False)
    (dest / "src").mkdir()
    shutil.copyfile(Path(__file__).with_name("check_discovery.rs"), dest / "src/main.rs")
    shutil.copyfile(api / "Cargo.lock", dest / "Cargo.lock")
    (dest / "Cargo.toml").write_text(
        '[package]\nname = "check-discovery"\nversion = "0.1.0"\nedition = "2024"\n'
        '[dependencies]\n' + "\n".join(deps) +
        '\n[profile.dev]\ndebug = 0\nincremental = false\n', encoding="utf-8", newline="\n")
    subprocess.run(["cargo", "build", "--offline", "-j", "2"], cwd=dest, check=True)
    result = subprocess.run(["cargo", "run", "--quiet", "--locked", "--offline"],
                            cwd=dest, text=True, stdout=subprocess.PIPE, check=False)
    print(result.stdout, end="")
    lines = result.stdout.splitlines()
    expected = [
        f'{kind}: provider=12 discovery=0 error=Some(Invalid("unknown handler type")) read=Err(Eof)'
        for kind in ("item", "energy")
    ] + ["dispatch horizon:items variant=0 discovery=Err(Eof)",
         "dispatch horizon:energy variant=1 discovery=Err(Eof)"]
    failure = result.returncode == 1 and lines == expected
    passed = result.returncode == 0 and len(lines) == 4 and all('Ok("id")' in line for line in lines)
    status = "missing_discovery_handler" if failure else ("passed" if passed else "inconclusive")
    report = dict(sdk=build["commit"], status=status, output=lines, process_exit=result.returncode,
                  scope="Native test transport with the SDK wasm-guest feature. No mods loaded.")
    (dest / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(status)
    return 0 if passed else (1 if failure else 2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdk", type=Path, help="prepared .horizon/sdk folder")
    parser.add_argument("destination", type=Path, help="new folder for the diagnostic crate")
    args = parser.parse_args()
    raise SystemExit(run(args.sdk.resolve(strict=True), args.destination.resolve()))
