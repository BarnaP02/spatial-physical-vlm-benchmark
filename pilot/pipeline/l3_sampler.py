"""PILOT_02 – l3: 6 hasábos fa-tornyok inverz sorsolása.

Csak számol és sorsol: nem rajzol, nem ír fájlt.
Terv: docs/PILOT_02_l3_plan_v2.md, 4. pont; döntések: run_log 2026-11-21/22
(magasság ≤ 1,7 a bábu láthatósága miatt, |x| + w/2 < 2,0, érintkezés ≥ 0,15, hézag ≥ 0,05, |margó| ≤ 0,4,
csali megengedett, arányos kicsinyítés, legalább egy mélységen 2 hasáb, gyökér x = 0).

Az ötlet: egy hasáb margója csak a szülőhöz képesti helyétől (dx) és a rajta álló részfától függ.
Felülről lefelé haladva minden hasábnál kész a részfa, így a dx úgy választható,
hogy a margó pontosan a kisorsolt cél legyen.
"""
import itertools

from tree_physics import check_tree, accept_l3, bottoms, highest, MARGIN, TOL

N_BLOCKS = 6
W_RANGE = (0.4, 1.8)
H_RANGE = (0.1, 2.0)
HEIGHT_MAX = 1.7          # a túloldali bábu a talpáig látszik (hallgató, 2026-11-22: B; visibility.py)
SCALE_TO = (1.4, 1.7)      # túl magas toronynál erre a teljes magasságra kicsinyítünk (sorsolva; hallgató, 2026-11-22)
LATERAL = 2.0              # minden hasábra |x| + w/2 < LATERAL (a kockák x = ±2,5-en)
MIN_CONTACT = 0.15
SIBLING_GAP = 0.05
MAX_MARGIN = 0.4
STABLE_MIN = 0.2           # a stabil hasábok margójának alsó határa (hallgató, 2026-11-22: (a); a szimulációs
                           # validálásban a láncreakciók 0,2 alatti stabil szintnél jelentek meg)
GRID = 400                 # a solve_offset rácspontjai
MAX_TRIES = 100_000
FALLS = ("low", "high")    # az instabil hasáb mélysége: low = 1., high = 2. vagy mélyebb (hallgató, 2026-11-22: fele-fele)

# a mélységenkénti hasábszámok: 0-n 1, utána 1 vagy 2, összesen 6, legalább egy 2-es (7 lehetőség)
DEPTH_COUNTS = [(1,) + c for n in range(1, N_BLOCKS) for c in itertools.product((1, 2), repeat=n)
                if sum(c) == N_BLOCKS - 1 and 2 in c]


def depths(parents):
    """Minden hasáb mélysége (a gyökéré 0)."""
    d = []
    for p in parents:
        d.append(0 if p is None else d[p] + 1)
    return d


def sample_shape(rng):
    """A szülők listája, mélység szerinti sorrendben (0. = gyökér, szülője None).
    Egy mélységi eloszlás a DEPTH_COUNTS-ból, majd minden hasáb szülője
    egyenletesen az előző mélység hasábjai közül."""
    counts = rng.choice(DEPTH_COUNTS)
    parents, prev = [], []
    for c in counts:
        level = []
        for _ in range(c):
            parents.append(rng.choice(prev) if prev else None)
            level.append(len(parents) - 1)
        prev = level
    return parents


def tops(parents, sizes):
    """Minden hasáb teteje a szülők és a magasságok alapján (x nem kell hozzá)."""
    z = bottoms([{"parent": p, "h": h} for p, (_, h) in zip(parents, sizes)])
    return [zi + h for zi, (_, h) in zip(z, sizes)]


def sample_sizes(rng, parents):
    """(w, h) hasábonként, 3 tizedesre kerekítve. Ha a torony HEIGHT_MAX-nál magasabb,
    minden magasságot arányosan kicsinyítünk egy SCALE_TO-ból sorsolt teljes magasságra.
    None, ha ettől egy hasáb H_RANGE alá menne, vagy a kerekítés után túl magas."""
    sizes = [(round(rng.uniform(*W_RANGE), 3), rng.uniform(*H_RANGE)) for _ in parents]
    top = max(tops(parents, sizes))
    if top > HEIGHT_MAX:
        scale = rng.uniform(*SCALE_TO) / top
        sizes = [(w, h * scale) for w, h in sizes]
    sizes = [(w, round(h, 3)) for w, h in sizes]
    if min(h for _, h in sizes) < H_RANGE[0] or max(tops(parents, sizes)) > HEIGHT_MAX:
        return None
    return sizes


def ancestors(parents, i):
    """i és minden őse a gyökérig (a gyökeret is beleértve)."""
    out = []
    while i is not None:
        out.append(i)
        i = parents[i]
    return out


def margin_at(dx, w_parent, w_block, c_sub):
    """(margó, oldal), ha a hasáb közepe dx-re van a szülő közepétől, és a részfájának
    tömegközéppontja c_sub-bal van a hasáb közepétől; az oldal a közelebbi perem.
    None, ha az érintkezés < MIN_CONTACT. Ugyanaz a képlet, mint a check_tree()-ben."""
    lo = max(-w_parent / 2, dx - w_block / 2)
    hi = min(w_parent / 2, dx + w_block / 2)
    if hi - lo < MIN_CONTACT - TOL:
        return None
    com = dx + c_sub
    margin = min(com - lo, hi - com) / (hi - lo)
    return margin, ("left" if com - lo < hi - com else "right")


def solve_offset(rng, target, side, w_parent, w_block, c_sub):
    """Egy dx, amelynél a margó = target és a közelebbi perem a 'side' oldalon van.
    A lehetséges dx-eken (érintkezés ≥ MIN_CONTACT) rácson keressük az előjelváltásokat,
    felezéssel pontosítunk, és a jó oldalú megoldások közül véletlenül választunk. None, ha nincs."""
    reach = (w_parent + w_block) / 2 - MIN_CONTACT
    xs = [-reach + 2 * reach * k / GRID for k in range(GRID + 1)]
    f = lambda dx: margin_at(dx, w_parent, w_block, c_sub)[0] - target
    found = []
    for a, b in zip(xs, xs[1:]):
        fa, fb = f(a), f(b)
        if fa == 0:
            root = a
        elif fa * fb < 0:
            for _ in range(60):
                mid = (a + b) / 2
                if f(a) * f(mid) <= 0:
                    b = mid
                else:
                    a = mid
            root = (a + b) / 2
        else:
            continue
        if margin_at(root, w_parent, w_block, c_sub)[1] == side:
            found.append(root)
    return rng.choice(found) if found else None


def place(rng, parents, sizes, u, direction):
    """A cél-margók sorsolása és az x-ek felülről lefelé. u: az instabil hasáb.
    Cél: u-nak [−MAX_MARGIN; −MARGIN] a kért irány oldalán; a többinek [STABLE_MIN; MAX_MARGIN],
    véletlen oldalon (csali megengedett). A gyökér x = 0. None, ha valamelyik nem oldható."""
    n = len(parents)
    mass = [w * h for w, h in sizes]
    pos = [None] * n                      # pos[i]: a részfa hasábjainak helye i közepéhez képest
    dxs = [0.0] * n                       # dxs[i]: i közepe a szülő közepéhez képest
    for i in reversed(range(n)):          # a gyerekek nagyobb sorszámúak → már készen vannak
        pos[i] = {i: 0.0}
        for k in range(i + 1, n):
            if parents[k] == i:
                pos[i].update({j: dxs[k] + x for j, x in pos[k].items()})
        if parents[i] is None:
            continue
        sub = pos[i]
        c_sub = sum(mass[j] * x for j, x in sub.items()) / sum(mass[j] for j in sub)
        if i == u:
            target, side = -rng.uniform(MARGIN, MAX_MARGIN), direction
        else:
            target, side = rng.uniform(STABLE_MIN, MAX_MARGIN), rng.choice(("left", "right"))
        dx = solve_offset(rng, target, side, sizes[parents[i]][0], sizes[i][0], c_sub)
        if dx is None:
            return None
        dxs[i] = dx
    xs = [0.0] * n
    for i in range(1, n):                 # a szülő x-e + a saját dx
        xs[i] = xs[parents[i]] + dxs[i]
    return [round(x, 3) + 0.0 for x in xs]


def gaps_ok(blocks):
    """Minden nem szülő–gyerek hasábpárra: ha z-ben átfednek vagy összeérnek,
    az x-hézag legalább SIBLING_GAP (ez az E5-öt is magában foglalja)."""
    z = bottoms(blocks)
    for j, b in enumerate(blocks):
        for i in range(j):
            if b["parent"] == i:
                continue
            a = blocks[i]
            if z[i] <= z[j] + b["h"] + TOL and z[j] <= z[i] + a["h"] + TOL:
                gap = max(a["x"] - a["w"] / 2 - (b["x"] + b["w"] / 2), b["x"] - b["w"] / 2 - (a["x"] + a["w"] / 2))
                if gap < SIBLING_GAP - TOL:
                    return False
    return True


def check_l3(blocks, direction):
    """Az összes l3-szabály egy kész toronyra; hibalista (üres = rendben), "ok: részlet" alakban.
    Ezt hívja a sorsoló, és később a check_towers is."""
    errors = []
    parents = [b["parent"] for b in blocks]
    if len(blocks) != N_BLOCKS or parents[0] is not None or any(
            p is None or not 0 <= p < i for i, p in enumerate(parents) if i > 0):
        return [f"shape: szülők {parents}"]
    d = depths(parents)
    counts = tuple(d.count(k) for k in range(max(d) + 1))
    if counts not in DEPTH_COUNTS or d != sorted(d):
        errors.append(f"shape: mélységek {counts}")
    if any(not W_RANGE[0] <= b["w"] <= W_RANGE[1] or not H_RANGE[0] <= b["h"] <= H_RANGE[1] for b in blocks):
        errors.append("size: méret a tartományon kívül")
    z = bottoms(blocks)
    if any(abs(b.get("z", -1) - zi) > 1e-6 for b, zi in zip(blocks, z)):
        errors.append("z: a tárolt z nem a szülő teteje")
    if max(zi + b["h"] for zi, b in zip(z, blocks)) > HEIGHT_MAX + TOL:
        errors.append("height: magasabb, mint HEIGHT_MAX")
    if any(abs(b["x"]) + b["w"] / 2 >= LATERAL for b in blocks):
        errors.append("lateral: oldalirányú korlát")
    result = check_tree(blocks)
    if result["verdict"] != "falls" or result["direction"] != direction:
        errors.append(f"falls: {result['verdict']} / {result.get('reason') or result.get('direction')}")
        return errors
    if any(abs(lv["margin"]) > MAX_MARGIN for lv in result["levels"]):
        errors.append("margin: |margó| > MAX_MARGIN")
    if any(lv["status"] == "stable" and lv["margin"] < STABLE_MIN for lv in result["levels"]):
        errors.append("stable_min: stabil margó < STABLE_MIN")
    if any(lv["hi"] - lv["lo"] < MIN_CONTACT - TOL for lv in result["levels"]):
        errors.append("contact: érintkezés < MIN_CONTACT")
    errors += [f"{r}: accept_l3" for r in accept_l3(blocks, result)]
    if not gaps_ok(blocks):
        errors.append("gap: hézag < SIBLING_GAP")
    return errors


def fall_kind(blocks, result):
    """"low", ha az instabil hasáb az 1. mélységen van, különben "high"."""
    return "low" if depths([b["parent"] for b in blocks])[result["level"]] == 1 else "high"


def sample_l3(rng, direction, fall, rejects):
    """Próbálkozás MAX_TRIES-ig; az elvetések okonként a rejects-be.
    fall: "low" / "high" – az instabil hasáb mélysége (FALLS).
    Visszatérés: (blocks, result); a hasáb: x, w, h, parent, z (3 tizedes)."""
    for _ in range(MAX_TRIES):
        parents = sample_shape(rng)
        sizes = sample_sizes(rng, parents)
        if sizes is None:
            reason = "size_scale"
        else:
            dummy = [{"parent": p, "h": h} for p, (_, h) in zip(parents, sizes)]
            top = highest(dummy)
            if top is None:
                reason = "top_tie"
            else:
                d = depths(parents)
                cand = [a for a in ancestors(parents, top) if (d[a] == 1) == (fall == "low") and a != 0]
                xs = place(rng, parents, sizes, rng.choice(cand), direction) if cand else None
                if not cand:
                    reason = "no_candidate"
                elif xs is None:
                    reason = "unsolvable"
                else:
                    z = bottoms(dummy)
                    blocks = [{"x": x, "w": w, "h": h, "parent": p, "z": round(zi, 3)}
                              for x, (w, h), p, zi in zip(xs, sizes, parents, z)]
                    errors = check_l3(blocks, direction)
                    if not errors:
                        return blocks, check_tree(blocks)
                    reason = errors[0].split(":")[0]
        rejects[reason] = rejects.get(reason, 0) + 1
    raise RuntimeError(f"{MAX_TRIES} próba után sincs megfelelő l3-torony ({direction}, {fall})")
