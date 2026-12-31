#!/usr/bin/env python3
"""Draw gift boxes on the empty Christmas days of the contribution snake SVGs.

Usage: python gifts.py dist/github-snake.svg dist/github-snake-dark.svg
"""
import datetime
import re
import sys

GIFT_DAYS = [datetime.date(2026, 12, d) for d in (22, 23, 24, 25)]
RED, RED_DARK, GOLD = '#d1242f', '#a40e26', '#f2c14e'
CELL, STEP, PAD = 12, 16, 2  # snk cell size, cell pitch, grid offset

CELL_RE = re.compile(r'<rect class="(c[^"]*)" x="(\d+)" y="(\d+)" rx="2" ry="2"/>')
HEAD_RE = re.compile(r'@keyframes s0\{(.*?)\}\}')
FRAME_RE = re.compile(r'([\d.,%]+)\{transform:translate\(([-\d.]+)px,([-\d.]+)px\)')
DURATION_RE = re.compile(r'\.c\{[^}]*?animation:none (\d+)ms')


def head_path(svg):
    """The snake head's (time %, x, y) corners, in cell coordinates, sorted by time."""
    m = HEAD_RE.search(svg)
    if not m:
        return []
    pts = []
    for times, x, y in FRAME_RE.findall(m.group(1)):
        for t in times.split(','):
            pts.append((float(t.rstrip('%')), float(x) + PAD, float(y) + PAD))
    return sorted(pts)


def eaten_at(path, x, y):
    """First time (%) the head moves onto cell (x, y), or None if it never does."""
    for (t0, x0, y0), (t1, x1, y1) in zip(path, path[1:]):
        if t1 == t0:
            continue
        if x0 == x1 == x and min(y0, y1) <= y <= max(y0, y1) and y0 != y1:
            return t0 + (t1 - t0) * (y - y0) / (y1 - y0)
        if y0 == y1 == y and min(x0, x1) <= x <= max(x0, x1) and x0 != x1:
            return t0 + (t1 - t0) * (x - x0) / (x1 - x0)
        if (x0, y0) == (x, y):
            return t0
    return None


def eat_css(n, t, duration):
    """Like snk's own cells: the gift shows until the head reaches it, then is gone until the loop restarts."""
    return (f'@keyframes g{n}{{0%,{t:.2f}%{{opacity:1}}{t + 0.02:.2f}%,100%{{opacity:0}}}}'
            f'.gift.g{n}{{animation:g{n} {duration}ms linear infinite}}')


def gift(x, y, n):
    c = x + CELL / 2
    return (f'<g class="gift g{n}">'
            f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" ry="2" fill="{RED}"/>'
            f'<rect x="{x}" y="{y + 4}" width="{CELL}" height="1" fill="{RED_DARK}"/>'
            f'<rect x="{c - 0.9}" y="{y}" width="1.8" height="{CELL}" fill="{GOLD}"/>'
            f'<rect x="{x}" y="{y + 5}" width="{CELL}" height="1.6" fill="{GOLD}"/>'
            f'<ellipse cx="{c - 2.3}" cy="{y + 2.6}" rx="2.1" ry="1.5" fill="none" stroke="{GOLD}" stroke-width="1.1" transform="rotate(-20 {c - 2.3} {y + 2.6})"/>'
            f'<ellipse cx="{c + 2.3}" cy="{y + 2.6}" rx="2.1" ry="1.5" fill="none" stroke="{GOLD}" stroke-width="1.1" transform="rotate(20 {c + 2.3} {y + 2.6})"/>'
            f'<circle cx="{c}" cy="{y + 3.4}" r="1.2" fill="{GOLD}"/>'
            f'</g>')


def add_gifts(svg):
    cells = {(int(x), int(y)): cls for cls, x, y in CELL_RE.findall(svg)}
    if not cells or 'class="gift' in svg:
        return svg
    last_col = max(x for x, _ in cells)
    last_row = max(y for x, y in cells if x == last_col)
    last_weekday = (last_row - PAD) // STEP  # 0 = Sunday
    # The graph ends on the day it was built. GitHub counts days in the user's time zone,
    # so take the latest date on or before today (UTC) that falls on that weekday.
    today = datetime.datetime.now(datetime.timezone.utc).date()
    last_day = today - datetime.timedelta(days=(today.isoweekday() % 7 - last_weekday) % 7)
    last_sunday = last_day - datetime.timedelta(days=last_weekday)
    path = head_path(svg)
    m = DURATION_RE.search(svg)
    duration = m.group(1) if m else None
    boxes, css = [], []
    for n, day in enumerate(GIFT_DAYS):
        week_offset = (last_sunday - (day - datetime.timedelta(days=day.isoweekday() % 7))).days // 7
        pos = (last_col - week_offset * STEP, PAD + (day.isoweekday() % 7) * STEP)
        if cells.get(pos) == 'c':  # only on days that really are empty
            boxes.append(gift(*pos, n))
            t = eaten_at(path, *pos)
            if t is not None and duration:
                css.append(eat_css(n, t, duration))
    if not boxes:
        return svg
    # Put the gifts after the grid and before the snake, so the snake still crawls over them.
    i = svg.index('<rect class="u ') if '<rect class="u ' in svg else svg.index('<rect class="s ')
    svg = svg[:i] + ''.join(boxes) + svg[i:]
    return svg.replace('</style>', ''.join(css) + '</style>', 1)


if __name__ == '__main__':
    for path in sys.argv[1:]:
        with open(path) as f:
            svg = f.read()
        out = add_gifts(svg)
        with open(path, 'w') as f:
            f.write(out)
        print(path, out.count('class="gift'), 'gifts')
