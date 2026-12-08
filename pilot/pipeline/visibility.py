"""PILOT_02 – a túloldali bábu láthatósága: tiszta geometria, render nélkül.

Látható = a kamerából a bábu egyetlen pontja sincs hasábbal takarva (hallgató, 2026-11-22).
A méreteket NEM másoljuk: a render_v3.py konstansait olvassuk ki a forrásából,
így ha ott változik valami, ez is követi (egy igazságforrás).
Terv: run_log 2026-11-22 (döntés: a bábu láthatósága, B).
"""
import ast
import itertools
import math
from pathlib import Path

RENDER = "render_v3.py"
NAMES = ("FIG", "FIG_SCALE", "FIG_SIZE_FAR", "FIG_REACH", "FIGURE_FEET_R", "CAM_A", "BLOCK_DEPTH")
EPS = 1e-9


def render_constants(path=None):
    """A NAMES konstansok a render_v3.py-ból: csak ezeket az értékadásokat értékeljük ki
    (az ast modullal kiemelve, beépített függvények nélkül), a bpy nem kell hozzá.
    A FIG_REACH a FIG-ből számolódik, ezért a sorrend a fájlbeli sorrend."""
    path = Path(path) if path else Path(__file__).with_name(RENDER)
    tree = ast.parse(path.read_text(encoding="utf-8"))
    ns = {"__builtins__": {}}
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name) and node.targets[0].id in NAMES):
            exec(compile(ast.Module([node], []), str(path), "exec"), ns)
    missing = set(NAMES) - set(ns)
    if missing:
        raise KeyError(f"{path}: hiányzó konstans {sorted(missing)}")
    return {k: ns[k] for k in NAMES}


def _sphere_dirs():
    """26 irány: a kocka rácspontjai (−1, 0, 1)³ az origó nélkül, egységnyire normálva
    (köztük a (0, 0, 1): a feje teteje)."""
    out = []
    for d in itertools.product((-1, 0, 1), repeat=3):
        if d != (0, 0, 0):
            n = math.sqrt(sum(v * v for v in d))
            out.append(tuple(v / n for v in d))
    return out


def _box_corners(center, size):
    return [tuple(c + s * d / 2 for c, s, d in zip(center, size, sign))
            for sign in itertools.product((-1, 1), repeat=3)]


def _rod_points(p1, p2, r):
    """A henger két végén és közepén a tengelyre merőleges 4 felszíni pont (x és z irányban)."""
    out = []
    for t in (0.0, 0.5, 1.0):
        c = tuple(a + (b - a) * t for a, b in zip(p1, p2))
        out += [(c[0] + dx, c[1], c[2] + dz) for dx, dz in ((r, 0), (-r, 0), (0, r), (0, -r))]
    return out


def figure_points(angle_deg, base, c, facing="toward", yaw_extra=0.0):
    """A bábu pontjai világkoordinátában, pontosan úgy elhelyezve, ahogy a render figure()-je:
    mindkét lábfej 8 sarka (talp, sarok), a lábak és karok végpontjai a vastagságukkal,
    a törzs 8 sarka, a fej gömbjén 26 irány (köztük a feje teteje), a két szem.
    angle_deg: base + szórás; base: 0 / 180 (a FIGURE_FEET_R kulcsa);
    facing: "toward" / "away" (away: ugyanott a medence, 180°-kal elfordítva, mint a render_v3-ban);
    yaw_extra: további elfordítás fokban a medence körül (mint a render_v3-ban)."""
    f = c["FIG"]
    local = []
    leg_z = f["leg_r"]
    fw, fd, fh = f["foot"]
    sx, sy, sz = f["shoulder"]
    for side in (-1, 1):
        hip = (side * f["hip_x"], 0.0, leg_z)
        ankle = (side * f["hip_x"], f["leg_len"], leg_z)
        local += _rod_points(hip, ankle, f["leg_r"])
        local += _box_corners((side * f["hip_x"], f["leg_len"] + fd / 2, fh / 2), (fw, fd, fh))
        knee = (side * f["hip_x"], f["knee_y"], 2 * leg_z)
        local += _rod_points((side * sx, sy, sz), knee, f["arm_r"])
    tw, td, th = f["torso"]
    local += _box_corners((0.0, 0.0, 0.02 + th / 2), (tw, td, th))
    head_z = 0.02 + th + f["head_r"]
    local += [(f["head_r"] * dx, f["head_r"] * dy, head_z + f["head_r"] * dz) for dx, dy, dz in _sphere_dirs()]
    eye_y = math.sqrt(f["head_r"] ** 2 - f["eye_x"] ** 2 - f["eye_z"] ** 2)
    for side in (-1, 1):
        local += [(side * f["eye_x"] + f["eye_r"] * dx, eye_y + f["eye_r"] * dy, head_z + f["eye_z"] + f["eye_r"] * dz)
                  for dx, dy, dz in _sphere_dirs()]

    theta = math.radians(angle_deg)
    s = c["FIG_SCALE"] * (c["FIG_SIZE_FAR"] if base == 180 else 1.0)   # mint a render_v3 figure()-jében
    r = c["FIGURE_FEET_R"][base] + c["FIG_REACH"] * s
    ox, oy = r * math.sin(theta), -r * math.cos(theta)
    rot = theta + (math.pi if facing == "away" else 0.0) + math.radians(yaw_extra)
    ct, st = math.cos(rot), math.sin(rot)
    return [(ox + s * (x * ct - y * st), oy + s * (x * st + y * ct), s * z) for x, y, z in local]


def block_boxes(blocks, c):
    """A hasábok téglatestei ((xmin, ymin, zmin), (xmax, ymax, zmax));
    a z a tárolt "z" (fa), vagy ha egyiknek sincs, egymásra rakva (mint a render_v3)."""
    d = c["BLOCK_DEPTH"] / 2
    stacked = not all("z" in b for b in blocks)
    out, z = [], 0.0
    for b in blocks:
        bottom = z if stacked else b["z"]
        out.append(((b["x"] - b["w"] / 2, -d, bottom), (b["x"] + b["w"] / 2, d, bottom + b["h"])))
        z += b["h"]
    return out


def segment_hits_box(p, q, box):
    """A p→q szakasz átmegy-e a téglatesten (slab módszer). Csak a valódi belső átfutás számít:
    a felület érintése (EPS-en belül) nem takarás."""
    lo, hi = box
    t0, t1 = 0.0, 1.0
    for a in range(3):
        d = q[a] - p[a]
        if abs(d) < 1e-15:
            if p[a] <= lo[a] + EPS or p[a] >= hi[a] - EPS:
                return False
            continue
        ta, tb = (lo[a] - p[a]) / d, (hi[a] - p[a]) / d
        if ta > tb:
            ta, tb = tb, ta
        t0, t1 = max(t0, ta), min(t1, tb)
        if t1 - t0 <= EPS:
            return False
    return True


def hidden_points(blocks, angle_deg, base, c, facing="toward", yaw_extra=0.0):
    """A bábu takart pontjai (üres lista = teljesen látható)."""
    cam = tuple(c["CAM_A"]["loc"])
    boxes = block_boxes(blocks, c)
    return [p for p in figure_points(angle_deg, base, c, facing, yaw_extra) if any(segment_hits_box(cam, p, b) for b in boxes)]


def figure_visible_pair(blocks, offset, c, facing="toward", yaw_extra=0.0):
    """A túloldali bábu mindkét helyén (180 + offset és 180 − offset) teljesen látható-e.
    A − a tükrözéses párok miatt kell: a tükrözött torony + offset = az eredeti torony − offset."""
    return all(not hidden_points(blocks, 180 + sign * offset, 180, c, facing, sign * yaw_extra) for sign in (1, -1))
