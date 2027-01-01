# Changelog

All notable changes to `termengine` are documented here.
This project adheres to [Semantic Versioning](https://semver.org/).

## Unreleased

### Fixed
- **The built package contained no code.** `pyproject.toml` asked setuptools to
  find `termengine*` and `tred*` packages, which cannot be discovered in a flat
  checkout, so `pip install .` produced a wheel with only the licence and
  metadata. The package is now mapped explicitly onto the repository root, and
  the wheel contains every module (verified by building and inspecting it).
- `Screen.hline()`, `Screen.vline()` and the same methods on `Layer` drew `─`
  and `│` even with `Config(unicode=False)`, and `Layer.rect()` ignored the
  setting too. Default glyphs now follow `config.unicode` everywhere.
- `widgets.clock_face()` was documented as "centred"; it places its text at
  `(x, y)`, and the docstring now says so.
- `Buffer.ansi()` — and therefore `Screen.frame_ansi()` and `screenshot()` —
  skipped untouched cells instead of emitting them as spaces, so coloured
  output placed text in different columns than `frame()` and `row_text()` did.
- `rstrip=True` in `Buffer.ansi()` drops trailing blank *cells* before the
  escapes are built, instead of stripping the finished string, where those
  spaces were already wrapped in colour codes.
- The input parser no longer reads `shift+f3` (`CSI 1;2 R`) as a cursor
  position report.
- Mouse decoding splits the action from the button: bit 64 is checked first, so
  wheel events are never reported as presses; bit 32 means drag (or motion when
  no button is held); the `M`/`m` final byte means press/release.

### Added
- `tests/`: 25 headless tests for the engine and the input parser, including
  the invariant that the front buffer always equals a full repaint
  (`tests/test_engine.py::test_front_buffer_always_equals_a_full_repaint`).
- `Screen.paint_runs()` and `Layer.paint_runs()`: a line of mixed-colour text in
  one call, without an object handle.
- `ansi.clipboard()` / `ansi.query_clipboard()` (OSC 52), plus
  `Screen.copy_to_clipboard()` and `Screen.send()` for raw escape output.
- `HOW_IT_WORKS.html`: a self-contained guide to the engine, with the module map,
  render pipeline, colour handling and configuration, and frames captured from
  the library while the page was generated.

### Changed
- Renamed the project from `termrender` to **`termengine`**. The import path,
  distribution name, package data, docstrings, documentation and project URLs
  all follow the new name; the public API is unchanged, so it is now
  `from termengine import Screen`.
- Project URLs point to `github.com/MrNotInk/termengine`.
- `Config.to_json()` is documented as returning a JSON-safe `dict`, not a string.
- The documentation no longer describes the `tred` editor, the `examples/`
  directory, or a 507-test suite. None of them are in this repository.
- The README now states that the package is not yet published to PyPI; install
  it from a checkout with `pip install -e .`.

### Quality
- 25 tests, all headless; `ruff check .` clean.

---

## 1.0.0 — 2026-10-18

First release.

### The engine
- `Screen`: layer compositing, front/back buffer diffing, run-grouped output,
  minimal SGR deltas, `clear-to-EOL` collapsing and synchronized-update
  framing.
- `Buffer`: a standalone cell grid with text placement, wide-character
  handling, rectangles, lines, fills, blits, scrolling, resizing, search and
  bounding boxes.
- `Layer`: z-ordered surfaces with an offset, visibility, transparency and
  their own object registry. Assigning `z`, `visible`, `offset`,
  `transparent` or `clip` invalidates the composite automatically.
- `TextObject`: text that knows which cells it owns — move, shift, centre,
  restyle, append, wrap, align, hide, remove.
- `Match`: the result of locating text, for objects and raw cells alike.

### Text handling
- Put, locate, move and remove text by `(x, y)`, by id or by handle.
- Double-width CJK/emoji occupy two cells with a continuation marker, so
  overwriting and erasing never leave half a glyph behind.
- Zero-width combining marks fold into the preceding cell.
- Word-aware wrapping with hard-split fallback, per-cell alignment, tabs and
  multi-line strings.

### Colour and style
- `Color` with named / ANSI / 256 / RGB / HSL / HSV encodings, hex parsing,
  blending, luminance and automatic contrast.
- `ColorDepth` auto-detection from `COLORTERM`, `TERM` and `NO_COLOR`, with
  down-sampling to 256 and 16 colours.
- `Style` covering foreground, background, bold, dim, italic, five underline
  decorations, underline colour, blink, reverse, hidden, strike and OSC-8
  hyperlinks. Frozen, hashable, shareable.

### Input
- Incremental byte parser producing `Key`, `MouseEvent`, `PasteEvent`,
  `FocusEvent` and `ResizeEvent`, with UTF-8 reassembly across reads.
- Canonical key names, modifier decoding, SGR mouse, bracketed paste and
  cursor-position report filtering.
- `Keyboard` raw-mode reader that degrades to a no-op when stdin is not a tty.

### Loop and widgets
- `App` with `start` / `stop` / `tick` / `key` / `mouse` / `resize` / `focus` /
  `paste` / `event` hooks, per-key bindings, frame-rate cap and `step()` for
  driving frames yourself.
- Widgets: `panel`, `bar` (partial blocks, gradients, labels), `sparkline`,
  `heatmap`, `table`, `menu`, `text_block`, `key_hints`, `gradient_text`.

### Configuration
- `Config` exposes every knob: geometry and clamping, resize following,
  alternate screen, cursor visibility/position/shape, mouse, focus events,
  bracketed paste, application keys, line wrap, window title, scrollback,
  colour depth, default style, background character and style, diffing,
  synchronized output, write batching, flushing, Unicode fallback, row
  trimming, frame-rate cap, input timeout, output stream, quiet mode,
  exit restoration and stats.
- `Stats` with frames, fps, cells changed, bytes written and draw/composite
  timings.

### Quality
- Headless rendering (`quiet=True`, `frame()`, `frame_ansi()`, `render()`) for
  tests, docs and captures.
- No runtime dependencies.

_Note (added later): the 1.0.0 notes originally also listed five runnable
examples and a 368-test suite. Neither is in this repository, so those claims
were removed; `tests/` is described under Unreleased._
