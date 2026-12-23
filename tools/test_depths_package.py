"""Rebuild the seven-mod setup and verify its contents and input checks."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from package_depths import ARCHIVE, DEPTHS
from package_depths_pack import LINK, PROVIDER, build
from check_native_build import digest


def verify(base, provider):
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        first, other = tmp / "first.zip", tmp / "other.zip"
        build(base, provider, first)
        build(base, provider, other)
        assert first.read_bytes() == other.read_bytes()
        with ZipFile(first) as z, ZipFile(base) as old:
            assert z.testzip() is None and len(z.namelist()) == len(set(z.namelist())) == 10
            hashes = {k: sha256(z.read(k)).hexdigest() for k in z.namelist() if k != "SHA256SUMS.txt"}
            assert z.read("SHA256SUMS.txt").decode() == "".join(
                f"{v}  {k}\n" for k, v in sorted(hashes.items()))
            original = [k for k in old.namelist() if k.endswith(".hmod")]
            assert len(original) == 5 and all(z.read(k) == old.read(k) for k in original)
            assert hashes["horizon-mods/" + PROVIDER] == DEPTHS
            assert hashes["horizon-mods/" + ARCHIVE] == LINK
            assert "five mods" not in z.read("README.md").decode()
            with ZipFile(io.BytesIO(z.read("horizon-mods/" + ARCHIVE))) as addon:
                assert len(addon.namelist()) == 9
                for metal, tier, start, upgrade in (
                    ("stellarite", "allthemodium", "netherite", "#ironfurnaces:netherite_upgrade_crafting"),
                    ("infernium", "vibranium", "allthemodium", "#c:ingots/stellarite"),
                    ("voidium", "unobtainium", "vibranium", "#c:ingots/infernium")
                ):
                    for name, center in ((tier + "_furnace", "#c:furnaces/" + start),
                                         ("upgrade_" + tier, upgrade)):
                        recipe = json.loads(addon.read("data/foundry_depths/recipe/" + name + ".json"))
                        assert recipe["result"] == {"id": "ironfurnaces:" + name}
                        assert recipe["pattern"] == ["BIB", "IXI", "BIB"]
                        assert recipe["key"] == {"B": "#c:storage_blocks/" + metal,
                                                 "I": "#c:ingots/" + metal, "X": center}
                        assert {c["modid"] for c in recipe["neoforge:conditions"]} == {
                            "ironfurnaces_foundry", "vastdepths", "vastores"}
        for source, partner in ((other, provider), (base, other)):
            try:
                build(source, partner, tmp / "invalid.zip")
            except AssertionError:
                assert not (tmp / "invalid.zip").exists()
            else:
                raise AssertionError("Incorrect input accepted")
        try:
            build(base, provider, first)
        except FileExistsError:
            assert digest(first) == digest(other)
        else:
            raise AssertionError("Replaced an existing ZIP")
        print("Verified both builds, five preserved packages, six recipes and three refusals.")


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("base", type=Path)
    args.add_argument("provider", type=Path)
    config = args.parse_args()
    verify(config.base, config.provider)
