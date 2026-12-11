#!/usr/bin/env python3
"""Arcane Korean translation integrity validator & merger.

Validates custom-i18n/ko.json against upstream en.json:
- Self-defects (invalid JSON, duplicate keys, non-string/empty values,
  $schema mismatch, banned mistranslation terms, trailing '~하기' endings)
  always fail the build.
- Upstream drift (missing/extra keys, key order, {placeholder} / newline /
  <tag> / named regex capture mismatches) fails in `strict` mode and emits
  warnings + merges fallbacks (upstream ko.json -> en.json) in `lenient` mode.
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

PLACEHOLDER_RE = re.compile(r"\{[a-zA-Z0-9_]+\}")
ANGLE_TAG_RE = re.compile(r"<[^<>\s]+>")
REGEX_GROUP_RE = re.compile(r"\(\?P<[^>]+>[^)]*\)")

# Unambiguous banned mistranslation terms from TRANSLATION_GUIDE.md
# (terms with valid non-Docker uses like '사진', '배치', '목적지', '파괴' are checked manually)
BANNED_TERMS = (
    "요원",
    "대리인",
    "상담원",
    "약제",
    "매개체",
    "가지치기",
    "꼬투리",
    "파드",
    "부피",
    "채용 정보",
    "채용 공고",
    "배우들",
    "이력서",
    "최고의 추억",
    "여행지",
    "관객",
    "청중",
    "탈것",
    "당기기",
    "등록부",
    "건강한",
    "건강에 해로운",
    "위생적이지 않은",
    "심장 박동",
    "디렉토리",
)

# Short terms that can appear inside unrelated Korean words (e.g. 사용기록, 이용기간)
BANNED_WORD_RE = re.compile(r"(?<![가-힣])(용기|주자|경위)(?![가-힣])")
SENTENCE_KEY_SUFFIXES = ("_description", "_help", "_message", "_warning", "_notice", "_info")


def find_banned_terms(text: str) -> list[str]:
    hits = [term for term in BANNED_TERMS if term in text]
    hits.extend(m.group(1) for m in BANNED_WORD_RE.finditer(text))
    return hits


def load_json_no_duplicates(path: Path) -> dict:
    def no_dup_hook(pairs: list[tuple[str, object]]) -> dict:
        result: dict = {}
        dups: list[str] = []
        for k, v in pairs:
            if k in result:
                dups.append(k)
            result[k] = v
        if dups:
            raise ValueError(f"Duplicate keys in {path}: {dups[:10]}")
        return result

    with path.open("r", encoding="utf-8") as f:
        data = json.load(f, object_pairs_hook=no_dup_hook)
    if not isinstance(data, dict):
        raise ValueError(f"Top-level JSON value must be an object: {path}")
    return data


def format_tokens_match(en_val: str, cand_val: str) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    if sorted(PLACEHOLDER_RE.findall(en_val)) != sorted(PLACEHOLDER_RE.findall(cand_val)):
        reasons.append(
            f"변수 불일치 {PLACEHOLDER_RE.findall(en_val)} vs {PLACEHOLDER_RE.findall(cand_val)}"
        )
    if en_val.count("\n") != cand_val.count("\n"):
        reasons.append(f"개행 수 불일치 ({en_val.count(chr(10))} vs {cand_val.count(chr(10))})")
    if sorted(ANGLE_TAG_RE.findall(en_val)) != sorted(ANGLE_TAG_RE.findall(cand_val)):
        reasons.append(
            f"<태그> 불일치 {ANGLE_TAG_RE.findall(en_val)} vs {ANGLE_TAG_RE.findall(cand_val)}"
        )
    if sorted(REGEX_GROUP_RE.findall(en_val)) != sorted(REGEX_GROUP_RE.findall(cand_val)):
        reasons.append("정규식 캡처 그룹 불일치")
    return (len(reasons) == 0, reasons)


def emit_annotation(level: str, message: str) -> None:
    escaped = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::{level}::{escaped}")
    else:
        print(f"[{level.upper()}] {message}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and optionally merge Arcane ko.json")
    parser.add_argument("--en", required=True, type=Path, help="Path to upstream en.json")
    parser.add_argument("--ko", required=True, type=Path, help="Path to custom ko.json")
    parser.add_argument("--upstream-ko", type=Path, default=None, help="Path to upstream ko.json (fallback)")
    parser.add_argument("--out", type=Path, default=None, help="Output path for merged ko.json")
    parser.add_argument("--mode", choices=("strict", "lenient"), default="strict")
    args = parser.parse_args()

    strict = args.mode == "strict"
    errors: list[str] = []
    warnings: list[str] = []

    try:
        en = load_json_no_duplicates(args.en)
    except Exception as exc:
        emit_annotation("error", f"en.json 로드 실패: {exc}")
        return 1

    try:
        ko = load_json_no_duplicates(args.ko)
    except Exception as exc:
        emit_annotation("error", f"ko.json 로드 실패: {exc}")
        return 1

    up_ko: dict = {}
    if args.upstream_ko and args.upstream_ko.exists():
        try:
            up_ko = load_json_no_duplicates(args.upstream_ko)
        except Exception as exc:
            warnings.append(f"업스트림 ko.json 로드 실패(en.json 폴백 사용): {exc}")

    # 1. Self-defects in ko.json (always ERROR)
    if ko.get("$schema") != en.get("$schema"):
        errors.append(f"$schema 불일치: {ko.get('$schema')!r} vs {en.get('$schema')!r}")

    for k, v in ko.items():
        if not isinstance(v, str):
            errors.append(f"{k}: 문자열이 아닌 값 ({type(v).__name__})")
            continue
        if k == "$schema":
            continue
        en_val = en.get(k)
        if not v.strip() and (not isinstance(en_val, str) or en_val.strip()):
            errors.append(f"{k}: 빈 문자열 값")
            continue
        for banned in find_banned_terms(v):
            errors.append(f"{k}: 금지 오역어 '{banned}' 포함 -> {v!r}")
        if not k.endswith(SENTENCE_KEY_SUFFIXES) and v.rstrip().endswith("하기"):
            errors.append(f"{k}: '~하기' 종결 표현 사용 -> {v!r}")

    # 2. Drift checks vs upstream en.json (ERROR in strict, WARNING in lenient)
    drift_sink = errors if strict else warnings

    missing = [k for k in en if k not in ko]
    extra = [k for k in ko if k not in en]
    if missing:
        sample = ", ".join(missing[:15]) + (" ..." if len(missing) > 15 else "")
        drift_sink.append(f"누락 키 {len(missing)}개: {sample}")
    if extra:
        sample = ", ".join(extra[:15]) + (" ..." if len(extra) > 15 else "")
        drift_sink.append(f"업스트림에서 삭제된 여분 키 {len(extra)}개: {sample}")

    en_common = [k for k in en if k in ko]
    ko_common = [k for k in ko if k in en]
    if en_common != ko_common:
        drift_sink.append("키 순서가 upstream en.json과 다릅니다.")

    broken_format: set[str] = set()
    for k in en_common:
        if k == "$schema":
            continue
        en_val = en[k]
        ko_val = ko[k]
        if not isinstance(en_val, str) or not isinstance(ko_val, str):
            continue
        ok, reasons = format_tokens_match(en_val, ko_val)
        if not ok:
            broken_format.add(k)
            drift_sink.append(f"{k}: {'; '.join(reasons)}")

    # 3. Merge in en.json key order if --out is given
    fallback_up_ko = 0
    fallback_en = 0
    if args.out:
        merged: dict[str, object] = {}
        for k, en_val in en.items():
            if k in ko and k not in broken_format and isinstance(ko[k], str):
                merged[k] = ko[k]
            else:
                cand = up_ko.get(k)
                if (
                    isinstance(cand, str)
                    and isinstance(en_val, str)
                    and format_tokens_match(en_val, cand)[0]
                    and not find_banned_terms(cand)
                    and not (not k.endswith(SENTENCE_KEY_SUFFIXES) and cand.rstrip().endswith("하기"))
                ):
                    merged[k] = cand
                    fallback_up_ko += 1
                else:
                    merged[k] = en_val
                    fallback_en += 1

        args.out.parent.mkdir(parents=True, exist_ok=True)
        out_text = json.dumps(merged, ensure_ascii=False, indent=2) + "\n"
        args.out.write_text(out_text, encoding="utf-8")

    # 4. Report results
    for w in warnings:
        emit_annotation("warning", w)
    for e in errors:
        emit_annotation("error", e)

    status = "FAILED" if errors else ("PASSED WITH WARNINGS" if warnings else "PASSED")
    summary_lines = [
        f"## i18n 검증 결과 ({args.mode} — {status})",
        f"- 업스트림 `en.json` 키: `{len(en)}` / 커스텀 `ko.json` 키: `{len(ko)}`",
        f"- 누락 키: `{len(missing)}` · 삭제(여분) 키: `{len(extra)}` · 포맷 불일치: `{len(broken_format)}`",
        f"- 오류: `{len(errors)}` · 경고: `{len(warnings)}`",
    ]
    if args.out and (fallback_up_ko or fallback_en):
        summary_lines.append(
            f"- 자동 보충: 공식 `ko.json` `{fallback_up_ko}`키 · `en.json` `{fallback_en}`키"
        )
    if missing:
        summary_lines.append("")
        summary_lines.append("<details><summary>누락 키 목록 (번역 필요)</summary>")
        summary_lines.append("")
        for k in missing[:100]:
            summary_lines.append(f"- `{k}`")
        if len(missing) > 100:
            summary_lines.append(f"- ... 외 {len(missing) - 100}개")
        summary_lines.append("</details>")

    summary_md = "\n".join(summary_lines) + "\n"
    print(summary_md)

    step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if step_summary:
        with open(step_summary, "a", encoding="utf-8") as sf:
            sf.write(summary_md)

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
