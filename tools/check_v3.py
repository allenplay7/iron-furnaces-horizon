"""Check the new native adapter against an exact local Horizon source checkout."""
from pathlib import Path
import argparse
import os
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--test', action='store_true')
    parser.add_argument('--jei-source', type=Path, help='Compile the optional adapter with a local Hippeds JEI checkout.')
    args = parser.parse_args()
    # Share compiled dependencies, while isolating each adapter's source.
    # Removed modules must never be supplied by an earlier viewer checkout.
    parent = ROOT / '.build/migration-v3'
    parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='check-', dir=parent) as work:
        check(args, Path(work))


def check(args, dest):
    source = args.source.resolve()
    shutil.copytree(ROOT / 'native-v3/src', dest / 'src')
    manifest = (ROOT / 'native-v3/Cargo.toml').read_text()
    manifest = manifest.replace('.horizon/sdk/api', source.as_posix())
    if args.jei_source:
        # Reproduce the launcher's optional Cargo alias in the isolated test project.
        jei = dest / 'jei_hzn'
        shutil.copytree(args.jei_source.resolve() / 'src', jei / 'src')
        jei_manifest = (args.jei_source / 'Cargo.toml').read_text()
        (jei / 'Cargo.toml').write_text(jei_manifest.replace('.horizon/sdk/api', source.as_posix()))
        manifest = manifest.replace(
            '[dependencies]',
            '[dependencies]\njei_hzn = { package = "horizon-jei", path = "jei_hzn", optional = true }',
        )
    else:
        # Declare the feature for check-cfg without linking a JEI dependency.
        manifest += '\n[features]\njei_hzn = []\n'
    manifest += '\n[workspace]\n'
    (dest / 'Cargo.toml').write_text(manifest)
    # Seed resolution from the same dependency graph as Horizon's prebuilt SDK.
    # Cargo adds this standalone mod without floating the SDK's shared crates.
    shutil.copyfile(source / 'Cargo.lock', dest / 'Cargo.lock')
    env = dict(os.environ)
    if os.name == 'nt' and env.get('APPDATA'):
        launcher = Path(env['APPDATA']) / 'horizon-launcher'
        rust = launcher / 'rust/1.99.1-x86_64-pc-windows-gnu'
        if (rust / 'bin/cargo.exe').is_file():
            env['PATH'] = os.pathsep.join([str(rust / 'bin'), str(rust / 'mingw64/bin'), env['PATH']])
            env.setdefault('CARGO_HOME', str(launcher / 'cargo'))
    env['CARGO_TARGET_DIR'] = str(ROOT / '.build/migration-v3/api-check')
    env['CARGO_BUILD_JOBS'] = '1'
    cargo = shutil.which('cargo', path=env['PATH'])
    if not cargo:
        raise SystemExit('Install the Rust version pinned by Horizon, or its managed Windows toolchain.')
    command = [cargo, 'test' if args.test else 'check', '--manifest-path', str(dest / 'Cargo.toml')]
    if args.jei_source:
        command += ['--features', 'jei_hzn']
    subprocess.run(command, env=env, check=True)

if __name__ == '__main__':
    main()
