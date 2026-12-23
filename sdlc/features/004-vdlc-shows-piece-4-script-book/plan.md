<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-4@62f6d1a -->
## Approach
Add the book wording and `Show.book` settings validation first, then build the ReportLab book renderer, then the episode report writer, and only then wire both commands into the CLI and README. Each step keeps existing behaviour intact and proves its own behaviour with offline pytest tests, including updated fixture stage/settings tests that no longer freeze the old host-sheet marker or still count.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| A show can define `[book.en]` and/or `[book.zh]` with `intro`, `notes` and `words`; the engine uses these, reports any other key, and allows shows to omit a language. | 1–6; 16, 28–29 (book consumes `Show.book`) | 1, 2 |
| `book --show ... --episode ...` writes `script.md`, `<prefix>-<episode>.pdf` and `cover.jpg` before any one is written, and preserves the approved safe-mode book layout. | 12–14, 49; layout 15–30 | 2, 4 |
| The PDF has an A4 title page, host page with `host_sheet()` and notes, adaptation notes, a still page for each segment, a fact sheet with section lines and source URLs, page numbers, “(continued)” headings, kept-together spoken lines, rows and source names, no overflow, recorded or estimated times, optional `checks.describe`, missing-letter simplification, and the named `ValueError`/`OSError` behavior. | 15–32 | 2 |
| `report --show ... --made ... --out-dir ... [--links JSON] [--skipped TEXT]...` writes `title.txt`, `pr.md`, `report.md` and `summary.md`; the last three carry the cover, loglines, one table by language for Video, Script book, Script and Read before posting, link/length/size/text/tries data, failed-language problems, “not made, see the run” messages, escaped script text, and the issue/email marker last. | 33–48, 50 | 3, 4 |
| The `book` and `report` commands are reachable through the CLI, the README documents them and the `[book]` settings, and the invented show’s `host_sheet()`, `stills()`, `show.toml` and affected settings test are updated without freezing the fixture. | 49–53 | 1, 4 |
| The existing tests still pass. | 54 | 1–4 |

## Phase 1: Words and settings
<!-- phase: 1 -->
<!-- targets: vdlc_shows/words.py, vdlc_shows/settings.py, tests/test_words.py, tests/test_settings.py, tests/fixtures/show/show.toml, tests/fixtures/show/look.py, tests/fixtures/show/stage.py -->
<!-- frozen: tests/test_scripts.py, tests/test_voice.py, tests/test_project.py -->

**Goal:** A fixture show can load valid `[book.en]`/`[book.zh]` tables and reject bad book keys or shapes, while the fixture stage returns a real host picture and one still per segment.

**Changes:**
- `vdlc_shows/words.py`: create module with `WORDS`, `PLACES`, `fill(text: str, values: dict[str, str]) -> str`, `places(text: str) -> list[str]`, `reaction(says: str, language: str) -> str`. Define `WORDS` exactly as:
  ```python
  WORDS = {
      "en": {
          "title": "Script book", "host": "Host", "notes": "Notes", "segment": "Segment",
          "facts": "Facts", "sources": "Sources", "adapted": "Adapted from", "page": "Page",
          "continued": "(continued)", "estimated": "estimated", "recorded": "recorded",
          "reaction": {"laugh": "ha", "groan": "ugh", "gasp": "oh", "cheer": "yay",
                       "applause": "applause", "rimshot": "ba-dum"},
      },
      "zh": {
          "title": "脚本册", "host": "主持人", "notes": "备注", "segment": "段落",
          "facts": "事实", "sources": "来源", "adapted": "改编自", "page": "页",
          "continued": "（续）", "estimated": "估计", "recorded": "已录制",
          "reaction": {"laugh": "哈哈", "groan": "唉", "gasp": "啊", "cheer": "好耶",
                       "applause": "掌声", "rimshot": "叮"},
      },
  }
  PLACES = frozenset({"host", "show", "episode", "date", "title", "language", "intro", "notes", "seconds"})
  ```
  `fill` must iterate `PLACES`, replace only `{place}` for a place present in `values` using `str.replace`, and never call `str.format`. `places` must use `re.finditer(r"\{([^{}]+)\}", text)`, return unknown place names in first-seen order without duplicates, and return `[]` for empty text. `reaction(says, language)` must return `WORDS["zh"]["reaction"].get(says, says)`.
- `vdlc_shows/settings.py`: add `Show.book: dict[str, dict]`, defaulting to `{}` when `[book]` is absent. Add helper `_book(table: object) -> list[str]`; call it from `_problems`. In `load`, set `book=data.get("book", {})` on the constructed `Show`. `_book` rules: table must be a dict; language keys must be exactly `en` or `zh`; language value must be a dict; only keys `intro`, `notes`, `words` are allowed; `intro` must be `list[str]`; `notes` must be `dict[str, str]`; `words` must be `dict[str, str]` and may be empty. Missing `intro`/`notes`/`words` inside a present language table is allowed. Problem strings must name the key, e.g. `book.fr`, `book.en.extra`, `book.en.intro`.
- `tests/fixtures/show/show.toml`: append:
  ```toml
  [book.en]
  intro = ["Tonight on Test Night, Pip reads the kettle news."]
  notes = {Pip = "Pip is a teapot-free host."}
  words = {}

  [book.zh]
  intro = ["今晚由 Test Night 的 Pip 读水壶新闻。"]
  notes = {Pip = "Pip 从不提茶壶。"}
  words = {}
  ```
- `tests/fixtures/show/look.py`: replace `MARKER = "test-night-look"` with `HOST = (40, 40, 60)`.
- `tests/fixtures/show/stage.py`: make `host_sheet() -> Image.Image` return `Image.new("RGB", (64, 36), look.HOST)`. Change `Show.stills()` to return exactly one image per script segment: build `rows = timing.timeline(self.script)`, and for each segment index use the first row where `row["index"] == index` (or `start = 0.0` if none), returning `self.frame(timing.LEAD + start)`.
- `tests/test_words.py`: add tests for empty text (`fill("", {}) == ""`, `places("") == []`), known replacement only, unknown `{missing}` left unchanged and listed by `places`, non-place braces such as `{{x}}` not raising, duplicate unknown places listed once, and `reaction("laugh", "zh") == WORDS["zh"]["reaction"]["laugh"]`.
- `tests/test_settings.py`: update `test_module_imports_with_relative_import` so it does not assert `look.MARKER`; assert `isinstance(show.module("stage").host_sheet(), Image.Image)`. Add `test_book_accepts_en_and_omitted_zh`, `test_no_book_is_empty`, `test_book_reports_bad_language_key`, `test_book_reports_unknown_key`, and parameterized `test_book_reports_bad_shapes` for `intro`, `notes`, `words`. Use `pytest.raises(settings.SettingsError)` and assert the relevant key is in `error.value.problems`. Add `test_the_fixture_stage_returns_a_picture_and_one_still_per_segment` using a two-segment script and asserting `len(stage.Show(script).stills()) == 2`.

**Definition of done:**
- [ ] `tests/test_words.py`: `test_fill_replaces_known_places_only`, `test_places_lists_unknown_places`, `test_fill_does_not_format_other_braces`, `test_reaction_returns_chinese_sound`, `test_empty_text` prove spec behaviours 7–11.
- [ ] `tests/test_settings.py`: `test_book_accepts_en_and_omitted_zh`, `test_no_book_is_empty`, `test_book_reports_bad_language_key`, `test_book_reports_unknown_key`, `test_book_reports_bad_shapes` prove spec behaviours 1–6; the updated fixture stage test proves behaviours 52–53.
- [ ] `python -m pytest tests/test_words.py tests/test_settings.py -v` exits `0`.

**Verify:**
```bash
python -m pytest tests/test_words.py tests/test_settings.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Script book
<!-- phase: 2 -->
<!-- targets: vdlc_shows/book.py, tests/test_book.py, tests/conftest.py, requirements.in, requirements.txt -->
<!-- frozen: vdlc_shows/settings.py, tests/test_settings.py, tests/fixtures/show/show.toml, tests/fixtures/show/look.py, tests/fixtures/show/stage.py -->

**Goal:** `book.make(show, folder)` atomically writes `script.md`, an A4 PDF in the safe-mode layout, and a quality-88 `cover.jpg`, returning the PDF path and page count.

**Changes:**
- `requirements.in`: add `reportlab` after `pillow`.
- `requirements.txt`: add `charset-normalizer==3.5.3` in alphabetical order and `reportlab==5.1.3` after `regex`.
- `tests/conftest.py`: add fixture `episode(folder)` creating `folder/"episodes"/"2026-12-22"` with `script.json` and `facts.json`. Use a two-segment English script containing `title`, `logline`, `end_card`, and segment fields `name`, `hook`, `card`, `lines` with `text` and `mood`. Use facts with two `sections`; first section has `source={"url":"https://example.com/1"}`, second section has no source. This fixture must return the episode folder `Path`.
- `vdlc_shows/book.py`: create module with imports `json`, `os`, `re`, `tempfile`, `unicodedata`, `Path`, `PIL.Image`, `reportlab.lib.pagesizes.A4`, `reportlab.lib.utils.ImageReader`, `reportlab.pdfbase.pdfmetrics`, `reportlab.pdfbase.ttfonts.TTFont`, `reportlab.pdfgen.canvas`, and `from . import settings, timing, words as wordbook`. Define module-level `Canvas = canvas.Canvas`, `FONT_DIR = Path("/usr/share/fonts/truetype")`, and:
  ```python
  FONTS = {
      "en": {"regular": FONT_DIR / "dejavu/DejaVuSans.ttf",
             "bold": FONT_DIR / "dejavu/DejaVuSans-Bold.ttf",
             "package": "fonts-dejavu-core"},
      "zh": {"regular": FONT_DIR / "wqy/wqy-zenhei.ttc",
             "bold": FONT_DIR / "wqy/wqy-zenhei.ttc",
             "package": "fonts-wqy-zenhei"},
  }
  MARGIN = 48.0
  BOTTOM = 64.0
  BODY = 10.0
  HEADING = 16.0
  LEADING = 14.0
  ```
- `vdlc_shows/book.py`: implement `def make(show: settings.Show, folder: Path) -> tuple[Path, int]`. Validate `folder.is_dir()` and JSON reads; raise `ValueError` for missing/unreadable/not-dict `script.json`/`facts.json`, bad `script["lang"]`, no stills, or stage construction failure. Load script/facts with `encoding="utf-8"`, call `timing.apply_timing(folder, script)` to get `recorded: bool`, then `stage = show.module("stage")`, `stage.Show(script).stills()`, and `stage.host_sheet()`. Output names: `script_md = folder/"script.md"`, `pdf = folder/f"{show.prefix}-{folder.name}.pdf"`, `cover = folder/"cover.jpg"`. Generate all three inside `with tempfile.TemporaryDirectory(dir=folder, prefix=".book-") as temp:`; write temporary `script.md`, call `render_pdf(..., temp_pdf)`, save `stills[0]` to temporary `cover.jpg` with `image.save(path, "JPEG", quality=88)`, then `os.replace` all three only after every temporary file exists. If any step raises, no final file must be written.
- `vdlc_shows/book.py`: implement `def render_pdf(show: settings.Show, script: dict, facts: dict, stills: list[Image.Image], host: Image.Image, recorded: bool, out: Path) -> int`. Register fonts via `pdfmetrics.registerFont(TTFont(name, path, subfontIndex=0))` for `.ttc` and without `subfontIndex` otherwise; if a path is missing raise `OSError(f"missing font package {package}: {path}")`. Use language font names `Book-<lang>` and `Book-<lang>-Bold`. Use an internal `_Book` class with methods `_new_page(heading=None, continued=False)`, `heading(text)`, `block(text, bold=False)`, and `image(img, width)`. `_new_page` draws the footer `f"{wordbook.WORDS[lang]['page']} {page}"` with `drawRightString`; every page gets it. `block` must wrap first with `_wrap`, compute total height, and if the whole block would pass `BOTTOM`, call `_new_page(self.heading, continued=True)` before drawing any visual line. `heading` must draw `wordbook.WORDS[lang]["continued"]` on continued pages. Draw title page (title/logline), host page (`host_sheet` image, book `intro`, every `notes` label/text), adaptation notes when `script.get("adapted_from")` is truthy (string directly, otherwise `json.dumps(..., ensure_ascii=False, indent=2)`), one new page per segment with the matching still, segment description, and each spoken line/time, then a fact sheet with each section title, every section line as a block, and `source["url"]` when present as a block. Missing source URL must not fail. Return `page` count after `canvas.save()`.
- `vdlc_shows/book.py`: implement `_drawable(text: str, font_name: str) -> str` using `pdfmetrics.getFont(font_name).face.charToGlyph`: keep spaces/newlines and characters whose `ord(ch)` is present; otherwise try `unicodedata.normalize("NFKD", ch)` and keep ASCII characters that are present; drop unsupported characters. Implement `_wrap(text: str, font_name: str, size: float, width: float) -> list[str]` using `pdfmetrics.stringWidth`; greedy word wrapping, and split a too-wide token character by character. Implement `_card_text(card: object, language: str, describe: object) -> str`: if `callable(describe)`, call `describe(card, language)` and use a returned `str`; otherwise recursively collect every string in the card and join with `" · "`. Implement `_source_url(section: dict) -> str | None`: return `section["source"]["url"]` when `source` is a dict with a non-empty string `url`; also accept a non-empty string `section["url"]` as fallback.
- `tests/test_book.py`: define `FakeCanvas` with `__init__(self, file, pagesize)`, storing `pagesize`, `pages=[[]]`, and class attribute `last`; methods `setFont`, `drawString`, `drawRightString` (assert `0 <= x <= pagesize[0]` and `0 <= y <= pagesize[1]`, append `("text", x, y, text)`), `drawImage` (assert x/y bounds, append `("image", x, y, width, height)`), `showPage`, and `save` writing `b"%PDF-1.4\n"`. Add a `font_patch` fixture monkeypatching `book.FONTS` to ReportLab package `Vera.ttf` / `VeraBd.ttf` for both languages, package `"reportlab"`. Add tests: `test_make_writes_all_three_and_returns_pages` (assert paths, `pages >= 2`, monkeypatch `Image.Image.save` to capture `quality == 88`), `test_failure_writes_none` (monkeypatch `book.render_pdf` to raise `OSError`; assert no final three files), `test_missing_font_names_package` (monkeypatch a missing font path with package `"fonts-test"`; expect `OSError` matching `fonts-test` and no files), `test_bad_episode_raises_value_error`, `test_a4_title_page_and_page_numbers` (monkeypatch `book.Canvas = FakeCanvas`; assert first page has title, every page has `Page <n>`), `test_host_notes_adaptation_stills_facts_and_source_url`, `test_description_uses_checks_describe_then_card_texts`, `test_timing_recorded_else_estimated`, `test_unsupported_letter_is_simplified_but_script_md_keeps_it`, and `test_a_block_moves_before_its_first_line_when_it_would_overflow` using `book._Book` and `FakeCanvas`.

**Definition of done:**
- [ ] `tests/test_book.py`, tests `test_make_writes_all_three_and_returns_pages` and `test_failure_writes_none`: prove spec behaviours 12–14 and atomic writes; `test_make...` also proves cover quality 88.
- [ ] `tests/test_book.py`, tests `test_a4_title_page_and_page_numbers`, `test_host_notes_adaptation_stills_facts_and_source_url`, `test_description_uses_checks_describe_then_card_texts`, `test_timing_recorded_else_estimated`, `test_unsupported_letter_is_simplified_but_script_md_keeps_it`, `test_a_block_moves_before_its_first_line_when_it_would_overflow`: prove spec behaviours 15–30 and kept-together blocks.
- [ ] `tests/test_book.py`, tests `test_bad_episode_raises_value_error` and `test_missing_font_names_package`: prove spec behaviours 31–32.
- [ ] `python -m pytest tests/test_book.py -v` exits `0`.

**Verify:**
```bash
python -m pytest tests/test_book.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Episode report
<!-- phase: 3 -->
<!-- targets: vdlc_shows/episode.py, tests/test_episode.py -->
<!-- frozen: vdlc_shows/book.py, tests/test_book.py, vdlc_shows/settings.py, tests/test_settings.py -->

**Goal:** `episode.report(show, made, out_dir, links=None, skipped=())` writes `title.txt`, `pr.md`, `report.md` and `summary.md` with the cover, loglines, one language-column table, failed-language problems, escaped script text, environment links, and marker last.

**Changes:**
- `vdlc_shows/episode.py`: create module with imports `json`, `os`, `Path`, `from . import settings, timing`. Implement exact signature:
  ```python
  def report(show: settings.Show, made: dict, out_dir: Path, links: dict[str, str] | None = None,
             skipped: tuple[str, ...] = ()) -> str
  ```
  Create `out_dir` with `mkdir(parents=True, exist_ok=True)`. Build `folders: dict[str, Path]` from `made.get("books", [])` entries `{"language", "folder"}` in order; append `made.get("failed", [])` language names to the column order if absent. `title = made.get("title") or f"{show.name} — {made.get('episode', '')}".strip()`. Write `title.txt` with `title + "\n"`. Return `title`.
- `vdlc_shows/episode.py`: helper `_escape(text: object) -> str` must replace `&`→`&amp;`, `<`→`&lt;`, `>`→`&gt;`, `@`→`&#64;`, `[`→`&#91;`, `]`→`&#93;`, `(`→`&#40;`, `)`→`&#41;` in that order. Helper `_size(n: int) -> str` returns `f"{value:.1f} {unit}"` for `B`, `KB`, `MB`, `GB` with 1024 steps. Helper `_read_json(path: Path) -> dict | None` catches `OSError` and `json.JSONDecodeError` and returns `None`. Helper `_cover(folders: list[Path]) -> str` returns `![cover](<first existing cover.jpg path>)` or `not made, see the run`. Helper `_env_links() -> list[str]` adds `- Issue: https://github.com/{REPO}/issues/{ISSUE}`, `- Pull request: https://github.com/{REPO}/pull/{PR}`, `- Run: {RUN_URL}`, and `- Branch: https://github.com/{REPO}/tree/{REF}` only when the named variables are set.
- `vdlc_shows/episode.py`: table row builders. `_video(show, folder, links)` finds first `folder.glob(f"{show.prefix}-*.mp4")`; if missing returns `not made, see the run`; address is `links.get(video.name)` or `os.environ.get("RUN_URL")`; no address returns `not made, see the run`; otherwise read `script.json`, compute `length = timing.LEAD + timing.length(script) + timing.WALK_OFF + timing.END_CARD`, and return `f"[{video.name}]({address}) — {timing.clock(length)} — {_size(video.stat().st_size)}"`. `_book_cell(show, folder)` returns `f"{pdf.name} and script.md"` when a PDF matching `f"{show.prefix}-*.pdf"` and `script.md` exist, else `not made, see the run`. `_script_cell(folder)` reads `script.json`; missing returns `not made, see the run`; otherwise uses `tries = script.get("tries", "?")`, length from numeric `script.get("length")` else `timing.length(script)`, and returns `f"tries={tries}, length={timing.clock(float(length))}"`. `_read_cell(skipped)` returns comma-joined non-empty names or `—`.
- `vdlc_shows/episode.py`: build one Markdown table with header `| | en | zh |`, alignment `| :-- | :-- | :-- |`, and exactly four rows with labels `Video`, `Script book`, `Script`, `Read before posting`. Add every `made["failed"]` language as a column. After the table, add `**<lang> problems:** <escaped problems joined by "; ">` for each failed entry. Add a `## Scripts` section after the table when any folder has `script.json`, with each script line escaped by `_escape`. Build a body containing cover, one logline line per language, environment links, the table, failed problems, script details, and finally `marker = str(made.get("marker", "")).strip()`. Write the identical body to `pr.md`, `report.md`, and `summary.md` using `text.rstrip() + ("\n\n" + marker if marker else "") + "\n"` so the marker is the last non-whitespace content.
- `tests/test_episode.py`: add fixtures `show(folder) -> settings.load(folder)` and `made(tmp_path) -> tuple[dict, Path]` creating `en` and `zh` episode folders. Each folder gets `script.json` with `lang`, `title`, `logline`, `tries`, `length`, `segments` with one segment and one line; `script.md`; `cover.jpg`; a fake `test-night-<lang>.pdf`; and a fake `test-night-<lang>.mp4` of 2048 bytes. Add tests: `test_report_writes_four_files_and_title`, `test_cover_loglines_and_table_rows`, `test_video_address_uses_links_then_run_url_then_not_made`, `test_video_length_and_size`, `test_script_book_and_script_cells`, `test_read_before_posting_lists_skipped`, `test_failed_language_has_column_and_problems`, `test_missing_cells_say_not_made`, `test_script_text_is_escaped` (line text `<!-- @bad [x](https://e) <b>`; assert raw forms absent and escaped forms present), `test_marker_is_last_non_whitespace`, and `test_links_come_from_environment` (set `REPO`, `REF`, `ISSUE`, `RUN_URL`, `PR` via `monkeypatch.setenv`).

**Definition of done:**
- [ ] `tests/test_episode.py`: `test_report_writes_four_files_and_title` proves spec behaviours 33–34.
- [ ] `tests/test_episode.py`: `test_cover_loglines_and_table_rows`, `test_video_address_uses_links_then_run_url_then_not_made`, `test_video_length_and_size`, `test_script_book_and_script_cells`, `test_read_before_posting_lists_skipped`, `test_failed_language_has_column_and_problems`, `test_missing_cells_say_not_made` prove spec behaviours 35–45.
- [ ] `tests/test_episode.py`: `test_script_text_is_escaped`, `test_marker_is_last_non_whitespace`, `test_links_come_from_environment` prove spec behaviours 46–48.
- [ ] `python -m pytest tests/test_episode.py -v` exits `0`.

**Verify:**
```bash
python -m pytest tests/test_episode.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Commands and README
<!-- phase: 4 -->
<!-- targets: vdlc_shows/__main__.py, README.md, tests/test_book.py, tests/test_episode.py, tests/test_project.py -->
<!-- frozen: vdlc_shows/book.py, vdlc_shows/episode.py, vdlc_shows/settings.py, tests/test_settings.py, tests/fixtures/show/show.toml, tests/fixtures/show/look.py, tests/fixtures/show/stage.py -->

**Goal:** `python -m vdlc_shows book ...` and `python -m vdlc_shows report ...` call the new modules and return `0` on success, and the README names both commands and the `[book]` settings.

**Changes:**
- `vdlc_shows/__main__.py`: add `def _book(args: argparse.Namespace) -> int` importing `from . import book, settings` inside the function; load `settings.load(Path(args.show))`, call `book.make(show, Path(args.episode))`, print `f"{pdf} ({pages} pages)"`, return `0`. Add `def _report(args: argparse.Namespace) -> int` importing `from . import episode, settings` inside the function; load `settings.load(Path(args.show))`; read `made = json.loads(Path(args.made).read_text(encoding="utf-8"))`; if `args.links` is set, read `links = json.loads(Path(args.links).read_text(encoding="utf-8"))`, else `links = None`; call `episode.report(show, made, Path(args.out_dir), links=links, skipped=tuple(args.skipped or ()))`; print the returned title; return `0`.
- `vdlc_shows/__main__.py`: inside `main`, after existing command registrations, use the existing `command(name, run, text)` helper to add:
  ```python
  command("book", _book, "make the script book").add_argument("--episode", required=True)
  report = command("report", _report, "write the episode reports")
  report.add_argument("--made", required=True)
  report.add_argument("--out-dir", required=True)
  report.add_argument("--links")
  report.add_argument("--skipped", action="append")
  ```
- `README.md`: in `## Commands`, add `book` and `report` examples:
  ```bash
  python -m vdlc_shows book --show shows/my-show --episode shows/my-show/episodes/<name>
  python -m vdlc_shows report --show shows/my-show --made made.json --out-dir out --links links.json --skipped "Source name"
  ```
  Explain that `book` writes `script.md`, `<prefix>-<episode>.pdf` and `cover.jpg`; `report` writes `title.txt`, `pr.md`, `report.md` and `summary.md`. In the settings section, add a commented `[book.en]` / `[book.zh]` block naming `intro` (texts), `notes` (label = text), and `words` (book wording overrides, may be empty), and state that a language may be omitted.
- `tests/test_book.py`: add `test_book_command_calls_make` monkeypatching `book.make` to capture `show` and `episode` and return `(tmp_path/"out.pdf", 7)`, calling `main(["book", "--show", str(folder), "--episode", str(folder)])`, asserting exit `0`, captured path equals `folder`, and `"7"` in captured stdout.
- `tests/test_episode.py`: add `test_report_command_reads_links_and_skipped` monkeypatching `episode.report` to capture `made`, `out_dir`, `links`, `skipped` and return `"TITLE"`; write temporary `made.json` and `links.json`; call `main(["report", "--show", str(folder), "--made", str(made), "--out-dir", str(out), "--links", str(links), "--skipped", "A", "--skipped", "B"])`; assert exit `0`, `links == {"a.mp4": "https://video"}`, `skipped == ("A", "B")`, `out_dir == out`, and `"TITLE"` in stdout.
- `tests/test_project.py`: update `test_the_readme_names_every_command_setting_and_file` so it asserts the README contains `book`, `report`, `intro`, `notes`, `words`, `script.md`, `cover.jpg`, `title.txt`, `pr.md`, `report.md`, and `summary.md`. Do not assert the old fixture `look.MARKER` or a fixed still count.

**Definition of done:**
- [ ] `tests/test_book.py::test_book_command_calls_make` and `tests/test_episode.py::test_report_command_reads_links_and_skipped` prove spec behaviours 49–50.
- [ ] `tests/test_project.py::test_the_readme_names_every_command_setting_and_file` proves spec behaviour 51 and the README part of 52–53.
- [ ] `python -m pytest tests/test_book.py tests/test_episode.py tests/test_project.py -v` exits `0`.

**Verify:**
```bash
python -m pytest tests/test_book.py tests/test_episode.py tests/test_project.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- ReportLab fonts may be absent in a local check: Phase 2 tests monkeypatch `book.FONTS` to ReportLab’s bundled Vera fonts and use a missing-path test for the `OSError`, so the suite does not depend on system fonts; the real run still needs `fonts-dejavu-core` and `fonts-wqy-zenhei` for proper English/Chinese PDFs.
- Atomic book writes are easy to regress: Phase 2’s `test_failure_writes_none` checks that a render failure leaves no final `script.md`, PDF, or `cover.jpg`.
- Report table cells can silently shrink scope if missing data is mishandled: Phase 3 tests explicitly cover links, RUN_URL, missing video, failed languages, missing files, and the literal `not made, see the run`.
- Markdown escaping is security-sensitive for issue/email text: Phase 3’s `test_script_text_is_escaped` covers comments, tags, links, and mentions.
- The fixture stage and settings tests previously pinned `look.MARKER` and a still count: Phase 1 updates them and asserts the new picture/still-per-segment behaviour instead.
- CLI wiring can drift from the library signatures: Phase 4 tests monkeypatch `book.make` and `episode.report` and assert the exact argument shapes.

## Open questions
- Facts source URL shape is not shown in the supplied facts. Assumption: a fact section may carry `{"source": {"url": "..."}}`; `book.py` also accepts a top-level `{"url": "..."}` fallback. If the real show facts use another shape, only Phase 2’s `_source_url` and its tests need changing.
- The supplied script shape does not name `tries` or `length`. Assumption: these are optional keys in `script.json`; if absent, Phase 3 reports `tries=?` and uses `timing.length(script)`. If they live in `check.json`, Phase 3 should read that file instead.
- Video length is not given as a `made` field. Assumption: Phase 3 computes it as `timing.LEAD + timing.length(script) + timing.WALK_OFF + timing.END_CARD` and reads size from the MP4 file. If `made` later provides explicit length/size, those values should take precedence.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/004-vdlc-shows-piece-4-script-book/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/004-vdlc-shows-piece-4-script-book`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

