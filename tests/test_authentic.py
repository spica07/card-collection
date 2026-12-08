import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import authentic  # noqa: E402

D = "01-내 덱"


def fake_back(seed: int, hue_shift=0, art_shift=0):
    """파란 테두리 + 흰 원 + 줄무늬 그림이 있는 756x1056 뒷면 흉내."""
    rng = np.random.default_rng(seed)
    img = np.full((1056, 756, 3), (170, 80, 30), np.uint8)  # BGR 파랑
    cv2.rectangle(img, (40, 40), (716, 1016), (200, 150, 90), -1)
    for y in range(80, 1000, 60):
        cv2.line(img, (60, y + art_shift), (700, y + 30 + art_shift), (240, 230, 210), 12)
    cv2.circle(img, (378, 528 + art_shift), 160, (255, 255, 255), -1)  # 흰 기준(몬스터볼 아래)
    noise = rng.normal(0, 2, img.shape)
    img = np.clip(img + noise, 0, 255).astype(np.uint8)
    if hue_shift:
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        hsv[..., 0] = (hsv[..., 0].astype(int) + hue_shift) % 180
        img = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    return img


def put(folder: Path, no: int, img, lr=6.15, tb=6.85):
    folder.mkdir(parents=True, exist_ok=True)
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 92])
    (folder / f"{no:03d}-카드{no}-back.jpg").write_bytes(buf.tobytes())
    border = {"left": lr / 2, "right": lr / 2, "top": tb / 2, "bottom": tb / 2}
    (folder / f"{no:03d}-centering.json").write_text(json.dumps({"back": {"border_mm": border}}), encoding="utf-8")


def test_genuine_backs_have_no_flags_and_odd_one_is_flagged(tmp_path):
    folder = tmp_path / "cards" / D / "01-세트"
    for i in range(1, 11):
        put(folder, i, fake_back(i), lr=6.15 + 0.02 * (i % 3), tb=6.85 - 0.03 * (i % 2))
    put(folder, 11, fake_back(99, hue_shift=10, art_shift=45), lr=7.2)
    results = authentic.run(tmp_path / "cards", quiet=True)
    assert len(results) == 11
    assert all(r["flags"] == 0 for r in results[:10])
    odd = json.loads((folder / "011-authentic.json").read_text(encoding="utf-8"))
    bad = {c["key"] for c in odd["checks"] if not c["ok"]}
    assert {"back_hue", "back_lr"} <= bad
    assert odd["level"] == "warn"
    assert all(c["base"] == "deck" for c in odd["checks"])


def test_small_deck_uses_builtin_baseline_and_removes_stale(tmp_path):
    folder = tmp_path / "cards" / D / "01-세트"
    for i in range(1, 4):
        put(folder, i, fake_back(i))
    stale = folder / "009-authentic.json"
    stale.write_text("{}", encoding="utf-8")
    results = authentic.run(tmp_path / "cards", quiet=True)
    assert all(c["base"] == "builtin" for r in results for c in r["checks"])
    assert not stale.exists()


def test_judge_art_is_one_sided():
    peers = [0.97, 0.96, 0.98, 0.97, 0.95, 0.97, 0.96, 0.98]
    assert authentic.judge("back_art", 0.999, peers)["ok"]
    assert not authentic.judge("back_art", 0.6, peers)["ok"]
