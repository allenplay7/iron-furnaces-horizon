"""Check the base recipes and genuine Vast Ores silver in a five-mod instance."""
from smoke import CASES, main
from test_combined_partners import prepare
from test_crafting_table import exercise
from test_pack_hints import checked


if __name__ == "__main__":
    CASES.clear()
    CASES["crafting"] = lambda s: checked(s, exercise)
    CASES["silver"] = lambda s: checked(s, lambda game: exercise(game, optional=True, silver=True))
    main(prepare, partner=True)
