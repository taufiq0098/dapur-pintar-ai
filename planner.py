"""Backend: data resep (CSV) dan semua algoritma. Tidak berisi tampilan."""
import csv
import heapq
from itertools import count
from pathlib import Path
from random import Random
from time import perf_counter

CSV = Path(__file__).with_name("resep.csv")
A, MENU = {}, {}  # aksi: (menit, koki, kompor, prasyarat); menu: aksi tujuan


def baca_csv():
    with open(CSV, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def muat(rows):
    """Isi data aksi. Kembalikan pesan error, atau None jika data valid."""
    A.clear()
    MENU.clear()
    try:
        for r in rows:
            name = str(r["aksi"] or "").strip()
            if not name:
                continue
            pre = [p.strip() for p in str(r["prasyarat"] or "").split(";") if p.strip()]
            minutes = int(r["menit"])
            if minutes < 1:
                return f"Menit harus minimal 1: {name}"
            A[name] = (minutes, int(int(r["koki"]) > 0), int(int(r["kompor"]) > 0), pre)
            if str(r["menu"] or "").strip():
                MENU[str(r["menu"]).strip()] = name
    except (KeyError, TypeError, ValueError):
        return "Ada kolom kosong atau angka yang salah pada data resep."
    ok = set()
    for _ in A:
        ok |= {a for a in A if all(p in ok for p in A[a][3])}
    if len(ok) < len(A):
        return "Prasyarat salah nama atau berputar: " + ", ".join(set(A) - ok)


def gsp(goals):
    """Goal Stack Planning: satu aksi selesai dulu, baru aksi berikutnya."""
    stack = [(g, False) for g in reversed(goals)]
    done, plan, log = set(), [], []
    while stack:
        a, execute = stack.pop()
        if a in done:
            continue
        if execute:
            done.add(a)
            plan.append(a)
            log.append(f"Jalankan: {a}")
        else:
            log.append(f"Target: {a}. Syarat: {', '.join(A[a][3]) or 'tidak ada'}")
            stack.append((a, True))
            stack += [(p, False) for p in reversed(A[a][3])]
    t, sched = 0, {}
    for a in plan:
        sched[a] = t
        t += A[a][0]
    return sched, log


def rank(a, ids):
    """Panjang jalur terpanjang dari aksi a sampai akhir."""
    return A[a][0] + max((rank(b, ids) for b in ids if a in A[b][3]), default=0)


def makespan(sched):
    return max((t + A[a][0] for a, t in sched.items()), default=0)


def constraint_posting(ids, cooks, stoves):
    """Urutan parsial dari prasyarat; bentrok sumber daya diselesaikan dengan promotion."""
    log = [f"Step-addition: {a}" for a in ids]
    log += [f"Urutan sebab-akibat: {p} < {a}" for a in ids for p in A[a][3]]
    sched, t, posted = {}, 0, set()
    while len(sched) < len(ids):
        for a in sorted(ids, key=lambda x: -rank(x, ids)):
            _, c, s, pre = A[a]
            if a in sched or not all(p in sched and sched[p] + A[p][0] <= t for p in pre):
                continue
            busy = [x for x in sched if sched[x] + A[x][0] > t]
            for need, idx, cap, name in ((c, 1, cooks, "koki"), (s, 2, stoves, "kompor")):
                users = [x for x in busy if A[x][idx]]
                if need and len(users) >= cap:
                    first = min(users, key=lambda x: sched[x] + A[x][0])
                    if (first, a) not in posted:
                        posted.add((first, a))
                        log.append(f"Promotion: {first} < {a} (berebut {name})")
                    break
            else:
                sched[a] = t
        t += 1
    return sched, log


def astar(ids, cooks, stoves, mode="A*"):
    """Pencarian jadwal. A*: f = g + h. UCS: f = g. Greedy: f = h."""
    ranks = {a: rank(a, ids) for a in ids}
    tie = count()
    queue = [(0, next(tie), 0, {})]
    seen, expanded = set(), 0
    while queue:
        _, _, t, sched = heapq.heappop(queue)
        running = [a for a in sched if sched[a] + A[a][0] > t]
        key = (t, frozenset(sched), tuple(sorted((a, sched[a]) for a in running)))
        if key in seen:
            continue
        seen.add(key)
        expanded += 1
        if len(sched) == len(ids) and not running:
            return sched, expanded
        next_states = []
        for a in ids:
            _, c, s, pre = A[a]
            if (a not in sched
                    and all(p in sched and p not in running for p in pre)
                    and (not c or sum(A[x][1] for x in running) < cooks)
                    and (not s or sum(A[x][2] for x in running) < stoves)):
                next_states.append((t, {**sched, a: t}))
        if running:  # majukan waktu ke aksi yang paling cepat selesai
            next_states.append((min(sched[a] + A[a][0] for a in running), sched))
        for nt, ns in next_states:
            left = {a: ns[a] + A[a][0] - nt for a in ns if ns[a] + A[a][0] > nt}
            h_path = max(
                [ranks[a] for a in ids if a not in ns]
                + [r + ranks[a] - A[a][0] for a, r in left.items()], default=0)
            work = sum(r for a, r in left.items() if A[a][1]) + sum(
                A[a][0] for a in ids if a not in ns and A[a][1])
            h = max(h_path, work / cooks)
            f = {"A*": nt + h, "UCS": nt, "Greedy": h}[mode]
            heapq.heappush(queue, (f, next(tie), nt, ns))


def decode(order, cooks, stoves, dur=None):
    """Ubah urutan prioritas menjadi jadwal: tiap aksi ditaruh seawal mungkin."""
    dur = dur or {a: A[a][0] for a in order}
    sched, rest = {}, list(order)

    def fits(a, t):
        points = [t] + [v for v in sched.values() if t < v < t + dur[a]]
        for i, cap in ((1, cooks), (2, stoves)):
            if A[a][i] and any(sum(A[x][i] for x in sched if sched[x] <= p < sched[x] + dur[x]) >= cap
                               for p in points):
                return False
        return True

    while rest:
        a = next(x for x in rest if all(p in sched for p in A[x][3]))
        t = max([sched[p] + dur[p] for p in A[a][3]], default=0)
        while not fits(a, t):
            t = min(sched[x] + dur[x] for x in sched if sched[x] + dur[x] > t)
        sched[a] = t
        rest.remove(a)
    return sched


def hill_climbing(ids, cooks, stoves, restarts=8):
    """Tukar dua aksi, terima jika lebih baik; ulangi dari titik acak."""
    rng, best = Random(1), decode(ids, cooks, stoves)
    for _ in range(restarts):
        order = rng.sample(ids, len(ids))
        cost, better = makespan(decode(order, cooks, stoves)), True
        while better:
            better = False
            for i in range(len(order)):
                for j in range(i + 1, len(order)):
                    new = order[:]
                    new[i], new[j] = new[j], new[i]
                    c = makespan(decode(new, cooks, stoves))
                    if c < cost:
                        order, cost, better = new, c, True
        if cost < makespan(best):
            best = decode(order, cooks, stoves)
    return best


def ant_colony(ids, cooks, stoves, ants=15, rounds=25):
    """ACO: semut memilih urutan aksi; feromon menguat pada urutan terbaik."""
    rng, tau = Random(1), {(i, a): 1.0 for i in range(len(ids)) for a in ids}
    best, best_order, history = None, None, []
    for _ in range(rounds):
        for _ in range(ants):
            order = []
            while len(order) < len(ids):
                ready = [a for a in ids if a not in order and all(p in order for p in A[a][3])]
                weight = [tau[len(order), a] * rank(a, ids) ** 2 for a in ready]
                order.append(rng.choices(ready, weight)[0])
            sched = decode(order, cooks, stoves)
            if best is None or makespan(sched) < makespan(best):
                best, best_order = sched, order
        tau = {k: v * 0.9 for k, v in tau.items()}
        for i, a in enumerate(best_order):
            tau[i, a] += 1
        history.append(makespan(best))
    return best, history


def monte_carlo(sched, cooks, stoves, spread, runs=500):
    """Simulasi durasi acak (+/- spread) dengan urutan kerja yang sama."""
    rng, order = Random(1), sorted(sched, key=sched.get)
    out = []
    for _ in range(runs):
        dur = {a: A[a][0] * rng.uniform(1 - spread, 1 + spread) for a in order}
        start = decode(order, cooks, stoves, dur)
        out.append(max(start[a] + dur[a] for a in order))
    return sorted(out)


def valid(sched, ids, cooks, stoves):
    """Cek semua aksi terjadwal, prasyarat dipatuhi, dan sumber daya tidak bentrok."""
    if set(sched) != set(ids):
        return False
    if any(sched[p] + A[p][0] > sched[a] for a in ids for p in A[a][3]):
        return False
    return all(sum(A[a][i] for a in ids if sched[a] <= t < sched[a] + A[a][0]) <= cap
               for t in sched.values() for i, cap in ((1, cooks), (2, stoves)))


def evaluate(goals, cooks, stoves):
    """Bandingkan semua metode: lama masak, state diperiksa, waktu komputasi, validitas."""
    ids = list(gsp(goals)[0])
    methods = {"Goal Stack Planning": lambda: (gsp(goals)[0], None),
               "Constraint Posting": lambda: (constraint_posting(ids, cooks, stoves)[0], None)}
    methods["Hill Climbing"] = lambda: (hill_climbing(ids, cooks, stoves), None)
    methods["Ant Colony"] = lambda: (ant_colony(ids, cooks, stoves)[0], None)
    for m in ("UCS", "Greedy", "A*"):
        methods[m] = lambda m=m: astar(ids, cooks, stoves, m)
    rows = []
    for name, run in methods.items():
        start = perf_counter()
        sched, expanded = run()
        rows.append({"Metode": name, "Lama masak (menit)": makespan(sched),
                     "State diperiksa": expanded,
                     "Komputasi (ms)": round((perf_counter() - start) * 1000, 1),
                     "Valid": valid(sched, ids, cooks, stoves)})
    return rows
