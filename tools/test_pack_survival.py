"""Run Foundry player and machine checks with both native partners, Jade and Vast Ores."""
from smoke import CASES, main
from test_combined_partners import prepare
from test_pack_hints import checked
from test_recipe_awards import award, automation_awards, factory_awards
from test_rendered_settings import controls
from test_survival_drops import survival_drops
from test_survival_upgrades import routes


if __name__ == "__main__":
    CASES.update(settings=controls, recipe_award=award, factory_awards=factory_awards,
                 automation_awards=automation_awards, survival_upgrade_routes=routes,
                 survival_drops=survival_drops)
    for name, case in CASES.items():
        CASES[name] = lambda session, fn=case: checked(session, fn)
    main(prepare, partner=True)
