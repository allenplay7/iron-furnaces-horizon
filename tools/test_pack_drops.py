"""Use a fresh five-mod world so earlier machines and loose items cannot affect drops."""
from smoke import CASES, main
from test_combined_partners import prepare
from test_pack_hints import checked
from test_survival_drops import survival_drops


if __name__ == "__main__":
    CASES.clear()
    CASES["survival_drops"] = lambda session: checked(session, survival_drops)
    main(prepare, partner=True)
