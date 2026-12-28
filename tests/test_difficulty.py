from PIL import Image, ImageDraw

from backend.services import difficulty


def _flat(tmp_path):
    img = Image.new("RGB", (200, 200), "#3B7DD8")
    ImageDraw.Draw(img).rectangle([0, 120, 200, 200], fill="#F4D21F")
    p = tmp_path / "flat.png"
    img.save(p)
    return p


def _busy(tmp_path):
    img = Image.new("RGB", (200, 200), "white")
    d = ImageDraw.Draw(img)
    colours = ["#B22222", "#228B22", "#3B7DD8", "#F4D21F", "#6A0DAD", "#F28C28", "#40E0D0", "#5B3A29", "#000000"]
    for i in range(0, 200, 6):
        for j in range(0, 200, 6):
            d.rectangle([i, j, i + 3, j + 3], fill=colours[(i * 7 + j * 3) // 6 % len(colours)])
    p = tmp_path / "busy.png"
    img.save(p)
    return p


def test_simple_painting_is_beginner(tmp_path):
    e = difficulty.estimate(_flat(tmp_path), "fr")
    assert e.score <= 2 and e.level == "beginner" and e.ai_score is None and len(e.reasons) == 2


def test_busy_painting_is_experienced(tmp_path):
    e = difficulty.estimate(_busy(tmp_path))
    assert e.score >= 4 and e.level == "experienced"


def test_ai_judgement_is_blended_and_its_reasons_kept(tmp_path):
    p = _flat(tmp_path)
    base = difficulty.estimate(p).score
    e = difficulty.estimate(p, "en", ai_score=5, ai_reasons=["two faces"])
    assert e.score > base and e.ai_score == 5 and "two faces" in e.reasons


def test_levels():
    assert [difficulty.level_of(s) for s in range(1, 6)] == \
        ["beginner", "beginner", "intermediate", "experienced", "experienced"]


def test_step_count_follows_the_painting(tmp_path):
    import random
    from PIL import Image
    plain, busy = tmp_path / "plain.png", tmp_path / "busy.png"
    img = Image.new("RGB", (256, 256), (200, 120, 60))
    img.save(plain)
    rnd = random.Random(1)
    hues = [(200, 30, 30), (30, 160, 50), (30, 60, 200), (240, 210, 40), (240, 240, 240), (20, 20, 20), (150, 50, 170), (240, 130, 30)]
    for x in range(0, 256, 8):
        for y in range(0, 256, 8):
            img.paste(rnd.choice(hues), (x, y, x + 8, y + 8))
    img.save(busy)
    assert difficulty.step_count(plain) == difficulty.step_count(plain, 1) == 8
    assert difficulty.step_count(plain, 4) == 9
    assert difficulty.step_count(busy) >= 14 and difficulty.step_count(busy, 5) == 15
    assert difficulty.step_count(busy, 2) < difficulty.step_count(busy)
