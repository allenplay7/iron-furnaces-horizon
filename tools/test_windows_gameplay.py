"""Use the installed native content directly, with no --dev-mod overlay."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from check_native_build import digest
from check_windows_pack import check, DEPTHS_PACK, PACKAGE
from smoke import CASES, main, require
from test_combined_partners import combined, REOPEN, TRIO15, prepare, validate
from trio15_pins import ZIP_DIGESTS, GUIDE_PACK, GUIDE_TRIO
from test_pack_hints import checked
from test_furnace_wall import wall
from test_inventory_sync import repeated_extraction
from test_recipe_awards import award, factory_awards, automation_awards


DEPTHS_CASES = ("depths", "mining", "terrain")


def isolated_power(s, case):
    s.call("close")
    s.command("tick freeze")
    s.call("fill", -4, 200, -4, 23, 204, 15, "minecraft:air")
    return case(s)


def setup(s):
    if any(name.startswith("wall_") for name in s.args.only.split(",")):
        require("," not in s.args.only, "Use a fresh run for each wall")
    separate = (*DEPTHS_CASES, "seasonal", "rainbow_coal", "combined", "guide", "survival_drops")
    if any(name in separate for name in s.args.only.split(",")):
        require(s.args.only in separate, "Use a fresh run for each partner case")
    archive = s.args.installed_pack
    require(digest(archive) in (PACKAGE, DEPTHS_PACK, ZIP_DIGESTS[5], ZIP_DIGESTS[7], GUIDE_PACK),
            "Expected a verified five- or seven-mod pack 14 or 15 ZIP")
    receipt = check(s.args.game.parent, archive)
    require(s.args.game.name == "horizon-client.exe" and validate(s) in (REOPEN, TRIO15, GUIDE_TRIO),
            "Use the matching installed client")
    if s.args.only in DEPTHS_CASES:
        require(receipt["pack_sha256"] in (DEPTHS_PACK, ZIP_DIGESTS[7], GUIDE_PACK), "Use the seven-mod pack")
    prepare(s)
    if receipt["pack_sha256"] in (DEPTHS_PACK, ZIP_DIGESTS[7], GUIDE_PACK):
        from hosted_depths import install
        from package_depths import ARCHIVE
        from package_depths_pack import PROVIDER
        with TemporaryDirectory(dir=s.run) as scratch, ZipFile(archive) as z:
            for name in (ARCHIVE, PROVIDER):
                z.extract("horizon-mods/" + name, scratch)
            receipt["extra_packages"] = install(Path(scratch) / "horizon-mods", s.game_dir)
            if s.args.only in DEPTHS_CASES:
                from package_depths import definitions
                s.recipes = definitions(Path(scratch) / "horizon-mods" / PROVIDER)
                s.receipt = receipt["extra_packages"]
    s.results["installed"] = {"status": "passed", "detail": receipt}


if __name__ == "__main__":
    CASES.update(stock=lambda s: repeated_extraction(s, True),
                 foundry=lambda s: repeated_extraction(s, False))
    CASES.update(recipe_award=award, factory_awards=factory_awards, automation_awards=automation_awards)
    # Each wall needs a separate world and owns the same two screenshot names.
    # Keep the normal default suite unchanged and require a single wall mode.
    if not any(a == "--only" or a.startswith("--only=") for a in sys.argv[1:]):
        sys.argv.extend(["--only", ",".join(CASES)])
    from test_depths import exercise, mining
    from test_depths_terrain import veins
    from test_jei_handbook import guide
    CASES.update(depths=exercise, mining=mining, terrain=veins, combined=combined,
                 guide=lambda s: guide(s, allow_timing=True))
    from test_crafting_table import exercise as craft
    from test_rendered_settings import controls
    from test_survival_drops import survival_drops
    from test_survival_upgrades import routes
    CASES.update(crafting=craft, silver_crafting=lambda s: craft(s, optional=True, silver=True),
                 settings=controls, survival_drops=survival_drops, survival_upgrade_routes=routes)
    from test_skin_fuel import seasonal, rainbow_coal
    CASES.update(seasonal=seasonal, rainbow_coal=rainbow_coal)
    from test_power import CASES as power_cases, PowerSession
    for name, power_case in power_cases.items():
        CASES["power_" + name] = lambda s, case=power_case: isolated_power(s, case)
    for recipe in ("smelting", "smoking", "blasting"):
        CASES["wall_" + recipe] = lambda s, recipe=recipe: wall(s, mode=recipe, straight=True)
    for key, test in list(CASES.items()):
        CASES[key] = lambda s, test=test: checked(s, test)
    main(setup, partner=True, installed=True, session_class=PowerSession)
