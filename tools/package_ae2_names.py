"""Pin the existing storage implementation to Foundry dev.13."""
import package_ae2_swaps as previous

VERSION = "0.8.6-preview.8+foundry.13"
ARCHIVE = "b5dc61a946bbcf927df57aa83522bbd4ad831bc3a089bcd0562993e498cd812b"
SOURCE = "4bd0f4b194d77432ac6ffa8f47040e0218e4ee1f9c00bbf1ee2d57f72db744bf"


def build(source, dest):
    previous.retarget(source, dest, previous, VERSION, ARCHIVE, SOURCE, b"0.3.5-dev.12", b"0.3.5-dev.13",
                      b"Local preview 13. Pin Foundry dev.13 for named furnaces. No AE2 code changes.")
