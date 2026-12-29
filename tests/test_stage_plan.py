"""Picture-driven steps: each step describes what its own reconstructed picture changes."""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from backend.schemas.materials import Materials
from backend.services import color_engine, course_generator, stage_plan, vision_analyzer
from tests.test_course_generator import FakeLLM, _llm_step
from tests.test_french import ENGLISH

BLANK = (226, 220, 218)  # the model's light grey-pink starting canvas, not pure white
W, H = 240, 320  # portrait, like the forest painting that went wrong


def _stages(tmp_path: Path) -> list[Path]:
    """sky (top) -> + ground (bottom) -> nothing new -> + red house (middle right)."""
    img = Image.new("RGB", (W, H), BLANK)
    draw = ImageDraw.Draw(img)
    paths = []

    def save(i):
        p = tmp_path / f"stage_{i}.png"
        img.save(p)
        paths.append(p)

    draw.rectangle([0, 0, W, int(H * 0.4)], fill=(70, 120, 200))
    save(0)
    draw.rectangle([0, int(H * 0.7), W, H], fill=(60, 130, 60))
    save(1)
    save(2)  # identical: the model changed nothing visible
    draw.rectangle([int(W * 0.6), int(H * 0.45), int(W * 0.9), int(H * 0.65)], fill=(190, 40, 40))
    save(3)
    return paths


def test_regions_follow_what_each_picture_changes(tmp_path):
    regions = stage_plan.stage_regions(_stages(tmp_path), labels=["Sky", "Grass", "Tree", "House"])
    assert [r.position for r in regions] == [0, 1, 3]  # the unchanged picture is skipped
    sky, grass, house = regions
    # The first picture is compared with the model's grey canvas, so only the sky counts.
    assert sky.bbox[1] == 0 and sky.bbox[3] < 0.5 and sky.coverage < 0.5
    assert grass.bbox[1] > 0.6 and grass.bbox[3] == 1
    assert house.bbox[0] > 0.5 and 0.4 < house.center[1] < 0.7
    assert house.label == "House"
    r, g, b = Image.new("RGB", (1, 1), house.colors[0]).getpixel((0, 0))
    assert r > 150 and g < 90 and b < 90  # the house is red


def test_sketch_is_a_light_drawing(tmp_path):
    ref = _stages(tmp_path)[-1]
    out = stage_plan.sketch_image(ref, (W, H), tmp_path / "sketch.png")
    img = Image.open(out).convert("L")
    assert img.size == (W, H)
    assert sum(img.getdata()) / (W * H) > 200  # mostly paper


def test_sketch_keeps_the_shapes_and_drops_the_brush_strokes(tmp_path):
    rng = np.random.default_rng(0)
    a = np.full((320, 480, 3), (120, 160, 220), np.uint8)
    a[180:] = (60, 120, 50)  # one horizon
    for y, x in zip(rng.integers(0, 310, 400), rng.integers(0, 470, 400), strict=True):
        a[y:y + 2, x:x + 9] = np.clip(a[y, x].astype(int) + 45, 0, 255)  # and 400 strokes
    Image.fromarray(a).save(tmp_path / "p.png")
    out = np.asarray(Image.open(stage_plan.sketch_image(tmp_path / "p.png", (480, 320), tmp_path / "s.png")).convert("L"))
    dark = out < 200
    assert dark[172:189].any(axis=0).mean() > 0.8  # the horizon runs across the sheet
    assert dark[:165].mean() < 0.004 and dark[195:].mean() < 0.004


def test_sketch_of_a_plain_picture_is_a_blank_sheet(tmp_path):
    Image.new("RGB", (300, 200), "navy").save(tmp_path / "p.png")
    assert Image.open(stage_plan.sketch_image(tmp_path / "p.png", (300, 200), tmp_path / "s.png")).convert("L").getextrema()[0] > 240


def _course(tmp_path, lang="en", **materials):
    stages = _stages(tmp_path)
    m = Materials(language=lang, **materials)
    analysis = vision_analyzer.analyze(stages[-1], m, llm=None)
    palette = color_engine.build_palette([(c.hex, c.name) for c in analysis.dominant_colors], m.pigment_ids, lang)
    regions = stage_plan.stage_regions(stages, labels=["Sky", "Grass", "Tree", "House"])
    return analysis, m, palette, regions


def test_one_step_per_picture(tmp_path):
    analysis, m, palette, regions = _course(tmp_path, brush_ids=["flat", "round", "detail"])
    before = set(palette)
    steps = course_generator.stage_steps(analysis, m, palette, regions)
    assert course_generator.MIN_STEPS <= len(steps) <= course_generator.MAX_STEPS
    assert [s.number for s in steps] == list(range(1, len(steps) + 1))
    assert steps[0].stage_position == -1  # composition sketch
    assert [s.stage_position for s in steps[1:4]] == [0, 1, 3]
    assert steps[1].title.startswith("Sky") and steps[2].title.startswith("Grass")
    assert steps[3].title.startswith("House")
    # Positions never go backwards, so the pictures never "rewind".
    positions = [s.stage_position for s in steps]
    assert positions == sorted(positions)
    for s in steps:
        assert s.brush_id in m.brush_ids
        assert set(s.color_keys) <= set(palette)
    # The red of the house was not in the analysis: a recipe is added for it, never invented freely.
    assert set(palette) >= before
    assert any(palette[k].target_hex for k in steps[3].color_keys)


def test_picture_steps_in_french(tmp_path):
    analysis, m, palette, regions = _course(tmp_path, lang="fr")
    steps = course_generator.stage_steps(analysis, m, palette, regions)
    assert steps[1].title.startswith("Ciel") and steps[2].title.startswith("Herbe")
    for s in steps:
        text = " ".join([s.title, s.objective, s.area, *s.instructions, s.expected_result])
        assert not ENGLISH.search(text), text


def test_llm_must_write_one_step_per_picture(tmp_path):
    analysis, m, palette, regions = _course(tmp_path, brush_ids=["flat", "round"])
    wrong = {"steps": [_llm_step() for _ in range(9)]}
    right = {"steps": [_llm_step() for _ in range(len(regions) + 1)]}
    llm = FakeLLM([wrong, right])
    steps, msg = course_generator.generate_steps(analysis, m, palette, 4, llm, regions=regions)
    assert llm.calls == 2 and msg == ""
    assert [s.stage_position for s in steps] == [-1, 0, 1, 3]


def _pictures(tmp_path, stray):
    """Half painted, then nearly done and done, both with a stray patch."""
    ref = Image.new("RGB", (400, 300), (110, 150, 180))
    ref.save(tmp_path / "ref.png")
    paths = []
    for i, covered in enumerate((150, 300, 300)):
        img = Image.new("RGB", (400, 300), (240, 240, 240))
        img.paste((112, 148, 176), (0, 0, 400, covered))
        if i:
            img.paste((20, 10, 10), (100, 60, 100 + stray, 60 + stray))
        paths.append(tmp_path / f"stage_{i:02d}.png")
        img.save(paths[-1])
    return paths, tmp_path / "ref.png"


def test_a_stray_patch_is_repaired_only_on_the_last_pictures(tmp_path):
    paths, ref = _pictures(tmp_path, 40)
    first = paths[0].read_bytes()
    assert stage_plan.repair_late_pictures(paths, ref) == 2
    assert paths[0].read_bytes() == first and not (tmp_path / "raw_stage_00.png").exists()
    for p in paths[1:]:
        assert Image.open(p).getpixel((120, 80))[2] > 150 and Image.open(p.with_name(f"raw_{p.name}")).getpixel((120, 80)) == (20, 10, 10)


def test_a_painting_that_is_wrong_everywhere_or_right_is_left_alone(tmp_path):
    for stray in (0, 200):
        paths, ref = _pictures(tmp_path, stray)
        assert stage_plan.repair_late_pictures(paths, ref) == 0


def test_bare_canvas_is_measured(tmp_path):
    paths, ref = _pictures(tmp_path, 0)
    assert 0.45 < stage_plan.bare_share(paths[0], ref) < 0.55 and stage_plan.bare_share(paths[-1], ref) == 0


def test_thin_stray_marks_are_repaired_on_the_picture_that_has_them(tmp_path):
    paths, ref = _pictures(tmp_path, 0)
    with Image.open(paths[1]) as img:
        marked = img.copy()
    ImageDraw.Draw(marked).line((100, 60, 220, 160), fill=(10, 10, 10), width=6)
    marked.save(paths[1])
    assert stage_plan.repair_late_pictures(paths, ref) == 1
    assert Image.open(paths[1]).getpixel((160, 110))[2] > 150 and not (tmp_path / "raw_stage_02.png").exists()


def _bands(tmp_path, tops):
    """A canvas painted from the top: one picture per height reached (0-300)."""
    paths = []
    for i, top in enumerate(tops):
        img = Image.new("RGB", (400, 300), (240, 240, 240))
        img.paste((60, 90, 140), (0, 0, 400, top))
        paths.append(tmp_path / f"f{i:02d}.png")
        img.save(paths[-1])
    return paths


def test_pictures_are_chosen_by_what_they_change(tmp_path):
    # Many tiny changes, then nothing, then a large jump: evenly spaced picks would miss the strides.
    tops = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 100, 100, 100, 200, 300]
    ends = stage_plan.choose_pictures(_bands(tmp_path, tops), [None] * len(tops), 4)
    assert len(ends) == 4 and ends[-1] == 14 and 13 in ends
    reached = [tops[e] for e in ends]
    assert max(b - a for a, b in zip([0, *reached], reached, strict=False)) == 100


def test_pictures_that_change_nothing_are_never_kept(tmp_path):
    ends = stage_plan.choose_pictures(_bands(tmp_path, [100, 100, 200, 300, 300, 300]), [None] * 6, 14)
    assert len(ends) == 3 and ends[-1] == 5
    assert stage_plan.choose_pictures(_bands(tmp_path, [300]), [None], 14) == [0]


def test_step_sheet_shows_every_picture(tmp_path):
    import io

    paths = _bands(tmp_path, [100, 200, 300])
    regions = stage_plan.stage_regions(paths)
    regions[1].parts = stage_plan.stage_regions(paths[1:])
    img = Image.open(io.BytesIO(stage_plan.step_sheet(paths[-1], regions)))
    assert img.width == 1560 and img.height > 500 and max(img.size) < 2100


def test_pictures_that_go_backwards_are_left_out(tmp_path):
    ref = _bands(tmp_path, [300])[0].rename(tmp_path / "ref.png")
    paths = _bands(tmp_path, [100, 200, 150, 180, 250, 300, 290])
    assert stage_plan.forward_pictures(paths, ref, at_least=3) == [0, 1, 4, 5]
    assert stage_plan.forward_pictures(paths, ref) == list(range(7))  # too few left: keep everything


def test_one_element_painted_in_several_goes_is_one_step(tmp_path):
    tops = [30, 60, 90, 120, 150, 180, 210, 240, 270, 300]
    labels = ["Sky", "sky", "Sky", "Hill", "Tree", "House", "Grass", "Path", "Water", "Boat"]
    paths = _bands(tmp_path, tops)
    assert stage_plan.choose_pictures(paths, labels, 12) == list(range(10))
    assert stage_plan.choose_pictures(paths, labels, 12, same_element=3) == list(range(2, 10))
