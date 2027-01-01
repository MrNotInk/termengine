"""Input parser: bytes in, typed events out. No terminal required."""

from termengine import MouseEvent, Parser, PasteEvent


def parse(data: bytes):
    return Parser().feed_bytes(data)


def test_arrow_key_and_printable_char():
    (up,) = parse(b"\x1b[A")
    assert up.matches("up") and up.char is None
    (q,) = parse(b"q")
    assert q.matches("q") and q.char == "q"


def test_control_key_uses_canonical_name():
    (event,) = parse(b"\x03")
    assert event.matches("ctrl-c")


def test_shift_f3_is_not_a_cursor_position_report():
    # CSI 1;2 R is shift+F3; a cursor-position report would be CSI row;col R
    (event,) = parse(b"\x1b[1;2R")
    assert event.matches("f3") and event.shift


def test_sgr_mouse_wheel_is_not_a_press():
    (event,) = parse(b"\x1b[<64;12;6M")
    assert isinstance(event, MouseEvent)
    assert event.is_wheel
    assert event.pos == (11, 5)


def test_sgr_mouse_press_then_release():
    press, release = parse(b"\x1b[<0;3;4M\x1b[<0;3;4m")
    assert (press.action, release.action) == ("press", "release")


def test_bracketed_paste_is_one_event():
    (event,) = parse(b"\x1b[200~hi\x1b[201~")
    assert isinstance(event, PasteEvent)
    assert event.text == "hi"


def test_split_utf8_is_reassembled_across_reads():
    parser = Parser()
    data = "中".encode()
    assert parser.feed_bytes(data[:1]) == []
    assert [e.char for e in parser.feed_bytes(data[1:])] == ["中"]
