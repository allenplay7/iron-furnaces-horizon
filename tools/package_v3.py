"""Package the unified native mod for Horizon's prebuilt-game API (Python 3.11+)."""
from pathlib import Path
import hashlib
import json
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def runtime_cargo_manifest(path):
    """Keep test-only SDK features out of shipped native-build inputs."""
    source = path.read_bytes()
    # The source manifest deliberately keeps the documented testing feature.
    # Launcher 0.2.110's project_refusal checks dev-dependencies as well.
    # Remove only the known test-only table, never a runtime dependency.
    marker = b'[dev-dependencies]'
    if source.count(marker) != 1:
        raise ValueError('Expected exactly one test-only dependency table')
    runtime, _ = source.split(marker)
    parsed = tomllib.loads(source.decode('utf-8'))
    if parsed.get('dev-dependencies') != {
        'horizon-mod-api': {
            'path': '.horizon/sdk/api/crates/horizon-mod-api',
            'features': ['testing'],
        },
    }:
        raise ValueError('Review changed development dependencies before packaging')
    expected = dict(parsed)
    del expected['dev-dependencies']
    if tomllib.loads(runtime.decode('utf-8')) != expected:
        raise ValueError('Packaging would remove more than the test-only dependency')
    return runtime


def package(*, workspace=None):
    """Read the checkout and keep all generated files in the selected workspace."""
    if workspace is None:
        workspace = ROOT
    elif any(workspace.iterdir()):
        raise FileExistsError("An isolated build requires an empty workspace")
    native = ROOT / 'native-v3'
    content = ROOT / 'content/ironfurnaces'
    manifest = tomllib.loads((native / 'horizon-mod.toml').read_text())
    if (manifest['id'] != 'ironfurnaces_foundry'
            or 'ironfurnaces' not in manifest.get('namespaces', [])
            or manifest.get('incompatible', {}).get('ironfurnaces', {}).get('version') != '*'):
        raise ValueError('Foundry needs its own ID, the saved content namespace and a port conflict')
    entries = {}
    for folder in ('assets', 'data'):
        for path in (content / folder).rglob('*'):
            if path.is_file():
                entries[path.relative_to(content).as_posix()] = path.read_bytes()
    for path in (native / 'src').rglob('*.rs'):
        entries[path.relative_to(native).as_posix()] = path.read_bytes()
    entries['Cargo.toml'] = runtime_cargo_manifest(native / 'Cargo.toml')
    for name in ('Cargo.lock', 'horizon-mod.toml'):
        entries[name] = (native / name).read_bytes()
    for name in ('LICENSE', 'NOTICE'):
        entries[name] = (ROOT / name).read_bytes()
    # Native archives accept root README/LICENSE/NOTICE prefixes, not arbitrary
    # Markdown filenames. Preserve the complete modification notice under one.
    entries['NOTICE-MODIFICATIONS.md'] = (ROOT / 'MODIFICATIONS.md').read_bytes()
    stage = workspace / '.build/migration-v3/mod'
    stage.mkdir(parents=True, exist_ok=True)
    # Only our generated stage may be replaced; never touch a user's installed mod.
    for path in stage.rglob('*'):
        if path.is_file() and path.relative_to(stage).as_posix() not in entries:
            path.unlink()
    for name, data in entries.items():
        path = stage / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    out = workspace / 'dist' / f'{manifest["id"]}-{manifest["version"]}.hmod'
    out.parent.mkdir(exist_ok=True)
    # Stored entries avoid different zlib versions emitting different deflate
    # streams on Windows/Linux. The small source package stays reproducible.
    with zipfile.ZipFile(out, 'w', compression=zipfile.ZIP_STORED) as archive:
        for name, data in sorted(entries.items()):
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.create_system = 3  # Stable Unix metadata on every build platform.
            info.compress_type = zipfile.ZIP_STORED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    out.with_suffix('.hmod.sha256').write_text(f'{digest}  {out.name}\n', encoding='utf-8', newline='\n')
    print(json.dumps({'package': str(out), 'sha256': digest, 'files': len(entries), 'stage': str(stage)}, indent=2))
    return out


if __name__ == '__main__':
    package()
