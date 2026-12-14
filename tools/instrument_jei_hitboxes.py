"""Add a read-only hitbox receipt to the disposable MIT JEI source.

No registration, recipe, input, rendering, menu or transfer logic is replaced.
Only the already-built targets are serialized for the GUI driver. The source
and output hashes let reviewers distinguish this fixture from released JEI.
"""
import hashlib
from pathlib import Path
import sys

root = Path(sys.argv[1])
evidence = Path(sys.argv[2])
path = root / "src/render.rs"
before = path.read_text()
anchor = "        if self.config_open {\n"
assert before.count(anchor) == 1
probe = r'''
        // Foundry CI observation only: expose already-rendered hitboxes.
        if !self.config_open {
            let mut receipt = String::new();
            for (rect, target) in &self.hits {
                let (kind, label) = match *target {
                    Target::Search => ("search", "search".to_owned()),
                    Target::Item(id) => {
                        let Some(entry) = catalog.entries.get(id as usize) else { continue };
                        ("item", entry.key.clone())
                    }
                    Target::Tab(index) => {
                        let Some((category, _)) = self.recipes.tabs.get(index) else { continue };
                        let label = match *category {
                            Category::Machine(i) => catalog.machines[i].id.clone(),
                            other => format!("{other:?}"),
                        };
                        ("tab", label)
                    }
                    Target::Transfer(index) => {
                        let Some(recipe) = catalog.index.recipes.get(index) else { continue };
                        ("transfer", recipe.id.clone())
                    }
                    _ => continue,
                };
                receipt.push_str(&format!("{}\t{}\t{}\t{}\t{}\t{}\n",
                    kind, label, rect[0], rect[1], rect[2], rect[3]));
            }
            if let Ok(path) = ConfigPath::new("foundry-ci-hits.txt") {
                let old = host.data_files().read(&path).ok();
                if old.as_deref() != Some(receipt.as_bytes()) {
                    let _ = host.data_files().write(&path, receipt.as_bytes());
                }
            }
        }

'''
after = before.replace(anchor, probe + anchor, 1)
assert after.replace(probe, "", 1) == before
path.write_text(after)
(evidence / "observer-source.sha256").write_text(
    hashlib.sha256(before.encode()).hexdigest() + "  render.rs (original)\n"
    + hashlib.sha256(after.encode()).hexdigest() + "  render.rs (observer)\n")
