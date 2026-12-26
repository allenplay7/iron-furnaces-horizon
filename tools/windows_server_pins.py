"""Default Windows profile for the standalone dev.15 server and pack 15.1."""
from trio15_pins import PACKAGE, PIN, TAG, VERSION

# Hash the unmodified runtime files in the verified Windows server SDK.
# The launcher renames bin/horizon-client.exe when exporting a server.
RUNTIME_INDEX = "46c3eb649e3f94116906fca66009305a030b4464ebe44128c507d334ba72a859"
