"""Frontend Streamlit. Jalankan: python -m streamlit run app.py"""
from html import escape

import altair as alt
import pandas as pd
import streamlit as st

import akun
import planner as p

COLS = ["aksi", "menit", "koki", "kompor", "prasyarat", "menu"]

# tema ditulis otomatis; berlaku setelah aplikasi dijalankan ulang
TEMA = """[theme]
base = "dark"
primaryColor = "#06b6d4"
backgroundColor = "#0b1220"
secondaryBackgroundColor = "#172236"
textColor = "#e2e8f0"
"""
config = p.CSV.with_name(".streamlit") / "config.toml"
if not config.exists() or config.read_text() != TEMA:
    config.parent.mkdir(exist_ok=True)
    config.write_text(TEMA)

st.set_page_config(page_title="Dapur Pintar AI", page_icon=":material/bolt:", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;600;800;900&display=swap');
.stApp,.stApp p,.stApp label,.stApp button,.stApp input,h1,h2,h3,.hero,.step{font-family:'Outfit',sans-serif}
.stApp{background:radial-gradient(55rem 35rem at 0% 0%,#1d4ed840,transparent 60%),radial-gradient(50rem 35rem at 100% 15%,#06b6d430,transparent 60%),linear-gradient(#0b1220,#0b1220);background-attachment:fixed}
[data-testid="stHeader"]{background:transparent}
.block-container{max-width:1180px;padding-top:3.5rem}
.hero{text-align:center;padding:26px 10px 34px}
.hero .pill{display:inline-block;background:#1e293b;color:#fff;border-radius:40px;padding:7px 18px;font-size:.85rem}
.hero .title{font-size:clamp(2.6rem,7vw,5.2rem);font-weight:900;line-height:1.1;letter-spacing:-2px;margin:14px 0 6px;background:linear-gradient(90deg,#60a5fa,#22d3ee,#34d399);-webkit-background-clip:text;background-clip:text;color:transparent}
.hero .sub{font-size:1.15rem;color:#94a3b8}
.hero .chip{display:inline-block;color:#e2e8f0;background:#111b2e;border:1px solid #22d3ee55;border-radius:10px;padding:8px 18px;margin:14px 4px 0;font-weight:600;box-shadow:0 8px 20px #2563eb1f}
[class*="st-key-kartu"]{background:#111b2ecc;backdrop-filter:blur(18px);border:1px solid #22d3ee33;border-radius:18px;padding:26px;box-shadow:0 24px 60px #2563eb22}
[data-testid="stForm"]{border:none;padding:0}
h3{font-weight:800}
.stButton button,[data-testid="stFormSubmitButton"] button{border-radius:10px;font-weight:600;min-height:46px;transition:.2s}
.stButton button:hover,[data-testid="stFormSubmitButton"] button:hover{transform:translateY(-2px);box-shadow:0 10px 24px #2563eb40}
[data-testid="stFormSubmitButton"] button{background:#1e293b;border:none}
[data-testid="stFormSubmitButton"] button p{color:#fff}
[data-testid="stBaseButton-primary"]{background:linear-gradient(90deg,#2563eb,#0891b2,#10b981);border:none;min-height:62px}
[data-testid="stBaseButton-primary"] p{font-size:1.2rem;font-weight:800;letter-spacing:1px}
[data-testid="stMetric"]{border-radius:28px;padding:22px 26px;background:linear-gradient(135deg,#2563eb,#1d4ed8);box-shadow:0 18px 40px #2563eb40}
[data-testid="stColumn"]:nth-child(2) [data-testid="stMetric"]{background:linear-gradient(135deg,#0891b2,#0e7490)}
[data-testid="stColumn"]:nth-child(3) [data-testid="stMetric"]{background:linear-gradient(135deg,#047857,#059669)}
[data-testid="stMetric"] *{color:#fff!important}
[data-testid="stMetricValue"]{font-weight:900}
.first{background:#1e293b;color:#fff;border-radius:22px;padding:20px 26px;margin-bottom:10px;font-size:1.25rem;border-left:8px solid #22d3ee}
.step{display:flex;gap:16px;align-items:center;background:#111b2e;border:1px solid #22d3ee33;border-radius:14px;padding:10px 20px 10px 10px;margin-bottom:10px;box-shadow:0 8px 22px #2563eb1a}
.step i{background:linear-gradient(135deg,#2563eb,#0891b2);color:#fff;font-style:normal;font-weight:800;border-radius:50%;width:42px;height:42px;display:grid;place-items:center;flex:none}
.step b{flex:1}.step small{background:#0e3a4a;color:#67e8f9;border-radius:20px;padding:5px 14px;font-weight:600}
.fitur{background:#111b2e;border:1px solid #22d3ee33;border-radius:18px;padding:22px;min-height:180px;margin-bottom:8px}
.fitur i{font-style:normal;font-weight:900;color:#22d3ee;font-size:1.6rem}.fitur b{display:block;color:#e2e8f0;font-size:1.15rem;margin:8px 0}.fitur p{color:#94a3b8;margin:0}
</style><div class="hero"><span class="pill">AI Planning × Heuristic Search</span>
<div class="title">Dapur Pintar AI</div>
<div class="sub">Tulis pekerjaanmu, biar AI yang mengatur urutannya.</div>
<span class="chip">01  Isi</span><span class="chip">02  Susun</span><span class="chip">03  Masak</span></div>""", unsafe_allow_html=True)


user = akun.gerbang()
DATA = p.CSV.with_name(f"data_{user}.csv")  # tiap akun punya daftar sendiri


def simpan():
    pd.DataFrame(st.session_state.tugas, columns=COLS).to_csv(DATA, index=False)
    st.session_state.tampil = False


if "tugas" not in st.session_state:
    st.session_state.tampil = False
    st.session_state.tugas = (pd.read_csv(DATA, dtype=str).fillna("").to_dict("records")
                              if DATA.exists() else [])
tugas = st.session_state.tugas
nama = [t["aksi"] for t in tugas]

left, right = st.columns([2, 3], gap="large")
with left, st.container(key="kartu_tambah"):
    st.subheader(":material/add_task: Tambah pekerjaan")
    tulis, dari_csv = st.tabs([":material/edit: Tulis sendiri", ":material/folder_open: Ambil dari CSV"])
    with tulis:
        st.caption("Isi nama pekerjaan, lalu klik Tambahkan.")
        with st.form("tambah", clear_on_submit=True):
            aksi = st.text_input("Apa yang mau dikerjakan?", placeholder="contoh: Potong bawang")
            menit = st.number_input("Lamanya (menit)", 1, 240, 5)
            koki = st.checkbox("Harus dikerjakan sendiri (tidak bisa ditinggal)", True)
            kompor = st.checkbox("Memakai kompor")
            setelah = st.multiselect("Baru bisa dimulai setelah…", nama)
            if st.form_submit_button("Tambahkan", icon=":material/add:", width="stretch"):
                aksi = aksi.strip().replace(";", ",")
                if not aksi or aksi.lower() in [n.lower() for n in nama]:
                    st.error("Nama kosong atau sudah ada.")
                else:
                    tugas.append(dict(zip(COLS, [aksi, str(menit), str(int(koki)), str(int(kompor)),
                                                 ";".join(setelah), ""])))
                    simpan()
                    st.rerun()
    with dari_csv:
        resep = {r["aksi"]: {k: str(r[k] or "") for k in COLS} for r in p.baca_csv()}
        st.caption("Isi file resep.csv. Geser tabel untuk melihat semuanya.")
        st.dataframe(pd.DataFrame(resep.values(), columns=COLS), hide_index=True, width="stretch")
        pilih = st.multiselect("Pilih pekerjaan yang mau dimasukkan", list(resep))
        if st.button("Masukkan yang dipilih", icon=":material/playlist_add:", width="stretch", disabled=not pilih):
            def ambil(x):  # syaratnya ikut dimasukkan lebih dulu
                if x not in resep or x in [t["aksi"] for t in tugas]:
                    return
                for syarat in resep[x]["prasyarat"].split(";"):
                    ambil(syarat.strip())
                tugas.append(dict(resep[x]))

            for x in pilih:
                ambil(x)
            simpan()
            st.rerun()
with right, st.container(key="kartu_daftar"):
    st.subheader(f":material/checklist: Daftar pekerjaan ({len(tugas)})")
    if tugas:
        st.dataframe(pd.DataFrame([{
            "Pekerjaan": t["aksi"], "Menit": int(t["menit"]),
            "Sendiri": "Ya" if t["koki"] == "1" else "–", "Kompor": "Ya" if t["kompor"] == "1" else "–",
            "Setelah": t["prasyarat"].replace(";", ", ") or "–"} for t in tugas]),
            hide_index=True, width="stretch")
        hapus = st.selectbox("Hapus pekerjaan", nama, index=None, placeholder="Pilih yang mau dihapus")
        if hapus and st.button("Hapus", icon=":material/delete:"):
            tugas[:] = [t for t in tugas if t["aksi"] != hapus]
            for t in tugas:
                t["prasyarat"] = ";".join(x for x in t["prasyarat"].split(";") if x != hapus)
            simpan()
            st.rerun()
    else:
        st.info("Belum ada pekerjaan. Isi formulir di kiri, atau pakai contoh.")
    a, b = st.columns(2)
    if a.button("Pakai contoh", width="stretch"):
        tugas[:] = [{k: str(r[k] or "") for k in COLS} for r in p.baca_csv()[:5]]
        simpan()
        st.rerun()
    if b.button("Kosongkan semua", width="stretch"):
        tugas.clear()
        simpan()
        st.rerun()

AUTO = "Otomatis (pilih yang tercepat)"
with st.container(key="kartu_atur"):
    st.subheader(":material/tune: Pengaturan dapur")
    c1, c2, c3 = st.columns(3, gap="large")
    cooks = c1.slider(":material/group: Jumlah orang yang memasak", 1, 3, 1)
    stoves = c2.slider(":material/local_fire_department: Jumlah kompor", 1, 3, 2)
    pilihan = c3.selectbox(":material/memory: Metode / algoritma", [AUTO, "Goal Stack", "Constraint Posting", "A*", "UCS",
                                                 "Greedy", "Hill Climbing", "Ant Colony"])
    if st.button("SUSUN JADWAL", icon=":material/bolt:", type="primary", width="stretch", disabled=not tugas):
        st.session_state.tampil = True
if not (st.session_state.tampil and tugas):
    st.stop()

error = p.muat(tugas)
if error:
    st.error(error)
    st.stop()
g_sched = p.gsp(list(p.A))[0]
ids = list(g_sched)
results = {"Constraint Posting": p.constraint_posting(ids, cooks, stoves)[0],
           "Hill Climbing": p.hill_climbing(ids, cooks, stoves),
           "Ant Colony": p.ant_colony(ids, cooks, stoves)[0]}
if len(ids) <= 11:
    results = {"A*": p.astar(ids, cooks, stoves)[0], **results}
    if pilihan in ("UCS", "Greedy"):
        results[pilihan] = p.astar(ids, cooks, stoves, pilihan)[0]
if pilihan == "Goal Stack":
    method, sched = pilihan, g_sched
elif pilihan in results:
    method, sched = pilihan, results[pilihan]
else:
    method = min(results, key=lambda m: p.makespan(results[m]))
    sched = results[method]
    if pilihan != AUTO:
        st.warning(f"{pilihan} hanya untuk maksimal 11 pekerjaan. Dipakai {method}.")
total = p.makespan(sched)

st.divider()
m1, m2, m3 = st.columns(3)
m1.metric(":material/timer: Selesai dalam", f"{total} menit")
m2.metric(":material/trending_down: Hemat dibanding satu per satu", f"{p.makespan(g_sched) - total} menit")
m3.metric(":material/memory: Metode dipakai", method)

st.subheader(":material/play_circle: Mulai dari ini")
for a, t in sched.items():
    if t == 0:
        st.markdown(f'<div class="first"><b>{escape(a)}</b> ({p.A[a][0]} menit)</div>', unsafe_allow_html=True)

st.subheader(":material/format_list_numbered: Urutan langkah")
order = sorted(sched, key=sched.get)
for i, a in enumerate(order, 1):
    st.markdown(f'<div class="step"><i>{i}</i><b>{escape(a)}</b>'
                f'<small>menit {sched[a]} – {sched[a] + p.A[a][0]}</small></div>', unsafe_allow_html=True)

st.subheader(":material/timeline: Garis waktu")
df = pd.DataFrame([{"Pekerjaan": a, "Mulai": sched[a], "Selesai": sched[a] + p.A[a][0],
                    "Jenis": "Dikerjakan sendiri" if p.A[a][1] else "Bisa ditinggal"} for a in order])
st.altair_chart(alt.Chart(df).mark_bar(cornerRadius=6).encode(
    x=alt.X("Mulai:Q", title="Menit"), x2="Selesai:Q", y=alt.Y("Pekerjaan:N", sort=None, title=None),
    color=alt.Color("Jenis:N", scale=alt.Scale(domain=["Dikerjakan sendiri", "Bisa ditinggal"],
                    range=["#3b82f6", "#22d3ee"]), legend=alt.Legend(orient="top", title=None)),
    tooltip=list(df.columns)).properties(height=44 * len(df) + 40), width="stretch")

with st.expander("Perbandingan metode", icon=":material/bar_chart:"):
    comp = pd.DataFrame([{"Metode": "Goal Stack (satu per satu)", "Menit": p.makespan(g_sched)}]
                        + [{"Metode": m, "Menit": p.makespan(s)} for m, s in results.items()])
    st.dataframe(comp, hide_index=True)
    st.bar_chart(comp, x="Metode", y="Menit", color="#22d3ee")
