"""Pair the existing AE2 implementation with Foundry dev.14."""
import package_ae2_names as previous
from package_ae2_swaps import retarget

VERSION = "0.8.6-preview.8+foundry.14"
ARCHIVE = "7a94bc1a8034c087d543f23fbb69c36857950e8efa223d47a665639c329194d5"
SOURCE = "d6cb7247d9d248000fa8cb43ab5cc0942523e4b0d5cdb56933c4e1c813f04ab9"


def build(source, dest):
    retarget(source, dest, previous, VERSION, ARCHIVE, SOURCE, b"0.3.5-dev.13", b"0.3.5-dev.14",
             b"Local preview 14. Pin Foundry dev.14 for furnace menu reopening. No AE2 code changes.")
