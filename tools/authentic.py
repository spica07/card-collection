"""가짜 카드 점검: 뒷면 사진을 덱의 다른 카드 뒷면과 비교해 의심 신호를 찾는다.

    py tools/authentic.py          # 모든 카드를 다시 점검 (add.py가 카드를 넣을 때도 자동으로 돈다)

한글판(과 영문판) 카드 뒷면은 그림이 모두 같다. 그래서 덱에 있는 다른 카드 뒷면을 정품 기준으로 삼고,
카드마다 아래 세 가지를 잰다. 기준은 그 카드를 뺀 나머지의 중앙값(한 장이 가짜여도 기준이 덜 흔들린다)이고,
비교할 카드가 MIN_BASE장보다 적으면 미리 재 둔 정품 값(BUILTIN)을 쓴다.

1. 뒷면 그림 일치도: 흑백으로 줄여 다른 뒷면들의 중앙값 그림과 맞춰 본 상관계수(위치 차이는 맞춘 뒤).
   로고 모양·위치가 다르거나 인쇄가 뭉개진 가짜는 낮게 나온다.
2. 뒷면 파란 테두리 색(색상각): 몬스터볼 아래 흰 부분으로 화이트밸런스를 맞춘 뒤 Lab 색상각.
   조명 밝기에는 덜 흔들리지만 색온도가 아주 다른 조명이면 흔들릴 수 있다.
3. 뒷면 테두리 폭(좌+우, 상+하 mm): centering.json의 뒷면 측정값. 가짜는 테두리가 두껍거나 얇은 경우가 많다.

사진으로 보는 참고값이다. 정품 확정은 빛 비춰 보기, 루페로 인쇄 망점 보기, 무게 재기 같은 실물 확인으로 한다.
결과는 cards/<덱>/<세트>/<번호>-authentic.json, build.py가 cards.js에 authentic으로 붙인다.
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

MIN_BASE = 8   # 이보다 적으면 덱 기준 대신 BUILTIN을 쓴다
SMALL = (252, 352)  # 그림 비교용 크기 (63:88)

# 2026-12-07 덱의 정품 뒷면 18장에서 잰 중앙값과 퍼짐(σ 추정). 덱이 작을 때의 기준.
BUILTIN = {
    "back_art": (0.972, 0.012),
    "back_hue": (290.4, 1.5),
    "back_lr": (6.15, 0.12),
    "back_tb": (6.85, 0.15),
}
# 기준 범위를 너무 좁게 잡지 않도록 최소 폭(정품끼리 사진 조건 차이)
FLOOR = {"back_art": 0.05, "back_hue": 5.0, "back_lr": 0.45, "back_tb": 0.6}
K = 4.0  # 중앙값 ± K·σ 밖이면 의심

LABELS = {
    "back_art": "뒷면 그림 일치도",
    "back_hue": "뒷면 파란색",
    "back_lr": "뒷면 테두리 폭(좌+우)",
    "back_tb": "뒷면 테두리 폭(상+하)",
}


def _read(path: Path):
    import cv2
    import numpy as np
    return cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_COLOR)


def back_features(img) -> dict:
    """펴진 뒷면 이미지 → 색상각과 비교용 흑백 그림."""
    import cv2
    import numpy as np
    im = img.astype(np.float32)
    h, w = im.shape[:2]
    ring = np.zeros((h, w), bool)
    a, b = int(w * 0.012), int(w * 0.035)  # 카드 끝 흰 테를 피한 바깥 파란 테두리
    ring[a:h - a, a:w - a] = True
    ring[b:h - b, b:w - b] = False
    blue = np.median(im[ring].reshape(-1, 3), 0)
    white = np.median(im[int(h * .58):int(h * .64), int(w * .40):int(w * .60)].reshape(-1, 3), 0)
    nb = np.clip(blue / np.maximum(white, 1), 0, 1)
    lab = cv2.cvtColor((nb * 255).astype(np.uint8).reshape(1, 1, 3), cv2.COLOR_BGR2LAB)[0, 0].astype(float)
    hue = float(np.degrees(np.arctan2(lab[2] - 128, lab[1] - 128))) % 360  # 파란색은 290° 근처
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    g = cv2.GaussianBlur(cv2.resize(g, SMALL, interpolation=cv2.INTER_AREA).astype(np.float32), (3, 3), 0)
    return {"hue": round(hue, 1), "gray": g}


def art_match(gray, template) -> float:
    """가운데 84%를 기준 그림 안에서 위치를 맞춰 본 최대 상관계수."""
    import cv2
    W, H = SMALL
    inner = gray[int(H * .08):int(H * .92), int(W * .08):int(W * .92)]
    r = cv2.matchTemplate(template, inner, cv2.TM_CCOEFF_NORMED)
    return round(float(r.max()), 3)


def robust(values):
    """중앙값과 σ 추정(MAD×1.4826)."""
    import numpy as np
    v = np.asarray(values, float)
    med = float(np.median(v))
    return med, float(np.median(np.abs(v - med)) * 1.4826)


def judge(key: str, value, others: list) -> dict:
    """value를 기준(others 또는 BUILTIN)과 비교. 그림 일치도는 낮은 쪽만 본다."""
    if len(others) >= MIN_BASE:
        med, sd = robust(others)
        base = "deck"
    else:
        med, sd = BUILTIN[key]
        base = "builtin"
    half = max(K * sd, FLOOR[key])
    lo, hi = med - half, med + half
    if key == "back_art":
        ok = value >= lo
        hi = None
    else:
        ok = lo <= value <= hi
    return {"key": key, "label": LABELS[key], "value": value, "lo": round(lo, 3),
            "hi": None if hi is None else round(hi, 3), "median": round(med, 3), "ok": bool(ok), "base": base}


def describe(chk: dict) -> str:
    k, v = chk["key"], chk["value"]
    if k == "back_art":
        s = f"{v * 100:.0f}% (기준 {chk['lo'] * 100:.0f}% 이상)"
        return s if chk["ok"] else s + " — 로고 모양·위치나 인쇄가 다른 카드와 달라요. 일본판이면 뒷면이 원래 달라요"
    if k == "back_hue":
        s = f"색상 {v:.0f}° (기준 {chk['lo']:.0f}~{chk['hi']:.0f}°)"
        return s if chk["ok"] else s + " — 파란색 톤이 달라요. 조명 색이 아주 다르면 이렇게 나올 수도 있어요"
    s = f"{v:.2f}mm (기준 {chk['lo']:.2f}~{chk['hi']:.2f}mm)"
    return s if chk["ok"] else s + " — 테두리가 " + ("두꺼워요" if v > chk["hi"] else "얇아요")


def collect(cards_dir: Path):
    """뒷면이 있는 카드마다 (폴더, 번호, 특징) 목록."""
    items = []
    for deck_dir in sorted(p for p in Path(cards_dir).iterdir() if p.is_dir()):
        for folder in sorted(p for p in deck_dir.iterdir() if p.is_dir()):
            for f in sorted(folder.iterdir()):
                m = build.CARD_RE.match(f.stem)
                if not m or build.SIDE[m.group("side").lower()] != "back" or f.suffix.lower() not in build.IMAGE_EXT:
                    continue
                img = _read(f)
                if img is None:
                    continue
                no = int(m.group("no"))
                feat = back_features(img)
                cj = folder / f"{no:03d}-centering.json"
                bm = None
                if cj.exists():
                    bm = ((json.loads(cj.read_text(encoding="utf-8")).get("back") or {}).get("border_mm"))
                if bm:
                    feat["lr"] = round(bm["left"] + bm["right"], 2)
                    feat["tb"] = round(bm["top"] + bm["bottom"], 2)
                items.append({"folder": folder, "no": no, "name": f.name, "feat": feat})
    return items


def analyze(items) -> list[dict]:
    """카드마다 점검 결과(dict)를 돌려준다. 기준은 그 카드를 뺀 나머지."""
    import numpy as np
    feats = [it["feat"] for it in items]
    # 그림 일치도: 각 카드를 자기를 뺀 나머지의 중앙값 그림과 비교
    arts = []
    for i, f in enumerate(feats):
        others = [o["gray"] for j, o in enumerate(feats) if j != i]
        arts.append(art_match(f["gray"], np.median(np.stack(others), 0).astype(np.float32)) if others else None)
    results = []
    for i, f in enumerate(feats):
        others = [o for j, o in enumerate(feats) if j != i]
        checks = []
        if arts[i] is not None:
            checks.append(("back_art", arts[i], [a for j, a in enumerate(arts) if j != i and a is not None]))
        checks.append(("back_hue", f["hue"], [o["hue"] for o in others]))
        if "lr" in f:
            checks.append(("back_lr", f["lr"], [o["lr"] for o in others if "lr" in o]))
            checks.append(("back_tb", f["tb"], [o["tb"] for o in others if "tb" in o]))
        res = []
        for key, value, peer in checks:
            chk = judge(key, value, peer)
            chk["text"] = describe(chk)
            res.append(chk)
        flags = sum(not c["ok"] for c in res)
        results.append({
            "analyzed": date.today().isoformat(),
            "baseline": len(items) - 1,
            "flags": flags,
            "level": "ok" if flags == 0 else ("check" if flags == 1 else "warn"),
            "checks": res,
        })
    return results


def run(cards_dir: Path = ROOT / "cards", quiet=False):
    items = collect(cards_dir)
    results = analyze(items)
    keep = set()
    for it, r in zip(items, results):
        path = it["folder"] / f"{it['no']:03d}-authentic.json"
        path.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
        keep.add(path.resolve())
        if not quiet and r["flags"]:
            print(f"  [정품 점검] {it['folder'].parent.name}/{it['folder'].name}/{it['name']}: 의심 신호 {r['flags']}개")
            for c in r["checks"]:
                if not c["ok"]:
                    print(f"      {c['label']}: {c['text']}")
    for old in Path(cards_dir).rglob("*-authentic.json"):  # 뒷면 사진이 없어진 카드
        if old.resolve() not in keep:
            old.unlink()
    if not quiet:
        n = sum(1 for r in results if r["flags"])
        print(f"정품 점검: 뒷면 {len(items)}장, 의심 신호가 있는 카드 {n}장")
    return results


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    run()
