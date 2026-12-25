"""Halaman pengenalan fitur, registrasi, dan login. Akun disimpan di users.csv."""
import csv
import hashlib
import hmac
import os
import re

import streamlit as st

import planner as p

USERS = p.CSV.with_name("users.csv")
FITUR = [
    ("01", "Tulis pekerjaanmu", "Isi nama, lama, dan syaratnya sendiri, atau ambil dari CSV."),
    ("02", "7 metode AI", "Goal Stack, Constraint Posting, A*, UCS, Greedy, Hill Climbing, Ant Colony."),
    ("03", "Mulai dari mana?", "Lihat pekerjaan yang harus dikerjakan paling awal."),
    ("04", "Urutan langkah", "Daftar bernomor lengkap dengan menit mulai dan selesai."),
    ("05", "Garis waktu", "Grafik yang menunjukkan pekerjaan yang berjalan bersamaan."),
    ("06", "Bandingkan metode", "Lihat metode mana yang menghasilkan waktu tercepat."),
]


def acak(sandi, salt):
    return hashlib.pbkdf2_hmac("sha256", sandi.encode(), bytes.fromhex(salt), 200_000).hex()


def baca():
    if not USERS.exists():
        return {}
    with open(USERS, newline="", encoding="utf-8") as f:
        return {r["username"]: r for r in csv.DictReader(f)}


def daftar(nama, sandi, ulang):
    if not re.fullmatch(r"[a-z0-9_]{3,20}", nama):
        return "Username 3-20 karakter: huruf, angka, atau garis bawah."
    if len(sandi) < 6:
        return "Kata sandi minimal 6 karakter."
    if sandi != ulang:
        return "Ulangan kata sandi tidak sama."
    if nama in baca():
        return "Username sudah dipakai."
    salt, baru = os.urandom(16).hex(), not USERS.exists()
    with open(USERS, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if baru:
            w.writerow(["username", "salt", "hash"])
        w.writerow([nama, salt, acak(sandi, salt)])


def cocok(nama, sandi):
    u = baca().get(nama)
    return bool(u) and hmac.compare_digest(u["hash"], acak(sandi, u["salt"]))


def pindah(halaman):
    st.session_state.halaman = halaman


def gerbang():
    """Kembalikan username jika sudah login; jika belum, tampilkan halaman depan."""
    s = st.session_state
    if s.get("user"):
        with st.sidebar:
            st.write(f"Masuk sebagai **{s.user}**")
            if st.button("Keluar", icon=":material/logout:", width="stretch"):
                s.clear()
                st.rerun()
        return s.user

    if s.get("halaman", "fitur") == "fitur":
        for baris in (FITUR[:3], FITUR[3:]):
            for kolom, (no, judul, isi) in zip(st.columns(3), baris):
                kolom.markdown(f'<div class="fitur"><i>{no}</i><b>{judul}</b><p>{isi}</p></div>',
                               unsafe_allow_html=True)
        st.button("MULAI SEKARANG", type="primary", width="stretch",
                  icon=":material/arrow_forward:", on_click=pindah, args=("akun",))
        st.stop()

    _, tengah, _ = st.columns([1, 2, 1])
    with tengah:
        with st.container(key="kartu_akun"):
            masuk, baru = st.tabs([":material/login: Masuk", ":material/person_add: Daftar"])
            with masuk, st.form("masuk"):
                nama = st.text_input("Username").strip().lower()
                sandi = st.text_input("Kata sandi", type="password")
                if st.form_submit_button("Masuk", width="stretch"):
                    if cocok(nama, sandi):
                        s.user = nama
                        st.rerun()
                    st.error("Username atau kata sandi salah.")
            with baru, st.form("daftar"):
                nama = st.text_input("Username baru").strip().lower()
                sandi = st.text_input("Kata sandi baru", type="password")
                ulang = st.text_input("Ulangi kata sandi", type="password")
                if st.form_submit_button("Buat akun", width="stretch"):
                    pesan = daftar(nama, sandi, ulang)
                    if pesan:
                        st.error(pesan)
                    else:
                        st.success("Akun dibuat. Silakan buka tab Masuk.")
        st.button("Lihat fitur", icon=":material/arrow_back:", on_click=pindah, args=("fitur",))
    st.stop()
