"""Exercise player-supplied titles on the five-mod build."""
from smoke import CASES, main, require
from test_combined_partners import NAMES, REOPEN, prepare, validate
from test_furnace_names import names
from test_pack_hints import checked


def setup(s):
    require(validate(s) in (NAMES, REOPEN), "Expected pack 13 or 14")
    prepare(s)


if __name__ == "__main__":
    CASES.clear()
    CASES["names"] = lambda s: checked(s, names)
    main(setup, partner=True)
