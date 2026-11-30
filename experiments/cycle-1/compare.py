"""사이클 1 결과 계산용.

폼 1 응답(구글 시트에서 CSV로 내려받은 것)과 candidates.csv를 읽어서
응답자마다 기준 바지와 가장 비슷한 후보를 골라 차이 문장을 만든다.
지표(M1, M2, M7)도 같이 집계한다.

    python compare.py raw/form1.csv --invited 8
    python compare.py raw/form1.csv --invited 8 --top 4

응답 원본은 raw/ 폴더에만 둔다(git이 안 봄). 출력에는 이름 대신 A, B, C 코드만 쓴다.
판정 기준은 기존 비교 로직과 같다: 1cm 이하 거의 비슷함, 3cm 이하 조금, 그 이상 많이.
"""
from __future__ import annotations

import argparse
import csv
import statistics
from pathlib import Path

HERE = Path(__file__).parent
ITEMS = ["허리", "총장", "허벅지", "밑위", "밑단"]
SKIP_STOCK = ("품절",)


def describe(diff: float) -> str:
    if abs(diff) <= 1:
        return "거의 비슷함"
    size = "조금" if abs(diff) <= 3 else "많이"
    return f"{size} {'큼' if diff > 0 else '작음'}"


def sentence(diffs: dict[str, float]) -> str:
    parts = []
    for name in ITEMS:
        d = diffs[name]
        word = describe(d)
        num = f"{d:+.1f}".rstrip("0").rstrip(".") + "cm"
        parts.append(f"{name} {word}({num})" if word != "거의 비슷함" else f"{name} 거의 비슷함")
    return ", ".join(parts)


def to_float(text: str) -> float | None:
    try:
        return float(str(text).strip())
    except ValueError:
        return None


def find_col(header: list[str], startswith: str) -> int | None:
    for i, h in enumerate(header):
        if h.strip().startswith(startswith):
            return i
    return None


def load_candidates(path: Path) -> list[dict]:
    rows = list(csv.DictReader(path.open(encoding="utf-8-sig")))
    out = []
    for r in rows:
        stock = r.get("재고(11/25 확인)", "")
        if stock.startswith(SKIP_STOCK):
            continue
        vals = {k: to_float(r[k]) for k in ITEMS}
        if any(v is None for v in vals.values()):
            continue
        out.append({"id": r["상품ID"], "name": r["상품명"], "link": r["구매링크"],
                    "fit": r["핏태그"], "size": r["사이즈라벨"], "stock": stock, **vals})
    return out


def load_responses(path: Path) -> tuple[list[str], list[list[str]]]:
    rows = list(csv.reader(path.open(encoding="utf-8-sig")))
    return rows[0], rows[1:]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("responses", type=Path, help="폼 1 응답 CSV (raw/ 안에 둔 것)")
    ap.add_argument("--candidates", type=Path, default=HERE / "candidates.csv")
    ap.add_argument("--invited", type=int, default=None, help="가이드와 폼 링크를 받은 사람 수 (M2 분모)")
    ap.add_argument("--top", type=int, default=3)
    args = ap.parse_args()

    cands = load_candidates(args.candidates)
    header, rows = load_responses(args.responses)
    col = {k: find_col(header, f"{k} (cm)") for k in ITEMS}
    col_fit = find_col(header, "이 바지 핏을 한 줄로")
    col_time = find_col(header, "딴짓한 시간 빼고")
    col_fail = find_col(header, "최근 1년 안에 온라인에서 산 바지가")
    missing = [k for k, v in col.items() if v is None]
    if missing:
        raise SystemExit(f"응답 CSV에서 열을 못 찾음: {missing}")

    completed, times, fails = 0, [], 0
    for idx, r in enumerate(rows):
        code = chr(ord("A") + idx) if idx < 26 else f"U{idx + 1}"
        ref = {k: to_float(r[col[k]]) for k in ITEMS}
        if col_fail is not None and r[col_fail].strip() == "예":
            fails += 1
        if any(v is None for v in ref.values()):
            print(f"\n[{code}] 기준 바지 5항목이 다 안 채워짐 (입력 미완료)")
            continue
        completed += 1
        if col_time is not None and to_float(r[col_time]) is not None:
            times.append(to_float(r[col_time]))

        best: dict[str, dict] = {}
        for c in cands:
            diffs = {k: c[k] - ref[k] for k in ITEMS}
            total = sum(abs(d) for d in diffs.values())
            if c["id"] not in best or total < best[c["id"]]["total"]:
                best[c["id"]] = {**c, "diffs": diffs, "total": total}
        ranked = sorted(best.values(), key=lambda x: x["total"])[: args.top]

        fit = r[col_fit].strip() if col_fit is not None else ""
        print(f"\n[{code}] 기준 바지 핏: {fit}")
        print("  기준: " + ", ".join(f"{k} {ref[k]:g}" for k in ITEMS))
        for n, c in enumerate(ranked, 1):
            print(f"  {n}. {c['name']} {c['size']} (차이합 {c['total']:.1f}cm, 핏 {c['fit']})")
            print(f"     {sentence(c['diffs'])}")
            print(f"     {c['link']}  재고: {c['stock']}")

    n = len(rows)
    print("\n=== 지표 (06 기준과 비교) ===")
    print(f"응답 수 {n}명, 입력 완료 {completed}명")
    if args.invited:
        print(f"M2 입력 완료율 {completed}/{args.invited} = {completed / args.invited:.0%}  (통과 >= 70%, 실패 < 50%)")
    else:
        print("M2: --invited (가이드 받은 사람 수)를 넣어야 계산됨")
    if times:
        print(f"M7 걸린 시간 중앙값 {statistics.median(times):g}분 (본인 보고, n={len(times)})  (통과 <= 10분, 실패 > 20분)")
    if n and col_fail is not None:
        print(f"M1 사이즈 실패 경험 {fails}/{n} = {fails / n:.0%}  (통과 >= 60%, 실패 < 40%)")
    print("가이드 받은 사람이 5명 미만이면 결정 보류 (06 E1)")


if __name__ == "__main__":
    main()
