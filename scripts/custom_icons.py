#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Авторские SVG-иконки uFauna для видов, у которых эмодзи-набор даёт только «мордочку»
или вид спереди: волк, лиса, медведь, лев, коала, панда, хомяк, лягушка, сова, пингвин и др.

Все иконки — в полный рост, вид сбоку (или естественный полный силуэт для звезды/конька),
в детском плоском стиле, viewBox 0 0 64 64. Лицензия проекта (MIT), внешние источники не используются.

Экспортирует CUSTOM_ICONS: slug -> (width, height, inner_svg_body).
"""
from __future__ import annotations

CUSTOM_ICONS: dict[str, tuple[int, int, str]] = {}
W = H = 64


def _add(slug: str, body: str) -> None:
    CUSTOM_ICONS[slug] = (W, H, body.strip())


# =====================================================================
#  Псовые (вид сбоку, стоят на четырёх лапах): волк, лиса, песец, шакал, гиена
# =====================================================================
def canid(
    main: str, dark: str, belly: str, paw: str, ear_inner: str,
    *,
    tail: str,
    ear_front: str | None = None,
    ear_back: str | None = None,
    snout_extra: str = "",
    body_extra: str = "",
    stroke: str | None = None,
    clip_id: str = "",
) -> str:
    st = f' stroke="{stroke}" stroke-width="1" stroke-linejoin="round"' if stroke else ""
    ear_back_svg = ear_back or f'<path d="M22 23 L21 13 L27.5 20 Z" fill="{dark}"{st}/>'
    ear_front_svg = ear_front or (
        f'<path d="M15.5 24 L13.5 11 L22 19 Z" fill="{main}"{st}/>'
        f'<path d="M16.6 21.8 L15.3 14.4 L20.2 19.2 Z" fill="{ear_inner}"/>'
    )
    return f"""
  {tail}
  <rect x="41" y="39.5" width="6.4" height="14.5" rx="3.2" fill="{dark}"{st}/>
  <rect x="40" y="50.5" width="8.2" height="4.6" rx="2.3" fill="{dark}"{st}/>
  <rect x="23.5" y="40" width="6" height="14" rx="3" fill="{dark}"{st}/>
  <rect x="22.5" y="50.5" width="7.8" height="4.6" rx="2.3" fill="{dark}"{st}/>
  <path d="M20.5 33 C22.5 26.5 34 25 44 27 C50.5 28.5 53.5 34 52.3 40 C51 44.5 46 46.5 39.5 46.5 L24.5 46.5 C19.5 45.5 18 39 20.5 33 Z" fill="{main}"{st}/>
  <path d="M22 41.5 C29 45.5 41 46 49.3 42 C47.5 46 42 47.3 34 47.3 L25 47 C23 46 22.2 44 22 41.5 Z" fill="{belly}"/>
  <path d="M24 29.5 C32 26.5 42 26.8 49.5 30.5 C43 28.8 32 28.8 24 31.5 Z" fill="{dark}" opacity=".5"/>
  {body_extra}
  <rect x="27" y="41" width="6.6" height="14.2" rx="3.3" fill="{main}"{st}/>
  <rect x="25.6" y="51.4" width="8.4" height="4.6" rx="2.3" fill="{paw}"{st}/>
  <rect x="43.8" y="40" width="6.8" height="15" rx="3.3" fill="{main}"{st}/>
  <rect x="42.4" y="51" width="8.8" height="4.8" rx="2.4" fill="{paw}"{st}/>
  {ear_back_svg}
  <ellipse cx="20" cy="30" rx="10" ry="9.5" fill="{main}"{st}/>
  <path d="M13 27 C9 28 5 30 4 33 C3.5 35.5 6 37.5 10 38 L17 38 C19 35 17 30 13 27 Z" fill="{main}"{st}/>
  <path d="M11 34 C8 34 5.6 34.8 4.6 36.2 C6 38 9 38.5 13 38.3 C15 38 16.5 36.6 16 35.1 C15 34.1 13 34 11 34 Z" fill="{belly}"/>
  {snout_extra}
  <ellipse cx="5.4" cy="33.2" rx="2.3" ry="1.9" fill="#2B2B2B"/>
  <path d="M5.2 35.2 C6.4 36.6 8.2 36.8 9.6 36" stroke="#2B2B2B" stroke-width=".9" fill="none" stroke-linecap="round"/>
  <circle cx="16.5" cy="29" r="1.7" fill="#2B2B2B"/>
  <circle cx="17.1" cy="28.4" r=".55" fill="#fff"/>
  {ear_front_svg}
  <path d="M25 31.5 L29.2 34.8 L24.2 36.4 Z" fill="{main}"{st}/>
"""


def _tail_wolf(main: str, dark: str, stroke: str | None = None) -> str:
    st = f' stroke="{stroke}" stroke-width="1" stroke-linejoin="round"' if stroke else ""
    return (
        f'<path d="M46 34.5 C50 29 53 22 56 15 C59.5 18 61.5 24 60.5 30 C59.5 36.5 55.5 41 50.5 42.2 '
        f'C48 42.4 46 39.2 46 34.5 Z" fill="{main}"{st}/>'
        f'<path d="M55.2 17 C58.6 19.5 61.2 25 60.2 31 C59.2 35.5 57 38.8 54 40.6 C56.2 34.5 57 25.2 55.2 17 Z" fill="{dark}"/>'
    )


def _tail_fox(main: str, tip: str, stroke: str | None = None) -> str:
    st = f' stroke="{stroke}" stroke-width="1" stroke-linejoin="round"' if stroke else ""
    return (
        f'<path d="M45 35.5 C50 27.5 54 17.5 61 14 C64.5 21 63 32.5 56 39.5 C52 43.2 47 41.5 45 35.5 Z" fill="{main}"{st}/>'
        f'<path d="M56 16.4 C61 16.8 64.4 23.6 61.2 31.6 C59.2 36 56 39.2 52.4 40.4 C55.4 34 57.4 25.4 56 16.4 Z" fill="{tip}"/>'
    )


# ---- волк ----
_add("wolf", canid(
    "#8E9AA8", "#667281", "#DCE3EA", "#4E5A67", "#C9A6A8",
    tail=_tail_wolf("#8E9AA8", "#667281"),
))
# ---- шакал (песочный, стройнее) ----
_add("jackal", canid(
    "#D9B36C", "#B48B4A", "#F7E8C8", "#8B6A3B", "#E7C6A0",
    tail=_tail_wolf("#D9B36C", "#B48B4A"),
))
# ---- гиена (пятнистая, покатые плечи, округлые уши, короткий хвост) ----
_hyena_tail = (
    '<path d="M47 34 C51 33 54 35 55 39 C52 41 48 40 46.5 37.5 Z" fill="#B8894D"/>'
    '<path d="M53 36.5 C55 37.2 56.4 38.6 56.6 40.2 C54.6 40.8 52.8 39.8 52 38.4 Z" fill="#6B4A28"/>'
)
_hyena_ears = (
    '<ellipse cx="22" cy="17.5" rx="3.4" ry="5" fill="#A87B45" transform="rotate(18 22 17.5)"/>'
)
_hyena_ear_front = (
    '<ellipse cx="15.5" cy="18" rx="3.6" ry="5.2" fill="#C99A58" transform="rotate(-14 15.5 18)"/>'
    '<ellipse cx="15.8" cy="18.6" rx="1.8" ry="2.8" fill="#8B5E34" transform="rotate(-14 15.8 18.6)"/>'
)
_hyena_body_extra = (
    '<path d="M22.5 29 C28 24.5 39 24.5 48 29.5 L47 33 C39 28.8 30 28.6 22.5 32.6 Z" fill="#7E5630"/>'
    '<circle cx="31" cy="37" r="1.8" fill="#7E5630"/><circle cx="37" cy="34.5" r="1.5" fill="#7E5630"/>'
    '<circle cx="42" cy="39" r="1.9" fill="#7E5630"/><circle cx="46" cy="34.5" r="1.4" fill="#7E5630"/>'
    '<circle cx="28" cy="42" r="1.3" fill="#7E5630"/><circle cx="37.5" cy="42" r="1.5" fill="#7E5630"/>'
    '<circle cx="44" cy="43" r="1.2" fill="#7E5630"/>'
)
_add("hyena", canid(
    "#C99A58", "#A87B45", "#F0D7A6", "#6B4A28", "#C99A58",
    tail=_hyena_tail, ear_back=_hyena_ears, ear_front=_hyena_ear_front, body_extra=_hyena_body_extra,
))
# ---- лиса ----
_fox_ear_front = (
    '<path d="M15.5 24 L12.5 10 L22.5 19 Z" fill="#F28C28"/>'
    '<path d="M13.4 12.4 L12.5 10 L16.6 13.2 Z" fill="#4A372E"/>'
    '<path d="M16.4 21.8 L14.8 14.8 L20.2 19.2 Z" fill="#FFE0B8"/>'
)
_add("fox", canid(
    "#F28C28", "#D96C12", "#FFF4E2", "#3F3A3A", "#FFE0B8",
    tail=_tail_fox("#F28C28", "#FFF8EE"),
    ear_front=_fox_ear_front,
    snout_extra='<path d="M7.4 29.5 C8.4 29 9.8 29.2 10.8 30 L11.2 32 C9.8 31.6 8.4 31.2 7.2 31 Z" fill="#FFF4E2"/>',
))
# ---- песец (белый, с голубым оттенком; на белой тарелке — с тонким контуром) ----
_arctic_ear_front = (
    '<path d="M15.5 24 L14 13 L22 19.5 Z" fill="#E8F1F9" stroke="#9FBBD3" stroke-width="1" stroke-linejoin="round"/>'
    '<path d="M16.6 21.8 L15.7 15.4 L20.2 19.4 Z" fill="#F6C9D0"/>'
)
_arctic_ear_back = '<path d="M22 23 L21.5 14.5 L27.5 20.5 Z" fill="#C6DAEB" stroke="#9FBBD3" stroke-width="1" stroke-linejoin="round"/>'
_add("arctic-fox", canid(
    "#E4EFF9", "#B9D2E6", "#FFFFFF", "#CFE1F0", "#F6C9D0",
    tail=_tail_fox("#E4EFF9", "#FFFFFF", stroke="#9FBBD3"),
    ear_front=_arctic_ear_front, ear_back=_arctic_ear_back, stroke="#9FBBD3",
))


# =====================================================================
#  Медведи (вид сбоку): бурый, белый, панда
# =====================================================================
def bear_body(main: str, dark: str, belly: str, paw: str, stroke: str | None = None,
              legs_main: str | None = None, extra: str = "", head_extra: str = "",
              ear_inner: str | None = None, head_main: str | None = None,
              muzzle: str | None = None, nose: str = "#2B2B2B") -> str:
    st = f' stroke="{stroke}" stroke-width="1" stroke-linejoin="round"' if stroke else ""
    lm = legs_main or main
    hm = head_main or main
    mz = muzzle or belly
    ei = ear_inner or dark
    return f"""
  <rect x="42" y="39" width="7.4" height="15.5" rx="3.6" fill="{dark}"{st}/>
  <rect x="40.8" y="50.2" width="10" height="5.4" rx="2.7" fill="{paw}"{st}/>
  <rect x="22.5" y="40" width="7.2" height="14.5" rx="3.5" fill="{dark}"{st}/>
  <rect x="21.3" y="50.2" width="9.6" height="5.4" rx="2.7" fill="{paw}"{st}/>
  <path d="M19.5 36 C19.5 29 24 25.5 31 25.5 C36 23.8 44 24.8 49 29 C53 32.5 54 38.5 51.5 43.5 C49.5 47 45 48 38 48 L27 48 C21.5 47.5 19.5 42 19.5 36 Z" fill="{main}"{st}/>
  <path d="M23 43.5 C30 47.5 42 47.8 50.5 43 C48.8 47.2 43.5 48.8 35 48.8 L27.5 48.8 C25 48 23.6 46 23 43.5 Z" fill="{belly}" opacity=".9"/>
  {extra}
  <rect x="26" y="42" width="8" height="14.5" rx="4" fill="{lm}"{st}/>
  <rect x="24.6" y="51.8" width="10.6" height="5.2" rx="2.6" fill="{paw}"{st}/>
  <rect x="43.2" y="41" width="8.2" height="15.2" rx="4.1" fill="{lm}"{st}/>
  <rect x="41.8" y="51.2" width="10.8" height="5.4" rx="2.7" fill="{paw}"{st}/>
  <circle cx="25.5" cy="19.5" r="4.6" fill="{dark}"{st}/>
  <ellipse cx="18.5" cy="30" rx="11.2" ry="10.2" fill="{hm}"{st}/>
  <path d="M10.5 27.5 C7 28.2 3.6 30.2 3 33 C2.6 35.2 4.6 37 8 37.4 L15 37.4 C17 34.5 15.5 29.8 10.5 27.5 Z" fill="{mz}"{st}/>
  {head_extra}
  <ellipse cx="4.8" cy="32.8" rx="2.5" ry="2" fill="{nose}"/>
  <path d="M4.7 34.9 C6 36.3 8 36.6 9.8 35.7" stroke="{nose}" stroke-width=".95" fill="none" stroke-linecap="round"/>
  <circle cx="15.2" cy="28.2" r="1.75" fill="#2B2B2B"/>
  <circle cx="15.8" cy="27.6" r=".55" fill="#fff"/>
  <circle cx="21.2" cy="17.5" r="4.9" fill="{hm}"{st}/>
  <circle cx="21.2" cy="17.5" r="2.5" fill="{ei}"/>
"""


_add("bear", bear_body(
    "#A86F42", "#86542F", "#D9AE80", "#6F4426",
    extra='<path d="M25 28.5 C31 25.8 38 25.8 44 27.8 C38 27 31 27.4 25 30.2 Z" fill="#86542F" opacity=".5"/>',
))
_add("polar-bear", bear_body(
    "#F1F6FB", "#D3E3F0", "#FFFFFF", "#BFD4E5", stroke="#9BB9D1",
    ear_inner="#C9DDEC", nose="#2B2F36", head_main="#F5F9FC", muzzle="#FFFFFF",
    extra='<path d="M22 38 C30 41 40 40 50 34 C49 38 44 41 36 42 C30 42 25 41 22 38 Z" fill="#D9E8F3" opacity=".8"/>',
))


def _panda_body() -> str:
    black, white, shade, stroke = "#2E3238", "#F7F7F2", "#D9DDD6", "#C4CAC2"
    st = f' stroke="{stroke}" stroke-width="1" stroke-linejoin="round"'
    return f"""
  <rect x="42" y="39" width="7.4" height="15.5" rx="3.6" fill="{black}"/>
  <rect x="40.8" y="50.2" width="10" height="5.4" rx="2.7" fill="{black}"/>
  <rect x="22.5" y="40" width="7.2" height="14.5" rx="3.5" fill="{black}"/>
  <rect x="21.3" y="50.2" width="9.6" height="5.4" rx="2.7" fill="{black}"/>
  <path d="M19.5 36 C19.5 29 24 25.5 31 25.5 C36 23.8 44 24.8 49 29 C53 32.5 54 38.5 51.5 43.5 C49.5 47 45 48 38 48 L27 48 C21.5 47.5 19.5 42 19.5 36 Z" fill="{white}"{st}/>
  <path d="M23 43.5 C30 47.5 42 47.8 50.5 43 C48.8 47.2 43.5 48.8 35 48.8 L27.5 48.8 C25 48 23.6 46 23 43.5 Z" fill="{shade}"/>
  <path d="M25.5 29.5 C31 26.6 38 27.2 40.4 32.6 C42.4 38 39.4 45 33.4 46.8 C27 46.4 23.4 40.8 23.6 35 C23.7 32.4 24.2 30.6 25.5 29.5 Z" fill="{black}"/>
  <rect x="26" y="42" width="8" height="14.5" rx="4" fill="{black}"/>
  <rect x="24.6" y="51.8" width="10.6" height="5.2" rx="2.6" fill="{black}"/>
  <rect x="43.2" y="41" width="8.2" height="15.2" rx="4.1" fill="{black}"/>
  <rect x="41.8" y="51.2" width="10.8" height="5.4" rx="2.7" fill="{black}"/>
  <circle cx="25.5" cy="19.5" r="4.6" fill="{black}"/>
  <ellipse cx="18.5" cy="30" rx="11.2" ry="10.2" fill="{white}"{st}/>
  <path d="M10.5 27.5 C7 28.2 3.6 30.2 3 33 C2.6 35.2 4.6 37 8 37.4 L15 37.4 C17 34.5 15.5 29.8 10.5 27.5 Z" fill="{white}"{st}/>
  <ellipse cx="4.8" cy="32.8" rx="2.5" ry="2" fill="{black}"/>
  <path d="M4.7 34.9 C6 36.3 8 36.6 9.8 35.7" stroke="{black}" stroke-width=".95" fill="none" stroke-linecap="round"/>
  <ellipse cx="14.6" cy="28.6" rx="3.5" ry="4.6" fill="{black}" transform="rotate(-18 14.6 28.6)"/>
  <circle cx="14.2" cy="28.2" r="1.25" fill="#fff"/>
  <circle cx="13.8" cy="28.4" r=".8" fill="#1E2226"/>
  <circle cx="21.2" cy="17.5" r="4.9" fill="{white}"{st}/>
  <circle cx="21.2" cy="17.5" r="4.7" fill="{black}"/>
"""


_add("panda", _panda_body())


# =====================================================================
#  Грызуны (вид сбоку): хомяк, морская свинка
# =====================================================================
_add("hamster", """
  <ellipse cx="52.2" cy="38.8" rx="2.4" ry="2.2" fill="#D8933A"/>
  <ellipse cx="29.5" cy="52.6" rx="5.4" ry="3" fill="#D8933A"/>
  <ellipse cx="44.5" cy="52.8" rx="5.8" ry="3.1" fill="#D8933A"/>
  <ellipse cx="36" cy="40" rx="16.4" ry="13.2" fill="#F2B45C"/>
  <ellipse cx="36.5" cy="44.8" rx="12.4" ry="7.4" fill="#FFF0D2"/>
  <path d="M30 28.5 C38 25.5 47 27.5 51 33 C48 30.2 41 29 33 30.5 Z" fill="#D8933A" opacity=".55"/>
  <circle cx="29.5" cy="25.6" r="4.7" fill="#D8933A"/>
  <circle cx="22.2" cy="24.6" r="4.4" fill="#F2B45C"/>
  <circle cx="22.2" cy="24.6" r="2.4" fill="#F7A8A8"/>
  <circle cx="22" cy="35.2" r="13" fill="#F2B45C"/>
  <ellipse cx="17.2" cy="40.4" rx="8.6" ry="7.2" fill="#FFF0D2"/>
  <ellipse cx="25.4" cy="46" rx="4.2" ry="5.6" fill="#F2B45C" transform="rotate(-24 25.4 46)"/>
  <ellipse cx="23.4" cy="50.2" rx="3.1" ry="2.1" fill="#F7C6A6" transform="rotate(-12 23.4 50.2)"/>
  <ellipse cx="42.6" cy="51.4" rx="5.6" ry="3.1" fill="#F2B45C"/>
  <ellipse cx="15.4" cy="32.6" rx="1.85" ry="1.95" fill="#2B2B2B"/>
  <circle cx="15.95" cy="31.95" r=".6" fill="#fff"/>
  <ellipse cx="9.3" cy="36.4" rx="1.75" ry="1.35" fill="#F08A8A"/>
  <path d="M9.6 38.2 C10.8 39.5 12.6 39.7 14 39" stroke="#8A5A2B" stroke-width=".9" fill="none" stroke-linecap="round"/>
  <path d="M27 36.5 L31 35.4 M27.2 38.4 L31.2 38.2" stroke="#C98B45" stroke-width=".7" stroke-linecap="round" opacity=".8"/>
""")


_add("guinea-pig", """
  <defs><clipPath id="gpBody"><ellipse cx="35" cy="40.5" rx="19" ry="13.8"/></clipPath></defs>
  <ellipse cx="30" cy="53" rx="5.6" ry="3" fill="#8B5A36"/>
  <ellipse cx="45" cy="53" rx="6" ry="3.1" fill="#8B5A36"/>
  <circle cx="27" cy="27.5" r="5.2" fill="#7C4F30"/>
  <ellipse cx="35" cy="40.5" rx="19" ry="13.8" fill="#F5E6CE"/>
  <g clip-path="url(#gpBody)">
    <path d="M31 26 C41 25 52 30 55 41 C51 46 44 46 39 41 C35 36 32 31 31 26 Z" fill="#A96B3F"/>
    <path d="M43 28 C50 30 55 36 55 44 L47 45 C45 39 43 33 43 28 Z" fill="#7C4F30"/>
    <ellipse cx="34" cy="49.5" rx="13" ry="6" fill="#FFF7EA" opacity=".85"/>
  </g>
  <circle cx="21.5" cy="36.8" r="13.4" fill="#F5E6CE"/>
  <path d="M20 27 C21.5 24 25 24 27.4 26.8 C28.8 29.4 27.4 32.6 24.4 33.4 C21.6 32.6 19.8 30 20 27 Z" fill="#A96B3F"/>
  <ellipse cx="23.8" cy="29" rx="2.1" ry="2.8" fill="#E8A6A6" transform="rotate(22 23.8 29)"/>
  <ellipse cx="16.2" cy="41.8" rx="8.4" ry="6.8" fill="#FFF7EA"/>
  <ellipse cx="26.6" cy="47.4" rx="4.4" ry="5.4" fill="#F5E6CE" transform="rotate(-22 26.6 47.4)"/>
  <ellipse cx="24.8" cy="51.4" rx="3.1" ry="2" fill="#E8A6A6" transform="rotate(-10 24.8 51.4)"/>
  <circle cx="14.8" cy="33.6" r="1.9" fill="#2B2B2B"/>
  <circle cx="15.4" cy="32.95" r=".6" fill="#fff"/>
  <ellipse cx="8.6" cy="37.2" rx="1.8" ry="1.4" fill="#E58C8C"/>
  <path d="M9.2 39.2 C10.6 40.4 12.4 40.6 13.8 39.8" stroke="#7A5238" stroke-width=".9" fill="none" stroke-linecap="round"/>
""")


# =====================================================================
#  Лягушка и жаба (полный вид сбоку, сидят)
# =====================================================================
def frog_body(main: str, dark: str, light: str, belly: str, spots: str = "") -> str:
    return f"""
  <ellipse cx="42.5" cy="43.4" rx="10.6" ry="8.2" fill="{dark}" transform="rotate(-18 42.5 43.4)"/>
  <path d="M42 48 C48.5 47 55.5 50.2 57.6 54.2 C52.4 55.4 44 54.6 38 53.6 L29.5 52.6 C27.5 52 28.4 49.4 31.6 49.2 Z" fill="{main}"/>
  <path d="M50.5 51.8 C53 52.6 55.2 53.8 56.6 55 M45.5 51.6 C47.2 52.8 48.4 54 49 55" stroke="{dark}" stroke-width=".8" fill="none" stroke-linecap="round"/>
  <path d="M12 36 C12 30 19 26 28 26 C38 26 47 31 51 40 C53 45 50 49 44 50 L26 50 C18 50 12 44 12 36 Z" fill="{main}"/>
  <path d="M24 27 C34 26 44 30 49 38 C43 33 34 30 25 30 Z" fill="{light}" opacity=".85"/>
  <path d="M13 40 C19 46 30 47 42 46 C39 50 32 51 25 50 C18 49 14 45 13 40 Z" fill="{belly}"/>
  {spots}
  <path d="M10 34 C10 28 16 24 24 25 C30 26 32 30 31 35 C29 39 22 41 16 40 C12 39 10 37 10 34 Z" fill="{main}"/>
  <path d="M12 37.5 C15 39 19 39 22 37.5" stroke="{dark}" stroke-width="1" fill="none" stroke-linecap="round"/>
  <circle cx="25.5" cy="27.6" r="4.4" fill="{main}"/>
  <circle cx="19.2" cy="27" r="5.1" fill="#FFFFFF"/>
  <circle cx="18.2" cy="27.2" r="2.7" fill="#1E2420"/>
  <circle cx="19" cy="26.3" r=".85" fill="#fff"/>
  <path d="M14 25.6 C16.4 23.4 19.8 23.3 22.2 24.8" stroke="{dark}" stroke-width=".9" fill="none" stroke-linecap="round"/>
  <circle cx="12.4" cy="33.2" r=".65" fill="{dark}"/>
  <path d="M22 42 C24 45 23 49 20 52.2 L14.8 53.2 C12.8 53.2 12.8 51.2 14.8 50.2 L18 49.2 C19 46 19 44 20 42 Z" fill="{main}"/>
  <path d="M22.2 42.6 C23.6 45.2 23 48.6 20.4 51.6" stroke="{dark}" stroke-width=".8" fill="none" stroke-linecap="round" opacity=".6"/>
"""


_frog_spots = (
    '<circle cx="36" cy="34" r="1.3" fill="#4FAE38" opacity=".6"/>'
    '<circle cx="42.5" cy="37.5" r="1.5" fill="#4FAE38" opacity=".6"/>'
)
_toad_spots = (
    '<circle cx="34" cy="34" r="1.5" fill="#6E6537"/><circle cx="40" cy="36.8" r="1.8" fill="#6E6537"/>'
    '<circle cx="45.5" cy="40.5" r="1.5" fill="#6E6537"/><circle cx="29.5" cy="38.5" r="1.3" fill="#6E6537"/>'
    '<circle cx="36.5" cy="41.2" r="1.4" fill="#6E6537"/><circle cx="26.5" cy="32.5" r="1.0" fill="#6E6537"/>'
)
_add("frog", frog_body("#6FCB4F", "#4FAE38", "#A4E67A", "#F4EE9C", spots=_frog_spots))
_add("toad", frog_body("#A69A58", "#7F7540", "#C9BE7A", "#E9DFA6", spots=_toad_spots))


# =====================================================================
#  Совы (полный вид сбоку/чуть вполоборота, сидят на ветке/лапах)
# =====================================================================
def owl_body(main: str, dark: str, darker: str, belly: str, face: str, iris: str, tuft_scale: float = 1.0) -> str:
    return f"""
  <path d="M41 43 C47 47 50.5 52 51.6 56.4 L42.6 54.2 Z" fill="{dark}"/>
  <path d="M45 47.5 L48.4 54.2 M42 48.5 L44.4 53.2" stroke="{darker}" stroke-width="1" fill="none" stroke-linecap="round"/>
  <path d="M26.6 52.4 L25 57 M30 52.6 L30 57 M33.4 52.4 L35.2 57" stroke="#F59E0B" stroke-width="2.4" stroke-linecap="round"/>
  <path d="M33 12 C43 12 49.5 22 49.5 35 C49.5 46 43.5 53.5 34 53.5 C25 53.5 19 46 19 35 C19 23 25.5 12 33 12 Z" fill="{main}"/>
  <path d="M25 24.5 C31 21.5 37.5 25 39.6 34 C41.6 42.5 38.6 50.5 33.4 52.6 C26.4 52.4 21 46.2 20.2 37 C20.2 31.2 22.2 27 25 24.5 Z" fill="{belly}"/>
  <path d="M37 27.5 C44 29.5 48 37.5 46.2 46.5 C44.2 51.2 40 52 37 48 C34 43 33 34.5 37 27.5 Z" fill="{dark}"/>
  <path d="M39 33.5 C41 37.5 41.2 42.5 40.2 46.5 M42.2 35.5 C43.4 39.5 43.4 43.5 42.4 46.5" stroke="{darker}" stroke-width=".9" fill="none" stroke-linecap="round"/>
  <path d="M24.2 16.5 L20.2 7.5 L29 12.6 Z" fill="{main}"/>
  <path d="M38.6 12 L45.4 6.6 L44.8 17.6 Z" fill="{dark}"/>
  <ellipse cx="25.8" cy="28" rx="9" ry="8.6" fill="{face}"/>
  <circle cx="23.8" cy="27.2" r="4.7" fill="#FFF8E1"/>
  <circle cx="23.2" cy="27.2" r="2.6" fill="{iris}"/>
  <circle cx="22.6" cy="27.2" r="1.5" fill="#1F1B16"/>
  <circle cx="23.4" cy="26.4" r=".6" fill="#fff"/>
  <path d="M18.2 22.2 C21.6 20.4 26.8 20.8 30 23.8" stroke="{dark}" stroke-width="1.1" fill="none" stroke-linecap="round"/>
  <path d="M20.2 29.4 L12.4 33.6 L20.6 36.2 Z" fill="#F59E0B"/>
  <path d="M12.6 33.6 C15 34.2 17.2 34.8 19.6 35.4" stroke="#D97706" stroke-width=".7" fill="none" stroke-linecap="round"/>
"""


_add("owl", owl_body("#B07A47", "#8A5A32", "#6E4525", "#F3D9A7", "#F8E6C2", "#FDE68A"))
_add("eagle-owl", owl_body("#A29585", "#7E7162", "#62564A", "#ECE2D2", "#F3EADD", "#F59E0B"))


# =====================================================================
#  Пингвин (полный вид сбоку, стоит)
# =====================================================================
_add("penguin", """
  <path d="M24 52.2 L17 56 C20.4 57.2 25.4 56.8 29 55 Z" fill="#F59E0B"/>
  <path d="M34 52.2 L33.4 56.4 C37.4 57.4 42.4 56.6 45.6 55.2 L40 51.8 Z" fill="#F59E0B"/>
  <path d="M31 10 C41 10 47.2 20 47.2 34 C47.2 46 44 55 34 55 C24 55 20 47 20 35 C20 22 23 10 31 10 Z" fill="#2E3440"/>
  <path d="M23 24.5 C27 21 34 23 36.2 31 C38.2 40 36.2 51 31 54 C25 54 21 47 21 37 C21 31 22 27 23 24.5 Z" fill="#F8FAFC"/>
  <path d="M22 38 C24 46 28 52 32 54 C26 54 21 48 21 39 Z" fill="#DCE4EC"/>
  <path d="M36 29 C43 31 46.4 39 45.4 47 C42 47 39 43 37 38 C35 35 35 31 36 29 Z" fill="#232830"/>
  <path d="M23.8 18.4 C28 17 32 20 32.2 25.2 C29 28.2 25 27.2 23 24 Z" fill="#F8FAFC"/>
  <path d="M22 23.2 L10 27.2 C13 30 18.8 31 23 29 Z" fill="#F59E0B"/>
  <path d="M11.8 27.8 C15.6 28.8 19 28.8 22 28" stroke="#D97706" stroke-width=".8" fill="none" stroke-linecap="round"/>
  <circle cx="27.8" cy="22.2" r="2.9" fill="#FFFFFF"/>
  <circle cx="27.2" cy="22.2" r="1.55" fill="#1E2226"/>
  <circle cx="27.7" cy="21.6" r=".5" fill="#fff"/>
""")


# =====================================================================
#  Морская звезда (полный силуэт, 5 лучей) и морской конёк (вид сбоку)
# =====================================================================
_add("starfish", """
  <defs>
    <path id="star5" d="M32 5.6 L39.4 22.8 L58 24.8 L43.8 37.2 L47.8 55.4 L32 45.8 L16.2 55.4 L20.2 37.2 L6 24.8 L24.6 22.8 Z"/>
  </defs>
  <use href="#star5" fill="#E8663F" stroke="#E8663F" stroke-width="6.5" stroke-linejoin="round"/>
  <use href="#star5" fill="#FF8A65" stroke="#FF8A65" stroke-width="3.4" stroke-linejoin="round" transform="translate(32 33.6) scale(.93) translate(-32 -33.6)"/>
  <path d="M32 9.8 L37 22.8 L48 28.6 M32 9.8 L27 22.8 L16 28.6" stroke="#FFB199" stroke-width="1.6" fill="none" stroke-linecap="round" opacity=".85"/>
  <circle cx="32" cy="16.2" r="1.35" fill="#FFE08A"/><circle cx="47.5" cy="28.2" r="1.35" fill="#FFE08A"/>
  <circle cx="41.4" cy="43.6" r="1.35" fill="#FFE08A"/><circle cx="22.6" cy="43.6" r="1.35" fill="#FFE08A"/>
  <circle cx="16.5" cy="28.2" r="1.35" fill="#FFE08A"/><circle cx="32" cy="33.2" r="2.1" fill="#FFE08A"/>
  <circle cx="27.8" cy="29.4" r="1" fill="#FFD27A"/><circle cx="36.2" cy="29.4" r="1" fill="#FFD27A"/>
""")


_add("seahorse", """
  <path d="M23.8 13.2 C32 11.4 37.4 17.8 35.2 25.2 C33 32.2 24.6 35.2 24.6 43.2 C24.6 50.4 31 54.4 38 51.4 C42 49.6 42.2 44.4 38.2 42.4 C36.2 41.4 34 42.4 34 44.4" fill="none" stroke="#F59E0B" stroke-width="7.6" stroke-linecap="round"/>
  <path d="M21 15.4 C26.6 14.4 30.8 18 30 24 C28.2 30.2 21 34 21 42.2 C21 47.8 25.4 51.8 31.4 52.4" fill="none" stroke="#FDE68A" stroke-width="2" stroke-linecap="round" opacity=".85"/>
  <path d="M22 16 L9.4 20 C8.2 21.8 9.8 24 12.2 24.2 L22 21.4 Z" fill="#F59E0B"/>
  <path d="M10 21.4 C12.6 22 15.8 21.8 18.8 21" stroke="#D97706" stroke-width=".7" fill="none" stroke-linecap="round"/>
  <path d="M22.2 12.4 L23 6.2 L26.2 11 L30.2 8 L29.2 14 Z" fill="#D97706"/>
  <path d="M35.6 20.6 C41.8 19.4 45.6 23.6 43.6 28.8 C40.6 28.2 37.6 26.2 35.6 24.8 Z" fill="#FDBA74"/>
  <path d="M38.2 22.4 C41.4 22.6 43 25 42.6 27.4" stroke="#F59E0B" stroke-width=".8" fill="none" stroke-linecap="round"/>
  <circle cx="20" cy="17.2" r="1.55" fill="#2B2B2B"/>
  <circle cx="20.5" cy="16.7" r=".5" fill="#fff"/>
  <path d="M27.8 37.2 C29.2 38 30.4 39 31.2 40.2 M25.8 40 C27.2 40.8 28.4 41.8 29.2 43" stroke="#D97706" stroke-width=".8" fill="none" stroke-linecap="round" opacity=".7"/>
""")


# =====================================================================
#  Лев (вид сбоку: тело, лапы, хвост с кисточкой, большая грива)
# =====================================================================
_add("lion", """
  <path d="M47.5 36 C54 34 58.4 30 59.6 23.8" fill="none" stroke="#D9A03F" stroke-width="3.1" stroke-linecap="round"/>
  <ellipse cx="59.8" cy="21.6" rx="3.2" ry="4.4" fill="#8B4A16" transform="rotate(24 59.8 21.6)"/>
  <rect x="42" y="39.5" width="6.6" height="14.5" rx="3.3" fill="#C98F2E"/>
  <rect x="40.8" y="50.6" width="8.6" height="4.8" rx="2.4" fill="#B57D24"/>
  <rect x="24" y="40" width="6.4" height="14" rx="3.2" fill="#C98F2E"/>
  <rect x="22.8" y="50.6" width="8.4" height="4.8" rx="2.4" fill="#B57D24"/>
  <path d="M22 33 C24.5 27 36 25.6 45 27.8 C51 29.5 53.6 34.6 52.2 40.2 C50.8 44.6 46 46.6 39.5 46.6 L26.5 46.6 C22 45.4 20.4 39 22 33 Z" fill="#E8B04A"/>
  <path d="M25 42 C31.5 45.6 42 46 50 42 C48.2 46 43 47.4 35 47.4 L27 47.2 C25.2 46.2 24.6 44.2 25 42 Z" fill="#F8DDA0"/>
  <rect x="27.8" y="41.4" width="6.8" height="14.2" rx="3.4" fill="#E8B04A"/>
  <rect x="26.4" y="51.4" width="8.8" height="4.8" rx="2.4" fill="#D19A36"/>
  <rect x="44.2" y="40.4" width="7" height="15" rx="3.5" fill="#E8B04A"/>
  <rect x="42.8" y="51" width="9" height="4.9" rx="2.45" fill="#D19A36"/>
  <circle cx="26.2" cy="22.6" r="7.4" fill="#B5651D"/>
  <circle cx="16" cy="21.8" r="6.2" fill="#B5651D"/>
  <circle cx="13.4" cy="31.2" r="6.4" fill="#B5651D"/>
  <circle cx="16.8" cy="40.6" r="6.2" fill="#B5651D"/>
  <circle cx="25.4" cy="43.2" r="5.8" fill="#B5651D"/>
  <circle cx="30.2" cy="33.8" r="6.6" fill="#C97A2B"/>
  <circle cx="22.2" cy="17.8" r="5" fill="#C97A2B"/>
  <circle cx="21.2" cy="43.8" r="4.4" fill="#AB5D18"/>
  <circle cx="21.2" cy="22.2" r="3" fill="#E8B04A"/>
  <ellipse cx="18" cy="30.6" rx="8.8" ry="8.8" fill="#E8B04A"/>
  <path d="M11.4 27.8 C8.2 28.6 5 30.6 4.4 33.2 C4 35.4 6 37.2 9.2 37.6 L15 37.6 C17 34.8 15.8 30 11.4 27.8 Z" fill="#FBE7BD"/>
  <ellipse cx="5.6" cy="33" rx="2.4" ry="1.9" fill="#5B3A1E"/>
  <path d="M5.5 35 C6.8 36.4 8.8 36.7 10.4 35.8" stroke="#5B3A1E" stroke-width=".9" fill="none" stroke-linecap="round"/>
  <circle cx="14.4" cy="28.8" r="1.7" fill="#2B2B2B"/>
  <circle cx="15" cy="28.2" r=".55" fill="#fff"/>
  <path d="M17.4 25.4 C19.8 24.6 22 25 23.6 26.6" stroke="#8B4A16" stroke-width="1" fill="none" stroke-linecap="round"/>
""")


# =====================================================================
#  Коала (вид сбоку, на ветке)
# =====================================================================
_add("koala", """
  <path d="M7 56.2 C20 54 44 54 58 56.2" fill="none" stroke="#9B6B43" stroke-width="4.2" stroke-linecap="round"/>
  <path d="M47 55.2 C50.4 52.2 54 50.4 57 49.8" fill="none" stroke="#9B6B43" stroke-width="2.6" stroke-linecap="round"/>
  <ellipse cx="54.4" cy="49" rx="4.2" ry="2.4" fill="#7FB069" transform="rotate(-28 54.4 49)"/>
  <rect x="40.5" y="42.5" width="7" height="13" rx="3.5" fill="#7F8A96"/>
  <rect x="39.4" y="50.4" width="9.4" height="5" rx="2.5" fill="#6B7682"/>
  <rect x="23.4" y="43" width="6.6" height="12.4" rx="3.3" fill="#7F8A96"/>
  <rect x="22.2" y="50.4" width="9.2" height="5" rx="2.5" fill="#6B7682"/>
  <path d="M21 35 C21.5 28.6 27 26 34 26 C41 25.6 48 28 51.2 33.6 C53.4 38 52 44.6 47 47.4 C42 49.4 32 49.4 26 47.4 C22 45.4 20.4 40.4 21 35 Z" fill="#A9B2BC"/>
  <path d="M24 42.6 C31 46 42 46.2 49.6 42 C48 46 42.6 48 35 48 L27 47.8 C25 46.8 24.2 44.8 24 42.6 Z" fill="#E8EDF2"/>
  <rect x="27.4" y="43.2" width="7.2" height="13.6" rx="3.6" fill="#A9B2BC"/>
  <rect x="26" y="50.6" width="9.4" height="5" rx="2.5" fill="#8F9AA6"/>
  <rect x="43.6" y="42.6" width="7.2" height="13.6" rx="3.6" fill="#A9B2BC"/>
  <rect x="42.2" y="50.2" width="9.6" height="5.2" rx="2.6" fill="#8F9AA6"/>
  <circle cx="29.2" cy="19.4" r="6.6" fill="#8F9AA6"/>
  <circle cx="21.6" cy="18.4" r="7.6" fill="#A9B2BC"/>
  <circle cx="21.6" cy="18.8" r="4.7" fill="#F4EDE8"/>
  <path d="M23.6 22.4 C26.8 23.8 28.8 26.6 29.2 29.6 C26.2 28.2 24 26 23.6 22.4 Z" fill="#E8EDF2"/>
  <ellipse cx="19" cy="29.4" rx="11.2" ry="10.2" fill="#A9B2BC"/>
  <path d="M11.4 34.4 C8.8 36.4 8.8 40.6 11.4 42.4 C14.4 41.6 16.4 38.6 16 35.2 Z" fill="#E8EDF2"/>
  <ellipse cx="8.9" cy="31.6" rx="3.4" ry="4.5" fill="#2F3338"/>
  <path d="M7.6 33.2 C10.4 33.8 14 34.6 16.8 36.4" stroke="#5B6168" stroke-width=".9" fill="none" stroke-linecap="round"/>
  <circle cx="14.2" cy="28" r="1.8" fill="#2B2F34"/>
  <circle cx="14.8" cy="27.4" r=".55" fill="#fff"/>
""")


# =====================================================================
#  Енот (вид сбоку: серое тело, «маска», полосатый хвост)
# =====================================================================
_add("raccoon", """
  <defs><clipPath id="rcTail"><path d="M45.5 35.5 C50 28.5 52.6 21 54.8 15.2 C60.6 18.6 63 27.2 60.6 34.4 C58.4 41 52 44.4 47 40.6 C45.8 39.2 45.2 37.4 45.5 35.5 Z"/></clipPath></defs>
  <path d="M45.5 35.5 C50 28.5 52.6 21 54.8 15.2 C60.6 18.6 63 27.2 60.6 34.4 C58.4 41 52 44.4 47 40.6 C45.8 39.2 45.2 37.4 45.5 35.5 Z" fill="#9A9CA6"/>
  <g clip-path="url(#rcTail)">
    <rect x="44" y="20" width="24" height="4.4" fill="#4A4E59" transform="rotate(-44 56 22)"/>
    <rect x="43" y="28.4" width="24" height="4.6" fill="#4A4E59" transform="rotate(-38 55 30.6)"/>
    <rect x="43" y="37" width="22" height="4.4" fill="#4A4E59" transform="rotate(-30 54 39)"/>
    <path d="M54.4 15.2 C59 17.6 61.8 22 62.4 27 C61 22.6 58.6 19 55.6 17.2 Z" fill="#4A4E59"/>
  </g>
  <rect x="41" y="39.5" width="6.4" height="14.5" rx="3.2" fill="#666A76"/>
  <rect x="40" y="50.5" width="8.2" height="4.6" rx="2.3" fill="#3E4149"/>
  <rect x="23.5" y="40" width="6" height="14" rx="3" fill="#666A76"/>
  <rect x="22.5" y="50.5" width="7.8" height="4.6" rx="2.3" fill="#3E4149"/>
  <path d="M20.5 33 C22.5 26.5 34 25 44 27 C50.5 28.5 53.5 34 52.3 40 C51 44.5 46 46.5 39.5 46.5 L24.5 46.5 C19.5 45.5 18 39 20.5 33 Z" fill="#9A9CA6"/>
  <path d="M22 41.5 C29 45.5 41 46 49.3 42 C47.5 46 42 47.3 34 47.3 L25 47 C23 46 22.2 44 22 41.5 Z" fill="#D4D6DD"/>
  <path d="M24 29.5 C32 26.5 42 26.8 49.5 30.5 C43 28.8 32 28.8 24 31.5 Z" fill="#666A76" opacity=".6"/>
  <rect x="27" y="41" width="6.6" height="14.2" rx="3.3" fill="#9A9CA6"/>
  <rect x="25.6" y="51.4" width="8.4" height="4.6" rx="2.3" fill="#3E4149"/>
  <rect x="43.8" y="40" width="6.8" height="15" rx="3.3" fill="#9A9CA6"/>
  <rect x="42.4" y="51" width="8.8" height="4.8" rx="2.4" fill="#3E4149"/>
  <path d="M22.6 22.6 C21.8 18 21.4 15 21.8 12.8 C25.2 14.2 27.4 16.6 28.4 19.8 Z" fill="#666A76"/>
  <path d="M15.2 22.4 C14.4 17.8 14.6 14.4 15.4 12.2 C19 14 21 16.8 21.8 20 Z" fill="#9A9CA6"/>
  <path d="M16.2 20.6 C15.9 17.8 16 15.8 16.4 14.4 C18.4 15.6 19.6 17.4 20.2 19.6 Z" fill="#3E4149"/>
  <ellipse cx="20" cy="30" rx="10" ry="9.5" fill="#9A9CA6"/>
  <path d="M13 27 C9 28 5 30 4 33 C3.5 35.5 6 37.5 10 38 L17 38 C19 35 17 30 13 27 Z" fill="#9A9CA6"/>
  <path d="M11 34 C8 34 5.6 34.8 4.6 36.2 C6 38 9 38.5 13 38.3 C15 38 16.5 36.6 16 35.1 C15 34.1 13 34 11 34 Z" fill="#F2F3F6"/>
  <path d="M8.8 26.6 C13 24.6 20.4 25.6 24.6 29.6 C25.8 31.8 24.6 34.6 21.6 35.4 C17 33.4 13 32.4 8.4 32.2 C7.2 30.4 7.4 28.2 8.8 26.6 Z" fill="#3E4149"/>
  <path d="M10.4 24.6 C13.8 23.4 17.6 23.8 20.6 25.6 C17.2 24.8 13.6 24.8 10.4 25.8 Z" fill="#E4E6EB"/>
  <ellipse cx="5.4" cy="33.2" rx="2.3" ry="1.9" fill="#1F2228"/>
  <path d="M5.2 35.2 C6.4 36.6 8.2 36.8 9.6 36" stroke="#1F2228" stroke-width=".9" fill="none" stroke-linecap="round"/>
  <circle cx="16.2" cy="29.6" r="1.9" fill="#F2F3F6"/>
  <circle cx="16" cy="29.8" r="1.1" fill="#1F2228"/>
  <path d="M25 31.5 L29.2 34.8 L24.2 36.4 Z" fill="#9A9CA6"/>
""")
