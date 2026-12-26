"""Run the augment replacement cases with the pinned pack 12, 13 or 14 native trio."""
from smoke import CASES, main, require
from test_augment_replacement import crouch, exercise
from test_combined_partners import SWAPS, NAMES, REOPEN, prepare, validate
from test_pack_hints import checked


def setup(s):
    require(validate(s) in (SWAPS, NAMES, REOPEN), "Use the three native packages from pack 12, 13 or 14")
    prepare(s)


if __name__ == "__main__":
    CASES.clear()
    CASES["crouch"] = lambda s: checked(s, crouch)
    for mode in ("survival", "creative"):
        CASES[mode] = lambda s, mode=mode: checked(s, lambda game: exercise(game, mode))
    main(setup, partner=True)
