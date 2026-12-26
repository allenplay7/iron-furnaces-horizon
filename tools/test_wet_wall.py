"""Render the wall with all three Crystal Furnace skins waterlogged."""
from smoke import CASES, main
from test_furnace_wall import wall


if __name__ == "__main__":
    CASES.clear()
    CASES["wet_wall"] = lambda s: wall(s, wet=True)
    main()
