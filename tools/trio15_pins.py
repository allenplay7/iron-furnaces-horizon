"""Pinned native inputs for the 26.4.1 three-mod build."""
PIN = "fe2aeab55844548807f4d4569ef6d4eae54906b1"
PACKAGE = "1cd33ac0a8872fd64c697471338d7bfb4dc73ba941e2218c0147332a5670ef4c"
VERSION = "0.3.5-dev.15"
TAG = "nightly-2026-12-23-fe2aeab"

NAMES = {"ironfurnaces_foundry": VERSION, "ae2_horizon": "0.8.6-preview.8+foundry.15",
         "jei_hzn": "0.10.12+foundry.15"}

ZIP_DIGESTS = {
    3: "619d42cf35881c5ab09719a8236434afabdd282dd685a5e7cac2c11c9cff0e53",
    5: "32b3177a173e6c0274d8231914a52670ee4bc3bbecf11be8a87108feef920d26",
    7: "ab2439471dbe62310a59fbb578f6cd5288f4961fdc45f82b8c678658d078e210",
}
EXPECTED = {
    "ironfurnaces_foundry": PACKAGE,
    "ae2_horizon": "78ccada9648c730c84394f4b744863ede3da55b94ae7da91b84b19f27e947924",
    "jei_hzn": "2149c361e5a87a49be2cb607881b746cdb1ded10b5ce26b65da2f72393f2c2f6",
}
SOURCES = {
    "ironfurnaces_foundry": (VERSION, "dd585670854436927a801ae9252e2c709e06e0e400d247faa3775d6ed9b38965"),
    "ae2_horizon": (NAMES["ae2_horizon"], "e0b1607e756d2c2bcf4cb969afb7fb87f585faa440461cd57b9defd82f5f1c73"),
    "jei_hzn": (NAMES["jei_hzn"], "6d86d004d2ba2a39fd1d1b2dab4f2da744b58818d2ba3222fa517fab5eae07c9"),
}

# Only JEI changes in the seven-mod guide correction.
GUIDE_VERSION = NAMES["jei_hzn"] + ".1"
GUIDE_PACK = "8dddc42c7b3a2c683d5517a22e5bf61dde86dcf93d6548a48167dfa7582c65d2"
GUIDE_JEI = "2b70a66cd8fa68cb8b7a37cf032bf00fa4147b71f246a2fc6cbf1bca0e2eb903"
GUIDE_TRIO = dict(SOURCES, jei_hzn=(GUIDE_VERSION,
                  "47e4f666e583e7eb7ed75ecf23e04143cb1cdd3503f453b62ddd11cb70553112"))
