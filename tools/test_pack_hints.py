"""Run rendered tooltip checks with JEI, AE2, Jade and Vast Ores loaded."""
import sys
from smoke import CASES, main, require
from test_ae2_processing_return import check_wasm_log
from test_combined_partners import HINTS, NOTICE_PAIR, PAGES, SWAPS, NAMES, REOPEN, TRIO15, GUIDE_TRIO, prepare, validate
from test_item_hints import hints, dynamic
from test_jei_handbook import guide


def checked(s, case):
    require(validate(s) in (HINTS, NOTICE_PAIR, PAGES, SWAPS, NAMES, REOPEN, TRIO15, GUIDE_TRIO), "Use a verified Foundry dev.11 through dev.15 trio")
    start = s.generation
    result = case(s)
    for index in range(start, s.generation + 1):
        log = (s.run / f"client-{index}.log").read_text(encoding="utf-8", errors="replace")
        check_wasm_log(log.splitlines(), expected=1)
    return result


if __name__ == "__main__":
    CASES.clear()
    CASES["hints"] = lambda s: checked(s, hints)
    CASES["dynamic"] = lambda s: checked(s, dynamic)
    CASES["sample"] = lambda s: checked(s, lambda session: hints(session, False))
    CASES["guide"] = lambda s: checked(s, lambda session: guide(session, allow_timing=True))
    if "--only" not in sys.argv:
        sys.argv.extend(["--only", "hints,dynamic"])
    main(prepare, partner=True)
