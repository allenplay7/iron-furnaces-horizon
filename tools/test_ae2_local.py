"""Run the AE2 timing or marked-input test in a fresh integrated client."""
import uuid

from package_ae2_timing import ARCHIVE_SHA, FOUNDRY_SOURCE, SOURCE_SHA, verify_pair
from smoke import CASES, main, require
from test_ae2_dispatch import compare_machines
from test_ae2_lots import lots
from test_dedicated import Dedicated, PIN
from test_hosted_client import provenance, sha256


class Integrated:
    """Adapt the dedicated fixture's chat and condition helpers to horizon-ctl."""
    slot = Dedicated.slot
    factory_fixture = Dedicated.factory_fixture

    def __init__(self, session):
        self.session = session
        self.start = session.start
        self.stop = session.stop
        self.sprint = session.sprint

    def command(self, text):
        return self.session.command(text).get("chat", [])

    def condition(self, expression):
        marker = "ae2_verify_" + uuid.uuid4().hex
        lines = self.command("execute " + expression + " run say " + marker)
        require(any(line.endswith(marker) for line in lines), (expression, lines))


def prepare(session):
    require(session.args.only in CASES, "Choose --only timing or --only lots for each fresh world")
    provenance(session.args.game, "client")
    verify_pair(session.args.partner.resolve(), session.args.game)
    session.args.startup_timeout = 360


def run(session, exercise):
    checks = []
    details = exercise(Integrated(session), checks.append)
    return dict(sdk=PIN, client_sha256=sha256(session.args.game), ae2_sha256=ARCHIVE_SHA,
                foundry_source_sha256=FOUNDRY_SOURCE, ae2_source_sha256=SOURCE_SHA,
                checks=checks, details=details)


if __name__ == "__main__":
    CASES.clear()
    CASES["timing"] = lambda s: run(s, lambda fixture, mark: compare_machines(fixture, mark, True))
    CASES["lots"] = lambda s: run(s, lots)
    main(prepare, partner=True)
