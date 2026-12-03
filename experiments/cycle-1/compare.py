"""사이클 1 결과 계산용.

폼 1 응답(구글 시트에서 CSV로 내려받은 것)과 candidates.csv를 읽어서
1) 응답자마다 기준 바지와 가장 비슷한 후보를 골라 차이 문장을 만들고 (raw/send-list.txt, 이름 포함, 안 올림)
2) 지표와 정성 응답을 모아 제출용 요약을 만든다 (results.md, 이름·연락처 없음)

    python compare.py raw/form1.csv --invited 8
    python compare.py raw/form1.csv --invited 8 --form2 raw/form2.csv

응답 원본은 raw/ 폴더에만 둔다(git이 안 봄). 요약에는 이름 대신 A, B, C 코드만 쓴다.
판정 기준은 기존 비교 로직과 같다: 1cm 이하 거의 비슷함, 3cm 이하 조금, 그 이상 많이.
임계값은 docs/prd/06-experiment-plan.md §3과 같다.
"""
from __future__ import annotations

import argparse
import csv
import statistics
from datetime import date, datetime
from pathlib import Path

HERE = Path(__file__).parent
ITEMS = ["허리", "총장", "허벅지", "밑위", "밑단"]

# 06 §3 판단 기준 (바꾸면 06도 같이 바꿀 것)
M2_PASS, M2_FAIL = 0.70, 0.50
M7_PASS, M7_FAIL = 10, 20
M1_PASS, M1_FAIL = 0.60, 0.40
M3_PASS, M3_FAIL = 0.70, 0.50

# 폼 질문 제목에 들어 있는 글자로 열을 찾는다 (질문 문구를 조금 바꿔도 찾게)
F1 = {
    "consent": "수집에 동의",
    "name": "이름 (결과",
    "fail": "안 맞아서 교환",
    "worry": "이게 나한테 맞을까",
    "count": "바지 산 횟수",
    "height": "키 (cm)",
    "weight": "몸무게",
    "usual": "평소에 입는 바지 사이즈",
    "usual_fit": "평소 사이즈로 사면",
    "misfit": "어디가 안 맞아",
    "fit": "핏을 한 줄로",
    "time": "걸렸",
    "difficulty": "얼마나 어려웠어",
    "confusing": "헷갈리거나",
    "alt": "다른 방법",
    "alt_reason": "예를 골랐다면",
}
F2 = {
    "name": "이름",
    "understand": "무슨 뜻인지 이해",
    "helpful": "어떤 사이즈를 살지",
    "better": "더 나았어",
    "better_reason": "이유",
    "liked": "마음에 드는 바지",
    "odd": "이상하거나",
    "bought": "하나 샀어",
}


# ---------------------------------------------------------------- 기본 함수

def describe(diff: float) -> str:
    if abs(diff) <= 1:
        return "거의 비슷함"
    size = "조금" if abs(diff) <= 3 else "많이"
    return f"{size} {'큼' if diff > 0 else '작음'}"


def fmt_num(d: float) -> str:
    return f"{d:+.1f}".rstrip("0").rstrip(".")


def sentence(diffs: dict[str, float]) -> str:
    parts = []
    for name in ITEMS:
        word = describe(diffs[name])
        parts.append(f"{name} 거의 비슷함" if word == "거의 비슷함" else f"{name} {word}({fmt_num(diffs[name])}cm)")
    return ", ".join(parts)


def to_float(text) -> float | None:
    try:
        return float(str(text).strip())
    except ValueError:
        return None


def judge(value: float, pass_at: float, fail_at: float, higher_is_better: bool = True) -> str:
    if higher_is_better:
        return "통과" if value >= pass_at else ("실패" if value < fail_at else "회색 지대")
    return "통과" if value <= pass_at else ("실패" if value > fail_at else "회색 지대")


def num(v) -> str:
    return "-" if v is None else f"{v:g}"


def bucket(v: float | None, width: int) -> str:
    if v is None:
        return "-"
    lo = int(v // width * width)
    return f"{lo}~{lo + width - 1}"


def read_csv(path: Path) -> tuple[list[str], list[list[str]]]:
    rows = list(csv.reader(path.open(encoding="utf-8-sig")))
    return rows[0], [r for r in rows[1:] if any(c.strip() for c in r)]


def columns(header: list[str], spec: dict[str, str]) -> dict[str, int | None]:
    out = {}
    for key, needle in spec.items():
        out[key] = next((i for i, h in enumerate(header) if needle in h), None)
    return out


def get(row: list[str], idx: int | None) -> str:
    return row[idx].strip() if idx is not None and idx < len(row) else ""


def load_candidates(path: Path) -> list[dict]:
    out = []
    for r in csv.DictReader(path.open(encoding="utf-8-sig")):
        stock = r.get("재고(11/25 확인)", "")
        if stock.startswith("품절"):
            continue
        vals = {k: to_float(r[k]) for k in ITEMS}
        if any(v is None for v in vals.values()):
            continue
        out.append({"id": r["상품ID"], "name": r["상품명"], "link": r["구매링크"],
                    "fit": r["핏태그"], "size": r["사이즈라벨"], "stock": stock, **vals})
    return out


def parse_time(text: str) -> datetime | None:
    """구글 시트 타임스탬프 '2026. 12. 3 오후 6:38:24' 형식."""
    try:
        y, m, d, ampm, clock = text.replace(".", " ").split()
        h, mi, sec = (int(x) for x in clock.split(":"))
        h = h % 12 + (12 if ampm == "오후" else 0)
        return datetime(int(y), int(m), int(d), h, mi, sec)
    except ValueError:
        return None


def looks_like_circumference(ref: dict) -> bool:
    """허리 단면이 55cm를 넘으면 둘레로 잰 것으로 본다 (가이드: 단면이면 보통 35~45cm)."""
    return ref["허리"] is not None and ref["허리"] > 55


# ---------------------------------------------------------------- 폼 1

def analyze_form1(path: Path, cands: list[dict], top: int):
    header, rows = read_csv(path)
    c = columns(header, F1)
    meas = {k: next((i for i, h in enumerate(header) if h.strip().startswith(f"{k} (cm)")), None) for k in ITEMS}
    if any(v is None for v in meas.values()):
        raise SystemExit(f"응답 CSV에서 치수 열을 못 찾음: {[k for k, v in meas.items() if v is None]}")

    people, send_lines = [], []
    for idx, r in enumerate(rows):
        code = chr(ord("A") + idx) if idx < 26 else f"U{idx + 1}"
        ref = {k: to_float(get(r, meas[k])) for k in ITEMS}
        p = {
            "code": code,
            "name": get(r, c["name"]),
            "consent": get(r, c["consent"]).startswith("예"),
            "fail": get(r, c["fail"]),
            "worry": get(r, c["worry"]),
            "count": get(r, c["count"]),
            "height": bucket(to_float(get(r, c["height"])), 5),
            "weight": bucket(to_float(get(r, c["weight"])), 10),
            "usual": get(r, c["usual"]),
            "usual_fit": get(r, c["usual_fit"]),
            "misfit": get(r, c["misfit"]),
            "fit": get(r, c["fit"]),
            "time": to_float(get(r, c["time"])),
            "difficulty": get(r, c["difficulty"]),
            "confusing": get(r, c["confusing"]),
            "alt": get(r, c["alt"]),
            "alt_reason": get(r, c["alt_reason"]),
            "ref": ref,
            "complete": all(v is not None for v in ref.values()),
            "at": parse_time(r[0]),
        }
        people.append(p)

        if not p["complete"]:
            send_lines.append(f"[{code}] {p['name'] or '(이름 없음)'}: 기준 바지 5항목이 다 안 채워짐")
            continue
        if looks_like_circumference(ref):
            # 원본은 그대로 두고, 후보 비교에만 반으로 나눠 쓴다
            ref = {k: (v / 2 if k in ("허리", "허벅지", "밑단") else v) for k, v in ref.items()}
            send_lines.append(f"[{code}] 주의: 허리·허벅지·밑단을 둘레로 잰 것으로 보여 2로 나눠 비교함. 본인한테 확인 후 보낼 것")
        best: dict[str, dict] = {}
        for cand in cands:
            diffs = {k: cand[k] - ref[k] for k in ITEMS}
            total = sum(abs(d) for d in diffs.values())
            if cand["id"] not in best or total < best[cand["id"]]["total"]:
                best[cand["id"]] = {**cand, "diffs": diffs, "total": total}
        ranked = sorted(best.values(), key=lambda x: x["total"])[:top]

        who = p["name"] if p["consent"] and p["name"] else "(동의 안 함, 결과 못 보냄)"
        send_lines.append(f"\n[{code}] {who}  기준 핏: {p['fit']}")
        send_lines.append("  기준: " + ", ".join(f"{k} {ref[k]:g}" for k in ITEMS))
        for n, cand in enumerate(ranked, 1):
            send_lines.append(f"  {n}. {cand['name']} {cand['size']} (차이합 {cand['total']:.1f}cm, 핏 {cand['fit']})")
            send_lines.append(f"     {sentence(cand['diffs'])}")
            send_lines.append(f"     {cand['link']}")
            send_lines.append(f"     재고(11/25): {cand['stock']}  ← 보내기 전에 다시 확인")
    return people, send_lines


# ---------------------------------------------------------------- 폼 2

def analyze_form2(path: Path, name_to_code: dict[str, str]):
    header, rows = read_csv(path)
    c = columns(header, F2)
    out = []
    for r in rows:
        name = get(r, c["name"])
        out.append({
            "code": name_to_code.get(name, "?"),
            "understand": to_float(get(r, c["understand"])),
            "helpful": to_float(get(r, c["helpful"])),
            "better": get(r, c["better"]),
            "better_reason": get(r, c["better_reason"]),
            "liked": get(r, c["liked"]),
            "odd": get(r, c["odd"]),
            "bought": get(r, c["bought"]),
        })
    return out


# ---------------------------------------------------------------- 요약 쓰기

def write_results(out: Path, people: list[dict], invited: int | None, form2: list[dict] | None,
                  deadline: datetime | None = None) -> list[str]:
    n = len(people)
    done = [p for p in people if p["complete"]]
    times = [p["time"] for p in done if p["time"] is not None]
    fails = sum(1 for p in people if p["fail"] == "예")
    L: list[str] = []
    console: list[str] = []

    L.append("# 사이클 1 결과 요약 (E1·E3)")
    L.append("")
    L.append(f"- 집계일: {date.today().isoformat()} / `compare.py`로 폼 응답에서 자동 생성, 이름·연락처는 뺌")
    L.append(f"- 폼 링크를 받은 사람(가이드 받은 사람): {invited if invited else '미입력'}명 / 제출 {n}명 / 기준 바지 5항목 입력 완료 {len(done)}명")
    L.append("- 실제 지인 응답이다 (가상 데이터 아님). 지인이라 호의 편향이 있을 수 있고, 표본이 작아 통계적 유의성은 주장하지 않는다")
    L.append("")

    L.append("## 지표와 사전 임계값 (06 §3)")
    L.append("")
    L.append("| 지표 | 결과 | 통과 | 실패 | 판정 |")
    L.append("|---|---|---|---|---|")
    if invited:
        m2 = len(done) / invited
        L.append(f"| M2 입력 완료율 (H3) | {len(done)}/{invited} = {m2:.0%} | ≥ 70% | < 50% | {judge(m2, M2_PASS, M2_FAIL)} |")
        console.append(f"M2 입력 완료율 {m2:.0%} → {judge(m2, M2_PASS, M2_FAIL)}")
    else:
        L.append("| M2 입력 완료율 (H3) | --invited 필요 | ≥ 70% | < 50% | - |")
    if times:
        m7 = statistics.median(times)
        L.append(f"| M7 걸린 시간 중앙값 (H3, 본인 보고) | {m7:g}분 (n={len(times)}) | ≤ 10분 | > 20분 | {judge(m7, M7_PASS, M7_FAIL, False)} |")
        console.append(f"M7 걸린 시간 중앙값 {m7:g}분 → {judge(m7, M7_PASS, M7_FAIL, False)}")
    if n:
        m1 = fails / n
        L.append(f"| M1 사이즈 실패 경험 (H2) | {fails}/{n} = {m1:.0%} | ≥ 60% | < 40% | {judge(m1, M1_PASS, M1_FAIL)} |")
        console.append(f"M1 사이즈 실패 경험 {m1:.0%} → {judge(m1, M1_PASS, M1_FAIL)}")
    if invited is not None and invited < 5:
        L.append("")
        L.append("가이드 받은 사람이 5명 미만이라 06 E1 규칙대로 결정 보류")
    L.append("")

    late = [p for p in people if deadline and p["at"] and p["at"] > deadline]
    wrong = [p for p in done if looks_like_circumference(p["ref"])]
    if late or wrong:
        L.append("## 결과 읽을 때 주의")
        L.append("")
        if late:
            on = [p for p in people if p not in late]
            on_done = [p for p in on if p["complete"]]
            on_times = [p["time"] for p in on_done if p["time"] is not None]
            on_fail = sum(1 for p in on if p["fail"] == "예")
            codes = ", ".join(f"{p['code']}({p['at']:%m/%d %H:%M})" for p in late)
            L.append(f"- 마감({deadline:%m/%d %H:%M}) 뒤에 들어온 응답: {codes}. 위 표에는 포함함")
            parts = []
            if invited:
                m2 = len(on_done) / invited
                parts.append(f"M2 {len(on_done)}/{invited} = {m2:.0%} ({judge(m2, M2_PASS, M2_FAIL)})")
            if on_times:
                m7 = statistics.median(on_times)
                parts.append(f"M7 {m7:g}분 ({judge(m7, M7_PASS, M7_FAIL, False)})")
            if on:
                m1 = on_fail / len(on)
                parts.append(f"M1 {on_fail}/{len(on)} = {m1:.0%} ({judge(m1, M1_PASS, M1_FAIL)})")
            L.append("- 마감 안 응답만 따로 계산하면: " + ", ".join(parts))
        for p in wrong:
            L.append(f"- {p['code']}: 허리·허벅지·밑단을 단면이 아니라 둘레로 잰 것으로 보임 (허리 {p['ref']['허리']:g}cm). "
                     "입력 완료로는 세지만 값은 그대로 쓸 수 없음. 가이드의 단면 설명이 전달되지 않은 사례 (R2)")
        L.append("")

    L.append("## 응답자별")
    L.append("")
    L.append("| 코드 | 입력 완료 | 걸린 시간(분) | 어려움(1~5) | 키 | 몸무게 | 평소 사이즈 | 평소 사이즈 잘 맞나 | 안 맞는 곳 | 기준 바지 허리·총장·허벅지·밑위·밑단 | 기준 핏 |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for p in people:
        ref = " / ".join(f"{p['ref'][k]:g}" if p["ref"][k] is not None else "-" for k in ITEMS)
        L.append(f"| {p['code']} | {'O' if p['complete'] else 'X'} | {num(p['time'])} | {p['difficulty'] or '-'} | {p['height']} | {p['weight']} | {p['usual'] or '-'} | {p['usual_fit'] or '-'} | {p['misfit'] or '-'} | {ref} | {p['fit'] or '-'} |")
    L.append("")
    L.append("키는 5cm, 몸무게는 10kg 구간으로만 적음. 같은 평소 사이즈·비슷한 키인데 기준 바지 치수가 얼마나 다른지가 H2 보조 근거")
    L.append("")

    L.append("## 정성 응답 (원문 그대로)")
    L.append("")
    L.append("**어디가 제일 헷갈리거나 귀찮았어?**")
    L.append("")
    for p in people:
        if p["confusing"]:
            L.append(f"- {p['code']}: {p['confusing']}")
    L.append("")
    L.append("**가이드 말고 다른 방법이 더 편했을까? (착샷, 라벨)**")
    L.append("")
    for p in people:
        if p["alt"]:
            reason = f" ({p['alt_reason']})" if p["alt_reason"] else ""
            L.append(f"- {p['code']}: {p['alt']}{reason}")
    L.append("")

    if form2:
        k = len(form2)
        helpful = [f for f in form2 if f["helpful"] is not None]
        m3 = sum(1 for f in helpful if f["helpful"] >= 4) / len(helpful) if helpful else 0
        moved = sum(1 for f in form2 if f["bought"] in ("샀음", "구매 페이지만 봄"))
        L.append("## 폼 2 (E2, 결과 받은 뒤)")
        L.append("")
        L.append("| 지표 | 결과 | 통과 | 실패 | 판정 |")
        L.append("|---|---|---|---|---|")
        L.append(f"| M3 판단 도움 4점 이상 (H1) | {m3:.0%} (n={len(helpful)}) | ≥ 70% | < 50% | {judge(m3, M3_PASS, M3_FAIL)} |")
        L.append(f"| M5 구매 진행 (측정만) | {moved}/{k} | - | - | 측정만 |")
        L.append("")
        L.append("| 코드 | 이해(1~5) | 도움(1~5) | 직접 비교보다 | 후보 마음에 듦 | 구매 |")
        L.append("|---|---|---|---|---|---|")
        for f in form2:
            L.append(f"| {f['code']} | {num(f['understand'])} | {num(f['helpful'])} | {f['better'] or '-'} | {f['liked'] or '-'} | {f['bought'] or '-'} |")
        L.append("")
        for f in form2:
            for key, label in (("better_reason", "이유"), ("odd", "이상한 점")):
                if f[key]:
                    L.append(f"- {f['code']} {label}: {f[key]}")
        L.append("")
        console.append(f"M3 판단 도움 {m3:.0%} → {judge(m3, M3_PASS, M3_FAIL)}")

    L.append("## /lean-prd cycle 에 넣을 것")
    L.append("")
    L.append("- 가설: H3 / 실험: E1 (+ E3 H2 같은 설문)")
    L.append("- 측정값: 위 지표 표 / 샘플 수: 위 첫 줄 / 실제 지인 응답(가상 아님)")
    L.append("- 정성 피드백 3줄 요약: (위 정성 응답 읽고 직접 3줄)")
    L.append("")

    out.write_text("\n".join(L), encoding="utf-8")
    return console


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("responses", type=Path, help="폼 1 응답 CSV (raw/ 안에 둔 것)")
    ap.add_argument("--candidates", type=Path, default=HERE / "candidates.csv")
    ap.add_argument("--invited", type=int, default=None, help="폼 링크를 받은 사람 수 (M2 분모)")
    ap.add_argument("--form2", type=Path, default=None, help="폼 2 응답 CSV (있으면)")
    ap.add_argument("--deadline", type=datetime.fromisoformat, default=datetime(2026, 12, 1, 23, 59, 59), help="응답 마감")
    ap.add_argument("--top", type=int, default=3)
    ap.add_argument("--out", type=Path, default=HERE / "results.md")
    ap.add_argument("--send", type=Path, default=HERE / "raw" / "send-list.txt")
    args = ap.parse_args()

    cands = load_candidates(args.candidates)
    people, send_lines = analyze_form1(args.responses, cands, args.top)
    name_to_code = {p["name"]: p["code"] for p in people if p["name"]}
    form2 = analyze_form2(args.form2, name_to_code) if args.form2 else None

    console = write_results(args.out, people, args.invited, form2, args.deadline)
    args.send.parent.mkdir(parents=True, exist_ok=True)
    args.send.write_text("\n".join(send_lines), encoding="utf-8")

    print(f"제출용 요약: {args.out}")
    print(f"보낼 목록(이름 포함, 안 올림): {args.send}")
    for line in console:
        print(line)


if __name__ == "__main__":
    main()
