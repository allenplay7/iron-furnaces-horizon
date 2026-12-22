"""Inspect the local upstream checkout and the disposable recipe adapter."""
import argparse
import json
from pathlib import Path
import tempfile
import tomllib

from check_native_build import digest
from smoke import require
from test_material_recipes import DATA, METALS, RECIPES, SOURCE, TAGS, read_materials, stage


def check(root):
    original = read_materials(root)
    before = {key: digest(root / DATA / key) for key in original}
    with tempfile.TemporaryDirectory() as temp:
        base = Path(temp)
        positive, negative = base / "provider", base / "control"
        material_ids = stage(root, positive)
        require(stage(root, negative, provider=False) == material_ids, "Changed control identities")
        require(len(set(material_ids.values())) == 9, "Expected nine different identities")

        def contents(folder):
            return {p.relative_to(folder): digest(p) for p in folder.rglob("*") if p.is_file()}

        first, second = contents(positive), contents(negative)
        manifest = Path("horizon-mod.toml")
        require(first.keys() == second.keys() and
                {key for key in first if first[key] != second[key]} == {manifest},
                "Only the provider manifest should change")
        a, b = (tomllib.loads((folder / manifest).read_text()) for folder in (positive, negative))
        require(a.pop("id") == "allthemodium" and b.pop("id") == "material_test"
                and b.pop("namespaces") == ["allthemodium"] and a == b,
                "Control must preserve the same item namespace under its own ID")
        for name in METALS:
            for tag in TAGS:
                path = f"c/tags/item/{tag}/{name}.json"
                require(json.loads((positive / "data" / path).read_bytes()) == original[path], path)
            for suffix in RECIPES:
                path = f"allthemodium/recipe/{name}{suffix}.json"
                converted = json.loads((positive / "data" / path).read_bytes())
                raw = original[path]
                require(converted.keys() == raw.keys(), path)
                for key, value in raw.items():
                    if key == "ingredient":
                        value = "#" + value["tag"]
                    elif key == "ingredients":
                        value = ["#" + v["tag"] for v in value]
                    elif key == "key":
                        value = {k: "#" + v["tag"] for k, v in value.items()}
                    require(converted[key] == value, (path, key))
        # Mutations in tag membership, crafting count and cooking time must
        # fail before any mod directory is created.
        for key, field, value in (
            ("c/tags/item/ingots/vibranium.json", "values", ["minecraft:iron_ingot"]),
            ("allthemodium/recipe/unobtainium_ingot_from_block.json", "result", {"count": 10}),
            ("allthemodium/recipe/allthemodium_ingot_from_raw_smelting.json", "cookingtime", 1),
        ):
            for path, obj in original.items():
                target = base / "mutated" / DATA / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(json.dumps({**obj, field: value} if path == key else obj))
            try:
                stage(base / "mutated", base / "invalid")
            except AssertionError as exc:
                require(str(exc) == "Wrong upstream material data", str(exc))
                require(not (base / "invalid").exists(), "Partial adapter")
            else:
                raise AssertionError("Unexpectedly accepted modified input " + key)
    require({key: digest(root / DATA / key) for key in original} == before, "Source files changed")
    print(f"Matched 18 material definitions at {SOURCE}. Identical content under both IDs. Rejected three mutations.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    check(parser.parse_args().source)
