// Compiled with selected functions from the verified archive by test_page_layout.py.
// No game assets or graphics driver are needed for this geometry test.
type Rect = [f32; 4];
#[derive(Clone, Copy)]
struct Region;
#[derive(Clone, Copy)]
enum Target {
    Panel,
    Page(Region, i32),
}
struct Catalog;
struct Background;
struct Stack;
impl Stack {
    fn one(_: u32) -> Self { Self }
}
impl Grid {
    fn draw_background(&self, _: &mut dyn DrawContext, _: Region, _: Background) {}
}
fn draw_item(_: &mut dyn DrawContext, _: [f32; 2], _: &Catalog, _: Rect, _: Stack, _: &mut Vec<(Rect, Target)>) {}
trait DrawContext {
    fn fill(&mut self, _: Rect, _: u32) {}
    fn text_width(&self, label: &str) -> f32 { label.len() as f32 * 6.0 }
    fn text(&mut self, label: &str, pos: [f32; 2], color: u32, shadow: bool);
    fn sprite(&mut self, rect: Rect);
}
#[derive(Default)]
struct Trace {
    labels: Vec<(String, f32)>,
    buttons: Vec<Rect>,
}
impl DrawContext for Trace {
    fn text(&mut self, label: &str, pos: [f32; 2], color: u32, shadow: bool) {
        assert!(shadow && color == WHITE);
        self.labels.push((label.into(), pos[0]));
    }
    fn sprite(&mut self, rect: Rect) { self.buttons.push(rect); }
}
fn panel_sprite(draw: &mut dyn DrawContext, _: &str, rect: Rect) { draw.sprite(rect); }
fn icon(_: &mut dyn DrawContext, _: &str, size: [f32; 2], rect: Rect) -> bool {
    assert!(size[0] <= rect[2] && size[1] <= rect[3]);
    true
}

fn sample(cols: usize, current: usize, pages: usize) -> Option<String> {
    let width = cols as f32 * 18.0;
    let grid = Grid::new([2., 7., width + 12., 98.], true, &[]).unwrap();
    assert_eq!(grid.cells.len(), 4 * cols);
    let mut trace = Trace::default();
    let mut hits = vec![];
    let items = vec![0; grid.cells.len() * pages];
    grid.draw(&mut trace, [0., 0.], &Catalog, &items, current - 1, Region, Background, &mut hits);
    let x = grid.area[0];
    let delta = |dx, dy| match hit(&hits, [x + dx, grid.area[1] + dy]) {
        Some(Target::Page(_, change)) => change,
        _ => 0,
    };
    if cols == 1 {
        assert!(trace.labels.is_empty() && trace.buttons.is_empty() && hits.len() == 1);
        return None;
    }
    let bw = if cols <= 3 { 10. } else { 18. };
    assert_eq!(trace.buttons, [[x, 8., bw, 18.], [x + width - bw, 8., bw, 18.]]);
    for dx in -1..=width as i32 {
        let dx = dx as f32;
        let expected = if (0.0..bw).contains(&dx) { -1 }
            else if (width-bw..width).contains(&dx) { 1 } else { 0 };
        assert_eq!(delta(dx, 0.), 0);
        assert_eq!(delta(dx, 1.), expected);
        assert_eq!(delta(dx, 18.), expected);
        assert_eq!(delta(dx, 19.), 0);
    }
    assert!(trace.labels.len() <= 1);
    trace.labels.first().map(|(label,left)| {
        assert!(*left >= x + bw && *left + trace.text_width(label) + 1. <= x + width - bw);
        label.clone()
    })
}

#[test]
fn no_row_in_one_column() {
    assert_eq!(sample(1, 2, 79), None);
}
#[test]
fn two_columns_preserve_space_for_both_arrows() {
    assert_eq!(sample(2, 79, 119).as_deref(), Some("79"));
    assert_eq!(sample(2, 119, 119), None);
}
#[test]
fn three_columns_fit_every_page_of_the_test_list() {
    for page in 1..=79 {
        assert_eq!(sample(3, page, 79), Some(format!("{page}/79")));
    }
}
#[test]
fn button_edges_and_label_bounds_hold_across_grid_sizes() {
    for cols in 2..=9 {
        for pages in [1, 9, 10, 99, 100, 999, 1000] {
            for page in [1, pages] { sample(cols, page, pages); }
        }
    }
    assert_eq!(sample(9, 1000, 1000).as_deref(), Some("1000/1000"));
}
