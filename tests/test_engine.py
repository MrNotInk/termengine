"""Engine tests. Everything runs headless through ``Screen(quiet=True)``."""

import io
import random

from termengine import Buffer, Config, Layer, Screen, Style, render, widgets
from termengine.text import char_width, text_width


def headless(width: int = 20, height: int = 5, **config: object) -> Screen:
    return Screen(Config(width=width, height=height, quiet=True, **config))


def test_put_locate_move_remove_round_trip():
    s = headless()
    s.put(4, 2, "hello", fg="cyan", bold=True, id="greeting")
    s.draw()
    assert s.at(5, 2).id == "greeting"

    s.at(5, 2).move(10, 4)
    s.draw()
    assert s.at(5, 2) is None
    assert s.at(12, 4) is not None

    s.remove("greeting")
    s.draw()
    assert s.frame().strip() == ""


def test_put_style_forms_are_equivalent():
    forms = [
        lambda s: s.put(0, 0, "x", fg="red", bold=True),
        lambda s: s.put(0, 0, "x", "red", bold=True),
        lambda s: s.put(0, 0, "x", {"fg": "red", "bold": True}),
        lambda s: s.put(0, 0, "x", Style(fg="red", bold=True)),
    ]
    results = set()
    for make in forms:
        s = headless()
        make(s)
        s.draw()
        results.add(s.frame_ansi())
    assert len(results) == 1


def test_id_reuse_replaces_in_place():
    s = headless()
    s.put(2, 0, "hp 30", id="hp")
    s.put(2, 0, "hp 25", id="hp")
    s.draw()
    assert s.frame() == "  hp 25"
    assert len(s.objects()) == 1


def test_text_at_grows_to_the_whole_raw_word():
    s = headless()
    s.paint(3, 1, "world")
    match = s.text_at(5, 1)
    assert match is not None
    assert (match.x, match.y) == (3, 1)
    assert "world" in repr(match)


def test_wide_glyph_overwrite_never_leaves_half_a_character():
    assert char_width("中") == 2
    assert char_width("\u0301") == 0
    assert text_width("e\u0301中") == 3  # the combining mark adds no width
    s = headless(width=10, height=1)
    s.put(0, 0, "中文")
    s.draw()
    s.put(1, 0, "x")  # lands on the right half of 中
    s.draw()
    assert s.frame() == " x文"


def test_layers_composite_by_z_and_empty_cells_are_transparent():
    s = headless(width=8, height=1)
    s.paint(0, 0, "abcdefgh")
    hud = s.layer("hud", z=10)
    hud.put(2, 0, "XY")
    s.draw()
    assert s.frame() == "abXYefgh"
    hud.visible = False
    s.draw()
    assert s.frame() == "abcdefgh"


def test_base_is_a_layer_and_is_found_by_name():
    s = headless()
    assert isinstance(s.base, Layer)
    assert s.get_layer("base") is s.base


def test_erase_lets_the_layer_below_show_through():
    s = headless(width=6, height=1)
    s.paint(0, 0, "aaaaaa")
    s.paint(0, 0, "bbb", layer=s.layer("top", z=5))
    s.draw()
    assert s.frame() == "bbbaaa"
    s.erase(0, 0, 3, 1)  # base layer: covered by "top", so nothing visible changes
    s.draw()
    assert s.frame() == "bbbaaa"
    s.erase(0, 0, 3, 1, layer="top")  # now the base shows through again
    s.draw()
    assert s.frame() == "   aaa"


def test_a_single_moving_label_costs_a_few_bytes():
    out = io.StringIO()
    s = Screen(Config(width=200, height=60, quiet=False, output=out, stats=True,
                      alt_screen=False, hide_cursor=False, sync_output=False))
    s.put(2, 2, "label", id="m")
    s.draw(force=True)
    s.at(2, 2).move(3, 2)
    changed = s.draw()
    assert changed > 0
    assert s.stats.last_bytes < 60


def test_front_buffer_always_equals_a_full_repaint():
    """The invariant the diff renderer relies on.

    After every draw, the front buffer (what the terminal shows) must equal a
    from-scratch composite of the layers. Diffing may only change *how many
    bytes* are written, never *what ends up on screen*.
    """
    rng = random.Random(1234)
    s = headless(width=30, height=8)
    for step in range(300):
        x, y = rng.randrange(30), rng.randrange(8)
        action = rng.randrange(6)
        if action == 0:
            s.put(x, y, rng.choice(["abc", "中文", "hello world", "x"]), id=f"o{rng.randrange(5)}")
        elif action == 1:
            s.paint(x, y, rng.choice(["..", "中", "wide text"]))
        elif action == 2:
            s.erase(x, y, rng.randrange(1, 6), rng.randrange(1, 3))
        elif action == 3:
            s.remove(f"o{rng.randrange(5)}")
        elif action == 4:
            s.paint(x, y, "LL", layer=s.layer(f"l{rng.randrange(3)}", z=rng.randrange(4)))
        else:
            obj = s.at(x, y)
            if obj is not None:
                obj.move(x, y)
        s.draw()

        fresh = Buffer(30, 8)
        s._composite_into(fresh)
        assert s._front == fresh, f"front buffer diverged at step {step}"


def test_widgets_accept_a_screen_and_return_the_inner_rect():
    s = headless(width=40, height=10)
    inner = widgets.panel(s, 0, 0, 20, 5, title="cpu", fg="blue")
    assert inner == (1, 1, 18, 3)
    s.draw()
    assert "cpu" in s.frame()


def test_unicode_false_falls_back_to_ascii_boxes():
    s = headless(width=10, height=3, unicode=False)
    s.rect(0, 0, 5, 3)
    s.hline(0, 2, 4)
    s.draw()
    assert s.frame().splitlines() == ["+---+", "|   |", "----+"]


def test_unicode_true_keeps_rounded_boxes():
    s = headless(width=10, height=3)
    s.rect(0, 0, 5, 3)
    s.draw()
    assert s.frame().splitlines()[0] == "╭───╮"


def test_config_dict_round_trip_and_json_safe_view():
    c = Config(width=120, height=40, cursor_shape="bar", batch_writes=0)
    again = Config.from_dict(c.to_dict())
    assert (again.width, again.height, again.cursor_shape) == (120, 40, "bar")
    assert isinstance(c.to_json(), dict)


def test_render_helper_returns_an_ansi_frame():
    out = render(24, 3, lambda s: s.put(1, 1, "one shot", fg="yellow"))
    assert "one shot" in out


def test_bordered_table_keeps_its_last_row_inside_the_border():
    s = headless(width=30, height=9)
    drawn = widgets.table(s, 0, 0, ["svc", "ms"], [["api", "12"], ["db", "3"]],
                          align=["left", "right"], border=True)
    s.draw()
    assert drawn == (12, 6)
    assert s.frame().splitlines() == [
        "╭──────────╮",
        "│ svc   ms │",
        "├──────────┤",
        "│ api   12 │",
        "│ db     3 │",
        "╰──────────╯",
    ]


def test_table_without_headers_still_draws_its_rows():
    s = headless(width=30, height=9)
    drawn = widgets.table(s, 0, 0, [], [["x", "y"], ["zz", "w"]], border=True)
    s.draw()
    assert drawn == (10, 4)
    assert s.frame().splitlines()[1:3] == ["│ x    y │", "│ zz   w │"]


def test_unicode_false_applies_to_layers_too():
    s = headless(width=10, height=3, unicode=False)
    hud = s.layer("hud", z=2)
    hud.hline(0, 0, 4)
    hud.vline(9, 0, 3)
    s.draw()
    assert s.frame().splitlines() == ["----     |", "         |", "         |"]
