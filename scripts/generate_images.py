#!/usr/bin/env python3
"""Быстрая генерация 408 ролевых SVG-карточек (136 животных × самец/самка/детёныш).

Иконки животных: Microsoft Fluent Emoji Flat (MIT) через Iconify API.
Один раз скачиваются в кэш scripts/.icon_cache/fluent-emoji-flat/ и встраиваются
в готовые SVG-карточки assets/cards/<id>-<role>.svg.

Запуск:
    python scripts/generate_images.py
    python scripts/generate_images.py --refresh   # перекачать иконки из Iconify
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from custom_icons import CUSTOM_ICONS

ROOT = Path(__file__).resolve().parent.parent
LEXICON = ROOT / "data" / "lexicon.psv"
OUT_DIR = ROOT / "assets" / "cards"
CACHE_DIR = ROOT / "scripts" / ".icon_cache" / "fluent-emoji-flat"
MANIFEST = ROOT / "data" / "images_manifest.json"
PREVIEW = OUT_DIR / "preview.html"

ICON_SET = "fluent-emoji-flat"
ICON_SET_TITLE = "Microsoft Fluent Emoji Flat"
ICON_LICENSE = "MIT"
ICON_CDN = "https://api.iconify.design/fluent-emoji-flat.json?icons={slugs}"
ICON_PAGE = "https://icon-sets.iconify.design/fluent-emoji-flat/{slug}/"
ROLES = ("male", "female", "young")
ROLE_TITLES = {"male": "Самец", "female": "Самка", "young": "Детёныш"}

# Вид животного -> иконка Fluent Emoji Flat.
# Где в наборе есть подходящие ролевые варианты (бык/корова/телёнок, баран/овца,
# петух/курица/цыплёнок и т. п.), они заданы в ROLE_ICONS.
SPECIES_ICONS: dict[str, str] = {
    # --- Домашние животные (22) ---
    "alpaka": "llama",
    "buyvol": "water-buffalo",
    "verblyud": "two-hump-camel",
    "koza": "goat",
    "korova": "cow",
    "krolik": "rabbit",
    "lama": "llama",
    "loshad": "horse",
    "ovtsa": "ewe",
    "osyol": "donkey",
    "svinya": "pig",
    "severnyy_olen": "deer",
    "yak": "ox",
    "koshka": "cat",
    "krysa": "rat",
    "morskaya_svinka": "custom:guinea-pig",
    "mysh": "mouse",
    "sobaka": "dog",
    "homyak": "custom:hamster",
    "horyok": "otter",
    "shinshilla": "mouse",
    "pchela": "honeybee",
    # --- Дикие звери (44) ---
    "yozh": "hedgehog",
    "barsuk": "badger",
    "belka": "chipmunk",
    "belyy_medved": "custom:polar-bear",
    "bobr": "beaver",
    "burunduk": "chipmunk",
    "volk": "custom:wolf",
    "vydra": "otter",
    "dikobraz": "hedgehog",
    "enot": "custom:raccoon",
    "zayats": "rabbit",
    "kaban": "boar",
    "kosulya": "deer",
    "krot": "mouse",
    "kunica": "otter",
    "letuchaya_mysh": "bat",
    "lisa": "custom:fox",
    "los": "moose",
    "medved": "custom:bear",
    "olen": "deer",
    "pesets": "custom:arctic-fox",
    "rys": "cat",
    "sobol": "otter",
    "surok": "chipmunk",
    "suslik": "chipmunk",
    "begemot": "hippopotamus",
    "bizon": "bison",
    "gepard": "leopard",
    "giena": "custom:hyena",
    "zhiraf": "giraffe",
    "zebra": "zebra",
    "zubr": "bison",
    "kenguru": "kangaroo",
    "koala": "custom:koala",
    "lev": "custom:lion",
    "leopard": "leopard",
    "nosorog": "rhinoceros",
    "obizyana": "monkey",
    "panda": "custom:panda",
    "puma": "black-cat",
    "saygak": "deer",
    "slon": "elephant",
    "tigr": "tiger",
    "shakal": "custom:jackal",
    # --- Птицы (45) ---
    "volnistyy_popugay": "parrot",
    "golub": "dove",
    "gus": "goose",
    "indeyka": "turkey",
    "kanareyka": "bird",
    "kurica": "chicken",
    "pavlin": "peacock",
    "perepyolka": "bird",
    "straus": "dodo",
    "utka": "duck",
    "fazan": "peacock",
    "cesarka": "chicken",
    "aist": "goose",
    "vorobey": "bird",
    "voron": "blackbird",
    "vorona": "blackbird",
    "galka": "blackbird",
    "gluhar": "turkey",
    "grach": "blackbird",
    "drozd": "bird",
    "dyatel": "bird",
    "zhavoronok": "bird",
    "zhuravl": "flamingo",
    "zyablik": "bird",
    "kukushka": "bird",
    "lastochka": "blackbird",
    "lebed": "swan",
    "oryol": "eagle",
    "pelikan": "goose",
    "pingvin": "custom:penguin",
    "sinica": "bird",
    "skvorec": "blackbird",
    "snegir": "bird",
    "sova": "custom:owl",
    "sokol": "eagle",
    "solovey": "bird",
    "soroka": "blackbird",
    "teterev": "turkey",
    "filin": "custom:eagle-owl",
    "flamingo": "flamingo",
    "tsaplya": "flamingo",
    "chayka": "dove",
    "chizh": "bird",
    "schegol": "bird",
    "yastreb": "eagle",
    # --- Водный мир (25) ---
    "delfin": "dolphin",
    "kalan": "otter",
    "kit": "spouting-whale",
    "kosatka": "whale",
    "morzh": "seal",
    "morskoy_kotik": "seal",
    "tyulen": "seal",
    "akula": "shark",
    "morskoy_konyok": "custom:seahorse",
    "som": "fish",
    "schuka": "fish",
    "krab": "crab",
    "krevetka": "shrimp",
    "meduza": "jellyfish",
    "morskaya_zvezda": "custom:starfish",
    "omar": "lobster",
    "osmynog": "octopus",
    "rak": "lobster",
    "zhaba": "custom:toad",
    "zmeya": "snake",
    "krokodil": "crocodile",
    "lyagushka": "custom:frog",
    "triton": "lizard",
    "uzh": "snake",
    "cherepaha": "turtle",
}

# Точечные ролевые варианты внутри вида (если в наборе есть отдельные иконки).
ROLE_ICONS: dict[str, dict[str, str]] = {
    # Только иконки «в полный рост, вид сбоку» (без мордочек-эмодзи).
    "korova": {"male": "ox", "female": "cow"},
    "ovtsa": {"male": "ram", "female": "ewe"},
    "kurica": {"male": "rooster", "female": "chicken", "young": "baby-chick"},
}

# Размер иконки вида (относительно базовых 162 px): крупные птицы/звери больше,
# мелкие — меньше. Это «условный рост» для наглядности, не строгая шкала.
SPECIES_SIZE: dict[str, float] = {
    # птицы
    "straus": 1.06, "pavlin": 1.0, "indeyka": 1.0, "gluhar": 0.98, "gus": 0.98,
    "lebed": 1.04, "aist": 1.0, "zhuravl": 1.0, "pelikan": 1.0, "flamingo": 0.98,
    "tsaplya": 0.98, "oryol": 1.02, "filin": 0.98, "sova": 0.94, "sokol": 0.94,
    "yastreb": 0.94, "voron": 0.96, "vorona": 0.96, "soroka": 0.94, "grach": 0.92,
    "galka": 0.9, "skvorec": 0.9, "pingvin": 0.96, "utka": 0.94, "chayka": 0.94,
    "kurica": 0.94, "cesarka": 0.92, "fazan": 0.96, "teterev": 0.92, "golub": 0.9,
    "volnistyy_popugay": 0.86, "dyatel": 0.86, "drozd": 0.86, "kukushka": 0.86,
    "lastochka": 0.82, "zhavoronok": 0.8, "zyablik": 0.8, "schegol": 0.8,
    "snegir": 0.82, "perepyolka": 0.8, "solovey": 0.8, "sinica": 0.78,
    "chizh": 0.78, "vorobey": 0.78, "kanareyka": 0.78,
    # звери и водный мир
    "kit": 1.04, "akula": 1.04, "slon": 1.04, "zhiraf": 1.02, "los": 1.02,
    "begemot": 1.02, "nosorog": 1.02, "belyy_medved": 1.02, "krokodil": 1.0,
    "verblyud": 1.0, "loshad": 1.0, "korova": 1.0, "buyvol": 1.0, "bizon": 1.0,
    "zubr": 1.0, "yak": 1.0, "morzh": 1.0, "kosatka": 1.0, "delfin": 0.96,
    "tyulen": 0.95, "morskoy_kotik": 0.93, "kalan": 0.94, "vydra": 0.92,
    "kenguru": 1.0, "lev": 1.0, "tigr": 1.0, "medved": 1.0, "olen": 1.0,
    "sobol": 0.9, "kunica": 0.9, "horyok": 0.9, "shinshilla": 0.9, "krot": 0.88,
    "morskaya_svinka": 0.92, "homyak": 0.88, "suslik": 0.86, "surok": 0.92,
    "krysa": 0.9, "mysh": 0.86, "pchela": 0.84, "letuchaya_mysh": 0.9,
    "morskoy_konyok": 0.86, "morskaya_zvezda": 0.84, "krevetka": 0.84,
    "krab": 0.9, "rak": 0.9, "omar": 0.92, "zhaba": 0.9, "lyagushka": 0.9,
    "triton": 0.88, "uzh": 0.9, "zmeya": 0.94, "cherepaha": 0.94,
}

# Доля размера иконки для роли: самец — 100 %, самка — 90 %, детёныш — 62 %.
# Плюс цвет фона (голубой / розовый / жёлтый) и бейдж роли — отличие есть у всех видов.
ROLE_SIZE = {"male": 1.0, "female": 0.9, "young": 0.62}

# Вариации облика для видов, которым досталась одна и та же базовая иконка:
# filter — CSS-фильтр (оттенок/насыщенность/яркость), flip — отзеркалить, sx/sy — растянуть.
# Это не биологическая точность, а быстрый способ визуально развести похожие карточки.
STYLES: dict[str, dict] = {
    # --- певчие птицы на базе bird ---
    "vorobey": {"filter": "hue-rotate(35deg) saturate(0.58) brightness(0.92)"},          # воробей: буро-серый
    "snegir": {"filter": "hue-rotate(22deg) saturate(1.12) brightness(1.0)"},            # снегирь: красный
    "sinica": {"filter": "hue-rotate(225deg) saturate(1.0) brightness(1.02)"},           # синица: синяя
    "chizh": {"filter": "hue-rotate(100deg) saturate(0.9) brightness(1.03)"},            # чиж: жёлто-зелёный
    "schegol": {"filter": "hue-rotate(50deg) saturate(1.05) brightness(1.0)", "flip": True},   # щегол: оранжево-жёлтый
    "zyablik": {"filter": "hue-rotate(36deg) saturate(0.95) brightness(0.98)", "flip": True},  # зяблик: каштановый
    "drozd": {"filter": "hue-rotate(65deg) saturate(0.42) brightness(0.86)", "flip": True},    # дрозд: оливково-бурый
    "dyatel": {"filter": "saturate(0.16) brightness(0.74) hue-rotate(10deg)", "flip": True},   # дятел: тёмно-серый
    "zhavoronok": {"filter": "hue-rotate(45deg) saturate(0.5) brightness(1.12)", "flip": True},  # жаворонок: песочный
    "kukushka": {"filter": "saturate(0.12) brightness(0.9) hue-rotate(10deg)"},          # кукушка: серый
    "perepyolka": {"filter": "hue-rotate(50deg) saturate(0.42) brightness(1.05)"},       # перепёлка: бежево-бурый
    "solovey": {"filter": "hue-rotate(35deg) saturate(0.48) brightness(0.8)", "flip": True},   # соловей: тёмно-бурый
    "kanareyka": {"filter": "hue-rotate(68deg) saturate(1.3) brightness(1.12)", "flip": True}, # канарейка: ярко-жёлтая
    # --- чёрные/тёмные птицы на базе blackbird ---
    "voron": {"filter": "hue-rotate(0deg) saturate(0.25) brightness(0.6)"},              # ворон: иссиня-чёрный
    "vorona": {"filter": "hue-rotate(15deg) saturate(0.35) brightness(0.78)", "flip": True},   # ворона: тёмно-серая
    "galka": {"filter": "hue-rotate(310deg) saturate(0.45) brightness(0.95)"},           # галка: серо-синяя
    "grach": {"filter": "hue-rotate(215deg) saturate(0.3) brightness(0.68)", "flip": True},   # грач: чёрный с зеленцой
    "skvorec": {"filter": "hue-rotate(12deg) saturate(0.95) brightness(0.9)"},           # скворец: тёмный с фиолетовым отливом
    "soroka": {"filter": "saturate(0.18) brightness(1.28)", "flip": True},               # сорока: светло-серая
    "lastochka": {"filter": "hue-rotate(330deg) saturate(0.7) brightness(0.78)"},        # ласточка: тёмно-синяя
    # --- голуби/чайки, гуси, журавли, фазаны, тетерева, совы, орлы ---
    "golub": {},                                                                          # голубь: белый
    "chayka": {"filter": "hue-rotate(190deg) saturate(0.85) brightness(1.02)", "flip": True},   # чайка: бело-голубая
    "gus": {},                                                                            # гусь: бурый
    "aist": {"filter": "saturate(0.15) brightness(1.28)"},                               # аист: белый с рыжим клювом
    "pelikan": {"filter": "hue-rotate(25deg) saturate(0.62) brightness(1.08)", "flip": True},   # пеликан: светло-бурый
    "flamingo": {},                                                                       # фламинго: розовый
    "zhuravl": {"filter": "saturate(0.16) brightness(1.08)", "flip": True},              # журавль: серо-белый
    "tsaplya": {"filter": "hue-rotate(245deg) saturate(0.4) brightness(0.85)"},          # цапля: сизо-серая
    "pavlin": {},                                                                         # павлин: сине-зелёный
    "fazan": {"filter": "hue-rotate(300deg) saturate(0.95) brightness(0.98)", "flip": True},   # фазан: золотисто-пёстрый
    "indeyka": {},                                                                        # индейка: бурая
    "gluhar": {"filter": "saturate(0.35) brightness(0.58)", "flip": True},               # глухарь: тёмный
    "teterev": {"filter": "hue-rotate(190deg) saturate(0.5) brightness(0.82)"},          # тетерев: чёрно-сизый
    "sova": {},                                                                           # сова: бурая
    "filin": {"flip": True},                                                              # филин: авторская иконка, вид сбоку
    "oryol": {},                                                                          # орёл: бурый
    "sokol": {"filter": "saturate(0.2) brightness(0.82)", "flip": True},                 # сокол: серый
    "yastreb": {"filter": "hue-rotate(15deg) saturate(0.78) brightness(1.08)", "flip": True},  # ястреб: светло-бурый
    # --- верблюдовые, олени, лисы, волки, кошки, бизоны, ежи, зайцы, грызуны, киты/тюлени, рыбы, амфибии ---
    "alpaka": {"filter": "saturate(0.85) brightness(1.06)", "flip": True},
    "severnyy_olen": {"filter": "hue-rotate(15deg) saturate(0.48) brightness(0.95)"},
    "olen": {},
    "kosulya": {"filter": "hue-rotate(25deg) saturate(1.12) brightness(1.05)", "flip": True},
    "saygak": {"filter": "hue-rotate(40deg) saturate(0.55) brightness(1.1)"},
    "lisa": {},
    "pesets": {"flip": True},
    "volk": {},
    "giena": {"flip": True},
    "shakal": {"flip": True},
    "koshka": {},
    "rys": {"filter": "saturate(0.3) brightness(0.92)", "flip": True},
    "leopard": {},
    "gepard": {"filter": "hue-rotate(25deg) saturate(1.15) brightness(1.08)", "flip": True},
    "bizon": {},
    "zubr": {"filter": "saturate(0.55) brightness(0.9) hue-rotate(10deg)", "flip": True},
    "yozh": {},
    "dikobraz": {"filter": "hue-rotate(25deg) saturate(0.68) brightness(0.9)", "flip": True},
    "krolik": {},
    "zayats": {"filter": "saturate(0.45) brightness(0.95) hue-rotate(15deg)", "flip": True},
    "belka": {"filter": "hue-rotate(25deg) saturate(1.1) brightness(1.05)"},
    "burunduk": {},
    "surok": {"filter": "hue-rotate(15deg) saturate(0.52) brightness(0.86)", "flip": True},
    "homyak": {},
    "morskaya_svinka": {"flip": True},
    "suslik": {"filter": "saturate(0.72) brightness(1.08)", "flip": True},
    "mysh": {},
    "shinshilla": {"filter": "saturate(0.1) brightness(1.22)"},
    "krot": {"filter": "saturate(0.3) brightness(0.55)", "flip": True},
    "vydra": {},
    "kalan": {"filter": "saturate(0.55) brightness(1.18)", "flip": True},
    "horyok": {"filter": "hue-rotate(35deg) saturate(1.15) brightness(1.08)"},
    "kunica": {"filter": "hue-rotate(18deg) saturate(0.85) brightness(0.9)", "flip": True},
    "sobol": {"filter": "saturate(0.25) brightness(0.62)"},
    "tyulen": {},
    "morzh": {"filter": "hue-rotate(20deg) saturate(0.85) brightness(0.95)", "flip": True},
    "morskoy_kotik": {"filter": "hue-rotate(195deg) saturate(0.5) brightness(0.82)"},
    "som": {"filter": "saturate(0.35) brightness(0.85)"},
    "schuka": {"filter": "hue-rotate(75deg) saturate(0.9) brightness(0.95)", "sx": 1.28, "sy": 0.8},
    "lyagushka": {},
    "zhaba": {"flip": True},
    "zmeya": {},
    "uzh": {"filter": "hue-rotate(35deg) saturate(0.6) brightness(0.9)", "flip": True},
    "omar": {},
    "rak": {"filter": "hue-rotate(190deg) saturate(0.55) brightness(0.8)", "flip": True},
}

THEMES = {
    "male": {
        "bg1": "#EAF3FF", "bg2": "#C9E0FF", "border": "#8BB7F2",
        "plate": "#FFFFFF", "accent": "#2563EB", "title": "Самец",
    },
    "female": {
        "bg1": "#FFECF5", "bg2": "#FFD1E6", "border": "#F29BC6",
        "plate": "#FFFFFF", "accent": "#DB2777", "title": "Самка",
    },
    "young": {
        "bg1": "#FFF7DC", "bg2": "#FFE6A8", "border": "#F1C64B",
        "plate": "#FFFFFF", "accent": "#D9840B", "title": "Детёныш",
    },
}

SVG_RE = re.compile(r"<svg[^>]*>(.*)</svg>\s*$", re.S)


def load_lexicon() -> list[dict]:
    with LEXICON.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="|"))
    if not rows:
        raise SystemExit("lexicon.psv пуст")
    return rows


def ensure_icons(slugs: list[str], refresh: bool = False) -> None:
    """Качает недостающие иконки одним batch-запросом на каждые 40 штук (лимиты Iconify)."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    missing = [s for s in slugs if refresh or not (CACHE_DIR / f"{s}.svg").exists()]
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
        "Accept": "application/json,*/*;q=0.8",
    }
    for i in range(0, len(missing), 40):
        chunk = missing[i:i + 40]
        url = ICON_CDN.format(slugs=urllib.parse.quote(",".join(chunk), safe=",-"))
        last_err: Exception | None = None
        for attempt in range(4):
            try:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=40) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                icons = data.get("icons") or {}
                not_found = data.get("not_found") or []
                if not_found:
                    raise RuntimeError(f"Iconify не знает иконки: {not_found}")
                for slug in chunk:
                    item = icons.get(slug)
                    if not item or "body" not in item:
                        raise RuntimeError(f"Iconify не вернул body для {slug}")
                    w = item.get("width", 32)
                    h = item.get("height", 32)
                    svg = (
                        '<svg xmlns="http://www.w3.org/2000/svg" width="1em" height="1em" '
                        f'viewBox="0 0 {w} {h}">{item["body"]}</svg>'
                    )
                    (CACHE_DIR / f"{slug}.svg").write_text(svg, encoding="utf-8")
                last_err = None
                break
            except Exception as exc:  # noqa: BLE001
                last_err = exc
                if "429" in str(exc) or "Too Many" in str(exc):
                    time.sleep(3 * (attempt + 1))
                    continue
                break
        if last_err is not None:
            raise last_err


def parse_icon(svg: str, slug: str) -> tuple[str, float, float]:
    m = SVG_RE.search(svg.strip())
    if not m:
        raise RuntimeError(f"Не удалось разобрать SVG иконки {slug}")
    inner = m.group(1).strip()
    vm = re.search(r'viewBox="([^"]+)"', svg)
    if not vm:
        raise RuntimeError(f"Нет viewBox у {slug}")
    parts = vm.group(1).replace(",", " ").split()
    if len(parts) != 4:
        raise RuntimeError(f"Странный viewBox у {slug}: {vm.group(1)}")
    x0, y0, w, h = (float(p) for p in parts)
    if x0 != 0 or y0 != 0:
        raise RuntimeError(f"Ненулевое начало viewBox у {slug}: {vm.group(1)}")
    return inner, w, h


def build_card(card: dict, role: str, slug: str, icon: tuple[str, float, float]) -> str:
    inner, iw, ih = icon
    th = THEMES[role]
    cid = card["id"]
    title = card["title"]
    role_title = ROLE_TITLES[role]
    word = card.get(f"{role}_word") or role_title
    aria = f"{title} — {role_title.lower()}: {word}"
    title_esc = html.escape(aria)

    species_scale = SPECIES_SIZE.get(cid, 1.0)
    icon_size = 162.0 * species_scale * ROLE_SIZE[role]
    if role == "young":
        plate_r = 84
        plate_y = 138
        icon_cx, icon_cy = 128, 138
        badge = f"""
  <g transform="rotate(6 212 48)">
    <circle cx="212" cy="48" r="34" fill="#FFFFFF" stroke="{th['accent']}" stroke-width="4"/>
  </g>
  <g transform="translate(190 26) rotate(6 22 22) scale(1.375)">
    {BOTTLE_INNER}
  </g>"""
    else:
        plate_r = 90
        plate_y = 136
        icon_cx, icon_cy = 128, 136
        sign_inner = MALE_INNER if role == "male" else FEMALE_INNER
        badge = f"""
  <g transform="rotate(7 211 48)">
    <rect x="178" y="15" width="66" height="66" rx="19" fill="#FFFFFF" opacity=".96"/>
    <g transform="translate(185 22) scale(1.625)">
      {sign_inner}
    </g>
  </g>"""

    st = STYLES.get(cid, {})
    sx = float(st.get("sx", 1.0))
    sy = float(st.get("sy", 1.0))
    scale_x = icon_size / max(iw, ih) * sx
    scale_y = icon_size / max(iw, ih) * sy
    # Зеркалим вокруг центра иконки (координаты внутри viewBox 0..iw / 0..ih).
    inner_tf = f"translate({iw} 0) scale(-1 1)" if st.get("flip") else ""
    style_attr = f' style="filter:{st["filter"]}"' if st.get("filter") else ""
    icon_body = f'<g transform="{inner_tf}">{inner}</g>' if inner_tf else inner
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256" role="img" aria-label="{title_esc}">
  <title>{title_esc}</title>
  <!-- Сгенерировано scripts/generate_images.py; иконка: {ICON_SET_TITLE} ({ICON_LICENSE}), slug={slug} -->
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{th['bg1']}"/>
      <stop offset="1" stop-color="{th['bg2']}"/>
    </linearGradient>
  </defs>
  <rect x="5" y="5" width="246" height="246" rx="48" fill="url(#bg)" stroke="{th['border']}" stroke-width="6"/>
  <circle cx="46" cy="48" r="22" fill="#FFFFFF" opacity=".30"/>
  <circle cx="36" cy="198" r="12" fill="#FFFFFF" opacity=".24"/>
  <circle cx="214" cy="218" r="17" fill="#FFFFFF" opacity=".24"/>
  <circle cx="128" cy="{plate_y}" r="{plate_r}" fill="{th['plate']}" opacity=".93"/>
  <circle cx="128" cy="{plate_y}" r="{plate_r}" fill="none" stroke="{th['border']}" stroke-opacity=".55" stroke-width="3"/>
  <g transform="translate({icon_cx} {icon_cy}) scale({scale_x:.4f} {scale_y:.4f}) translate(-{iw / 2:g} -{ih / 2:g})"{style_attr}>
    {icon_body}
  </g>{badge}
</svg>
"""


MALE_INNER = ""
FEMALE_INNER = ""
BOTTLE_INNER = ""
# (Значения-заглушки; в main() подставляются реальные body иконок Fluent Emoji Flat.)


def main() -> int:
    global MALE_INNER, FEMALE_INNER, BOTTLE_INNER
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="перекачать иконки из Iconify, игнорируя кэш")
    args = parser.parse_args()

    cards = load_lexicon()
    ids = [c["id"] for c in cards]
    missing_map = [cid for cid in ids if cid not in SPECIES_ICONS]
    if missing_map:
        raise SystemExit(f"Нет иконок в SPECIES_ICONS для: {missing_map}")

    # Собираем все нужные slug'и: обычные иконки качаем из Fluent Emoji Flat один раз,
    # авторские (custom:*) берём из scripts/custom_icons.py.
    custom_prefix = "custom:"
    custom_source_url = "https://github.com/sunpole/uFauna/blob/main/scripts/custom_icons.py"
    needed: set[str] = set()
    for cid in ids:
        needed.add(SPECIES_ICONS[cid])
        for r in ROLES:
            needed.add(ROLE_ICONS.get(cid, {}).get(r, SPECIES_ICONS[cid]))
    needed.update({"male-sign", "female-sign", "baby-bottle"})

    fluent_needed = sorted(s for s in needed if not s.startswith(custom_prefix))
    custom_needed = sorted(s.split(":", 1)[1] for s in needed if s.startswith(custom_prefix))
    unknown_custom = [n for n in custom_needed if n not in CUSTOM_ICONS]
    if unknown_custom:
        print(f"Нет авторских иконок в scripts/custom_icons.py: {unknown_custom}", file=sys.stderr)
        return 1

    try:
        ensure_icons(fluent_needed, refresh=args.refresh)
    except Exception as exc:  # noqa: BLE001
        print(f"Не удалось скачать иконки: {exc}", file=sys.stderr)
        return 1

    inners: dict[str, tuple[str, float, float]] = {}
    for slug in fluent_needed:
        inners[slug] = parse_icon((CACHE_DIR / f"{slug}.svg").read_text(encoding="utf-8"), slug)
    for name in custom_needed:
        cw, ch, cbody = CUSTOM_ICONS[name]
        inners[custom_prefix + name] = (cbody, float(cw), float(ch))

    MALE_INNER = inners["male-sign"][0]
    FEMALE_INNER = inners["female-sign"][0]
    BOTTLE_INNER = inners["baby-bottle"][0]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {
        "meta": {
            "schemaVersion": "1.0.0",
            "generator": "scripts/generate_images.py",
            "iconSet": ICON_SET,
            "iconSetTitle": ICON_SET_TITLE,
            "iconLicense": ICON_LICENSE,
            "iconSource": "https://icon-sets.iconify.design/fluent-emoji-flat/",
            "customIconSet": "uFauna custom (scripts/custom_icons.py, MIT)",
            "customIcons": custom_needed,
            "canvas": "256x256 SVG",
            "roles": list(ROLES),
            "counts": {"cards": len(cards), "roles": len(cards) * len(ROLES)},
            "note": "Детские схематичные ролевые карточки: иконка вида в полный рост (вид сбоку) + отличия ролей у всех видов: самец — голубой фон, бейдж ♂ и 100 % размера; самка — розовый фон, бейдж ♀ и 90 %; детёныш — жёлтый фон, бутылочка и 62 %. Размер иконки вида условно отражает рост (крупные птицы/звери больше, мелкие меньше). Для видов, где Fluent Emoji Flat даёт только «мордочку»/вид спереди (волк, лиса, медведь, лев, коала, панда, хомяк, лягушка, сова, пингвин и др.), используются авторские SVG-иконки uFauna в полный рост сбоку (scripts/custom_icons.py, MIT). Не фотографии; для строгой биологической точности замените файлы в assets/cards/.",
        },
        "cards": {},
    }
    written = 0
    for card in cards:
        cid = card["id"]
        card_entry = {"id": cid, "title": card["title"], "roles": {}}
        for role in ROLES:
            slug = ROLE_ICONS.get(cid, {}).get(role, SPECIES_ICONS[cid])
            svg = build_card(card, role, slug, inners[slug])
            rel = f"assets/cards/{cid}-{role}.svg"
            (ROOT / rel).parent.mkdir(parents=True, exist_ok=True)
            (ROOT / rel).write_text(svg, encoding="utf-8", newline="\n")
            written += 1
            if slug.startswith(custom_prefix):
                icon_id = f"uFauna:custom-{slug.split(':', 1)[1]}"
                icon_src = custom_source_url
            else:
                icon_id = f"{ICON_SET}:{slug}"
                icon_src = ICON_PAGE.format(slug=slug)
            card_entry["roles"][role] = {
                "file": rel,
                "icon": icon_id,
                "iconSourceUrl": icon_src,
            }
        manifest["cards"][cid] = card_entry

    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    # HTML-превью всех 408 карточек (открывается с сервера: /assets/cards/preview.html или как файл).
    rows_html = []
    for card in cards:
        cid = card["id"]
        cells = []
        for role in ROLES:
            r = card
            word = card.get(f"{role}_word", "")
            cells.append(
                f'<figure class="cell cell--{role}">'
                f'<img src="{cid}-{role}.svg" width="128" height="128" alt="{html.escape(card["title"])} — {ROLE_TITLES[role]}" loading="lazy">'
                f'<figcaption><b>{ROLE_TITLES[role]}</b><span>{html.escape(word)}</span></figcaption></figure>'
            )
        rows_html.append(
            f'<section class="row" data-id="{cid}"><h2>{html.escape(card["title"])}</h2>'
            f'<div class="cells">{"".join(cells)}</div></section>'
        )
    preview_html = f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>408 карточек — превью</title>
<style>
  :root {{ color-scheme: light; }}
  body {{ margin: 0; padding: 24px; font-family: system-ui, "Segoe UI", sans-serif; background: #F7F2E8; color: #1F2A30; }}
  h1 {{ font-size: 22px; margin: 0 0 4px; }}
  .sub {{ margin: 0 0 20px; color: #6C7A82; font-size: 14px; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(430px, 1fr)); gap: 14px; }}
  .row {{ background: #FFFDF9; border: 1px solid #E6DCCB; border-radius: 18px; padding: 12px 14px 14px; }}
  .row h2 {{ font-size: 17px; margin: 0 0 10px; }}
  .cells {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }}
  .cell {{ margin: 0; display: flex; flex-direction: column; align-items: center; gap: 4px; min-width: 0; }}
  .cell img {{ width: 100%; max-width: 128px; height: auto; aspect-ratio: 1; border-radius: 20px; display: block; }}
  .cell figcaption {{ display: flex; flex-direction: column; align-items: center; font-size: 11px; line-height: 1.2; text-align: center; }}
  .cell figcaption b {{ font-size: 10px; text-transform: uppercase; letter-spacing: .06em; }}
  .cell--male figcaption b {{ color: #2563EB; }} .cell--female figcaption b {{ color: #DB2777; }} .cell--young figcaption b {{ color: #C97A00; }}
  .cell figcaption span {{ font-size: 13px; font-weight: 650; }}
</style></head>
<body>
<h1>Животные: самец, самка, детёныш — 408 карточек</h1>
<p class="sub">136 видов × 3 роли. Иконки: Microsoft Fluent Emoji Flat (MIT) + авторские SVG uFauna для видов без подходящего эмодзи (scripts/custom_icons.py, MIT). Сгенерировано scripts/generate_images.py.</p>
<div class="grid">
{''.join(rows_html)}
</div>
</body></html>
"""
    PREVIEW.write_text(preview_html, encoding="utf-8", newline="\n")

    # Контроль полноты и уникальности.
    expected = {f"{cid}-{role}.svg" for cid in ids for role in ROLES}
    actual = {p.name for p in OUT_DIR.glob("*.svg")}
    missing = sorted(expected - actual)
    extra = sorted(actual - expected)
    empty = [p.name for p in OUT_DIR.glob("*.svg") if p.stat().st_size < 500]
    if missing or extra or empty:
        print(f"Проверка не пройдена: missing={missing[:5]} extra={extra[:5]} empty={empty[:5]}", file=sys.stderr)
        return 1
    used_all = {v for v in SPECIES_ICONS.values()} | {s for d in ROLE_ICONS.values() for s in d.values()}
    used_fluent = {s for s in used_all if not s.startswith(custom_prefix)}
    print(f"OK: {written} SVG-карточек ({len(cards)} видов × 3 роли) -> {OUT_DIR.relative_to(ROOT)}")
    print(f"Иконок использовано: Fluent Emoji Flat {len(used_fluent)}, авторских uFauna {len(custom_needed)} ({', '.join(custom_needed)})")
    print(f"Манифест: {MANIFEST.relative_to(ROOT)}; превью: {PREVIEW.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
