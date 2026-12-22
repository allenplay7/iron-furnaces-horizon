// SPDX-License-Identifier: MIT
// Foundry inventory guide for the local Foundry/JEI test build.
use crate::catalog::Catalog;
use crate::model::Rect;
use crate::ui::in_rect;
use mod_api::DrawContext;

type Page = (&'static str, &'static str, [(&'static str, &'static str); 3]);
const PAGES: &[Page] = &[
    // GENERATED_PAGES
];

#[derive(Default)]
pub(crate) struct Guide {
    pub page: Option<usize>,
    buttons: [Rect; 3],
}

impl Guide {
    pub fn open(&mut self, key: &str) -> bool {
        self.page = PAGES.iter().position(|page| page.0 == key);
        self.page.is_some()
    }

    pub fn turn(&mut self, delta: isize) {
        if let Some(i) = self.page {
            self.page = Some((i as isize + delta).rem_euclid(PAGES.len() as isize) as usize);
        }
    }

    pub fn click(&mut self, mouse: [f32; 2]) {
        match self.buttons.iter().position(|r| in_rect(mouse, *r)) {
            Some(0) => self.turn(-1),
            Some(1) => self.turn(1),
            Some(2) => self.page = None,
            _ => {}
        }
    }

    pub fn draw(&mut self, draw: &mut dyn DrawContext, catalog: &Catalog, mouse: [f32; 2]) {
        let Some(index) = self.page else { return };
        let (key, section, lines) = PAGES[index];
        let [sw, sh] = draw.size();
        let width = (sw - 12.0).min(292.0);
        let height = (sh - 10.0).min(208.0);
        let x = ((sw - width) * 0.5).floor();
        let y = ((sh - height) * 0.5).floor();
        let ink = 0xfff8_f4de;
        let brass = 0xffff_bb64;
        let muted = 0xffb6_c7cd;
        draw.fill([0.0, 0.0, sw, sh], 0xa008_0c10);
        draw.fill([x - 2.0, y - 2.0, width + 4.0, height + 4.0], 0xff0a_0f14);
        draw.fill([x, y, width, height], 0xff1b_262e);
        draw.fill([x, y, width, 2.0], brass);
        let page = format!("{:02} / {}", index + 1, PAGES.len());
        draw.text("FOUNDRY  /  ITEM GUIDE", [x + 10.0, y + 9.0], brass, false);
        draw.text(&page, [x + width - 10.0 - draw.text_width(&page), y + 9.0], muted, false);
        if let Some(entry) = catalog.by_key(key).and_then(|i| catalog.entries.get(i as usize)) {
            draw.fill([x + 10.0, y + 23.0, 27.0, 27.0], 0xff10_1920);
            let _ = draw.item_stack(&entry.stack, [x + 13.0, y + 26.0], 21.0);
            let mut title = entry.name.clone();
            if draw.text_width(&title) > width - 57.0 {
                while !title.is_empty() && draw.text_width(&title) > width - 69.0 {
                    title.pop();
                }
                title.push_str("...");
            }
            draw.text(&title, [x + 45.0, y + 26.0], ink, true);
            draw.text(section, [x + 45.0, y + 39.0], muted, false);
        } else {
            draw.text(key, [x + 10.0, y + 30.0], ink, false);
        }
        let stride = ((height - 84.0) / 3.0).floor();
        for (i, (label, text)) in lines.iter().enumerate() {
            let top = y + 57.0 + stride * i as f32;
            draw.fill([x + 9.0, top, width - 18.0, stride - 2.0], 0xff25_343e);
            draw.text(label, [x + 15.0, top + 4.0], brass, false);
            let mut row = String::new();
            let mut dy = top + 16.0;
            for word in text.split_whitespace() {
                if !row.is_empty() && draw.text_width(&format!("{row} {word}")) > width - 31.0 {
                    draw.text(&row, [x + 15.0, dy], ink, false);
                    dy += 10.0;
                    row.clear();
                }
                if !row.is_empty() { row.push(' '); }
                row.push_str(word);
            }
            draw.text(&row, [x + 15.0, dy], ink, false);
        }
        let bw = ((width - 26.0) / 3.0).floor();
        for (i, label) in ["< Previous", "Next >", "Close  Esc"].iter().enumerate() {
            let left = x + 9.0 + i as f32 * (bw + 4.0);
            let top = y + height - 23.0;
            let rect = [left, top, bw, 17.0];
            self.buttons[i] = rect;
            let over = in_rect(mouse, rect);
            draw.fill(rect, if over { brass } else { 0xff35_4854 });
            draw.text(label, [left + ((bw - draw.text_width(label)) * 0.5).floor(), top + 5.0],
                      if over { 0xff17_212b } else { ink }, false);
        }
    }
}
