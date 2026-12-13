"""ペルソナの基本情報（統計データにもとづく属性）を生成するモジュール。

元プロジェクト personaSystem.py の各 Generator クラスを、
Web アプリから呼び出しやすい形に整理したものです。
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass, field, asdict
from pathlib import Path

# data フォルダの場所（このファイルの1つ上の階層/data）
DATA_DIR = Path(__file__).resolve().parent.parent / "data"

GENDER_LABELS = {"male": "男性", "female": "女性"}


def format_age_range(age_range: str) -> str:
    """"~19" → "19歳以下"、"20~30" → "20〜30歳"、"70~" → "70歳以上" のような表示用の文字列。"""
    low, _, high = age_range.partition("~")
    if not low:
        return f"{high}歳以下"
    if not high:
        return f"{low}歳以上"
    return f"{low}〜{high}歳"


def _load_json(filename: str) -> dict:
    with open(DATA_DIR / filename, encoding="utf-8") as f:
        return json.load(f)


def _pick_decade_value(table: list[dict], rng: random.Random) -> int:
    """{"range": 160, "rate": 0.49} 形式の表から10刻みの帯を重み付き抽選し、1の位を足す。"""
    ranges = [item["range"] for item in table]
    rates = [item["rate"] for item in table]
    base = rng.choices(ranges, weights=rates, k=1)[0]
    return base + rng.randint(0, 9)


class HeightGenerator:
    def __init__(self, gender: str):
        data = _load_json("height.json")
        self.table = data["mheight"] if gender == "male" else data["fheight"]

    def generate(self, rng: random.Random) -> int:
        return _pick_decade_value(self.table, rng)


class WeightGenerator:
    def __init__(self, gender: str):
        data = _load_json("weight.json")
        self.table = data["mweight"] if gender == "male" else data["fweight"]

    def generate(self, rng: random.Random) -> int:
        return _pick_decade_value(self.table, rng)


class FamilyGenerator:
    def __init__(self):
        self.table = _load_json("family.json")["kazoku"]

    def generate(self, rng: random.Random) -> str:
        types = [item["type"] for item in self.table]
        rates = [item["rate"] for item in self.table]
        return rng.choices(types, weights=rates, k=1)[0]


class AgeGenerator:
    def __init__(self):
        self.table = _load_json("age.json")["age"]

    @property
    def age_ranges(self) -> list[str]:
        return [entry["range"] for entry in self.table]

    def generate(self, rng: random.Random, media_count: int = 3,
                 age_range: str | None = None) -> tuple[str, list[str]]:
        """年齢層と、その年齢層でよく使われるメディアを重複なしで抽選する。"""
        if age_range:
            entry = next(e for e in self.table if e["range"] == age_range)
        else:
            entry = rng.choice(self.table)

        pool = {m["type"]: m["rate"] for m in entry.get("media", [])}
        selected: list[str] = []
        while pool and len(selected) < media_count:
            choice = rng.choices(list(pool), weights=list(pool.values()), k=1)[0]
            selected.append(choice)
            del pool[choice]  # 一度選ばれたものは候補から外す（重複なし）
        return entry["range"], selected


@dataclass
class BasicPersona:
    gender: str
    age_range: str
    height_cm: int
    weight_kg: int
    family: str
    media: list[str] = field(default_factory=list)

    @property
    def gender_label(self) -> str:
        return GENDER_LABELS.get(self.gender, self.gender)

    @property
    def age_label(self) -> str:
        return format_age_range(self.age_range)

    @property
    def bmi(self) -> float:
        return round(self.weight_kg / (self.height_cm / 100) ** 2, 1)

    def as_dict(self) -> dict:
        d = asdict(self)
        d["bmi"] = self.bmi
        return d

    def to_prompt_text(self) -> str:
        """AI に渡すための箇条書きテキスト。"""
        return "\n".join([
            f"- 性別: {self.gender_label}",
            f"- 年齢層: {self.age_label}",
            f"- 身長: {self.height_cm} cm",
            f"- 体重: {self.weight_kg} kg（BMI {self.bmi}）",
            f"- 家族構成: {self.family}",
            f"- よく利用するメディア: {'、'.join(self.media)}",
        ])


def age_ranges() -> list[str]:
    return AgeGenerator().age_ranges


def generate_basic_persona(gender: str | None = None, age_range: str | None = None,
                           media_count: int = 3, seed: int | None = None) -> BasicPersona:
    """基本情報をまとめて生成する。gender / age_range が None ならランダム。"""
    rng = random.Random(seed)
    if gender not in GENDER_LABELS:
        gender = rng.choice(list(GENDER_LABELS))

    age, media = AgeGenerator().generate(rng, media_count=media_count, age_range=age_range)
    return BasicPersona(
        gender=gender,
        age_range=age,
        height_cm=HeightGenerator(gender).generate(rng),
        weight_kg=WeightGenerator(gender).generate(rng),
        family=FamilyGenerator().generate(rng),
        media=media,
    )