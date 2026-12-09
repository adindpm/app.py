"""Dashboard SPK: Pemilihan Varian Rasa Mie Instan dengan AHP.

Jalankan:
    pip install streamlit pandas numpy altair
    streamlit run app.py

Seluruh data adalah SIMULASI (sama seperti pada makalah).
"""
import numpy as np
import pandas as pd

# ====================================================================
# DATA & LOGIKA AHP (tanpa Streamlit, supaya mudah diuji)
# ====================================================================
RI = {3: 0.58, 4: 0.90, 5: 1.12}  # Random Index (Saaty, 1980)
KRITERIA = ["Rasa", "Harga", "Kepedasan", "Natrium"]
KODE = ["A1", "A2", "A3", "A4", "A5"]

DATA = pd.DataFrame({
    "Kode": KODE,
    "Alternatif": ["Indomie Mi Goreng Original", "Mie Sedaap Goreng Original", "Indomie Mi Goreng Ayam Geprek",
                   "Mie Sedaap Korean Spicy Chicken", "Samyang Hot Chicken Ramen"],
    "Skor rasa": [4.6, 4.0, 4.3, 3.7, 3.5],
    "Favorit (%)": [40, 17, 23, 13, 7],
    "Harga (Rp)": [3400, 3000, 4000, 4800, 11500],
    "Pedas (1-5)": [2, 2, 3, 4, 5],
    "Natrium (mg)": [840, 1020, 850, 1180, 1350],
})

MATRIKS_ALT = {
    "Rasa": [[1, 3, 2, 3, 4], [1/3, 1, 1/2, 2, 3], [1/2, 2, 1, 2, 3], [1/3, 1/2, 1/2, 1, 2], [1/4, 1/3, 1/3, 1/2, 1]],
    "Harga": [[1, 1/2, 2, 3, 7], [2, 1, 3, 4, 8], [1/2, 1/3, 1, 2, 5], [1/3, 1/4, 1/2, 1, 4], [1/7, 1/8, 1/5, 1/4, 1]],
    "Kepedasan": [[1, 1, 1/3, 1, 2], [1, 1, 1/3, 1, 2], [3, 3, 1, 3, 5], [1, 1, 1/3, 1, 2], [1/2, 1/2, 1/5, 1/2, 1]],
    "Natrium": [[1, 2, 1, 3, 4], [1/2, 1, 1/2, 2, 3], [1, 2, 1, 3, 4], [1/3, 1/2, 1/3, 1, 2], [1/4, 1/3, 1/4, 1/2, 1]],
}

PASANGAN = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]
NILAI_DASAR = [2, 3, 4, 2, 3, 2]  # Tabel 4.2 pada makalah

PROFIL = {
    "Hemat": [0.20, 0.50, 0.10, 0.20],
    "Rasa utama": [0.60, 0.15, 0.15, 0.10],
    "Rendah natrium": [0.25, 0.15, 0.10, 0.50],
    "Bobot sama": [0.25, 0.25, 0.25, 0.25],
}

SAATY_OPSI = ["1/9", "1/8", "1/7", "1/6", "1/5", "1/4", "1/3", "1/2", "1", "2", "3", "4", "5", "6", "7", "8", "9"]


def ke_float(s):
    if "/" in s:
        a, b = s.split("/")
        return float(a) / float(b)
    return float(s)


def matriks_kriteria(nilai):
    """Bangun matriks resiprokal 4x4 dari 6 nilai pasangan (segitiga atas)."""
    M = np.ones((4, 4))
    for (i, j), v in zip(PASANGAN, nilai):
        M[i, j] = v
        M[j, i] = 1 / v
    return M


def hitung_ahp(M):
    """Jumlah kolom, normalisasi, bobot, lambda_max, CI, CR."""
    M = np.array(M, dtype=float)
    n = len(M)
    jumlah = M.sum(axis=0)
    N = M / jumlah
    w = N.mean(axis=1)
    lam = float((M @ w / w).mean())
    ci = (lam - n) / (n - 1)
    cr = ci / RI[n] if n in RI else 0.0
    return jumlah, N, w, lam, ci, cr


def bobot_lokal(matriks_alt):
    """Matriks (alternatif x kriteria) berisi bobot lokal."""
    return np.array([hitung_ahp(matriks_alt[k])[2] for k in KRITERIA]).T


def skor_akhir(w_kriteria, V):
    return V @ np.array(w_kriteria)


def idn(x, d=4):
    return f"{x:.{d}f}".replace(".", ",")


# ====================================================================
# UI STREAMLIT
# ====================================================================
if __name__ == "__main__" or "streamlit" in __import__("sys").modules:
    import altair as alt
    import streamlit as st

    st.set_page_config(page_title="SPK Mie Instan (AHP)", page_icon="🍜", layout="wide")
    st.title("🍜 SPK Pemilihan Varian Rasa Mie Instan")
    st.caption("Metode Analytical Hierarchy Process (AHP). Seluruh data dan penilaian adalah SIMULASI untuk ilustrasi metode.")

    V = bobot_lokal(MATRIKS_ALT)

    # ---------------- Sidebar: bobot kriteria ----------------
    st.sidebar.header("Bobot kriteria")
    mode = st.sidebar.radio("Sumber bobot", ["Matriks AHP", "Profil bobot", "Atur sendiri"])
    cr_krit = None
    if mode == "Matriks AHP":
        st.sidebar.caption("Atur seberapa penting kriteria baris dibanding kriteria kolom (skala Saaty).")
        nilai = []
        for (i, j), d in zip(PASANGAN, NILAI_DASAR):
            pilih = st.sidebar.select_slider(f"{KRITERIA[i]} vs {KRITERIA[j]}", options=SAATY_OPSI, value=str(d), key=f"p{i}{j}")
            nilai.append(ke_float(pilih))
        MK = matriks_kriteria(nilai)
        _, _, w_krit, lam_k, ci_k, cr_krit = hitung_ahp(MK)
        nama_bobot = "Matriks AHP"
    elif mode == "Profil bobot":
        nama_bobot = st.sidebar.selectbox("Profil", list(PROFIL))
        w_krit = np.array(PROFIL[nama_bobot])
    else:
        nama_bobot = "Atur sendiri"
        mentah = [st.sidebar.slider(k, 0, 100, 25, key=f"w_{k}") for k in KRITERIA]
        w_krit = np.array(mentah, dtype=float)
        w_krit = w_krit / w_krit.sum() if w_krit.sum() > 0 else np.full(4, 0.25)

    skor = skor_akhir(w_krit, V)
    urut = np.argsort(-skor)

    # ---------------- Ringkasan ----------------
    c1, c2, c3 = st.columns(3)
    top = urut[0]
    c1.metric("Peringkat 1", DATA["Alternatif"][top])
    c2.metric("Skor akhir", idn(skor[top]))
    if cr_krit is not None:
        c3.metric("CR kriteria", idn(cr_krit), "Konsisten" if cr_krit < 0.1 else "Tidak konsisten", delta_color="normal" if cr_krit < 0.1 else "inverse")
    else:
        c3.metric("Sumber bobot", nama_bobot)
    if cr_krit is not None and cr_krit >= 0.1:
        st.warning("CR kriteria sama dengan atau lebih dari 0,1. Penilaian perlu direvisi sebelum hasilnya dipakai.")

    tab1, tab2, tab3, tab4, tab5 = st.tabs(["Peringkat", "Data alternatif", "Bobot & konsistensi", "Sensitivitas", "Tentang"])

    # ---------------- Tab 1: Peringkat ----------------
    with tab1:
        hasil = pd.DataFrame({
            "Peringkat": np.arange(1, 6),
            "Kode": DATA["Kode"][urut].values,
            "Alternatif": DATA["Alternatif"][urut].values,
            "Skor": skor[urut],
        })
        kiri, kanan = st.columns([1, 1])
        with kiri:
            st.subheader("Peringkat alternatif")
            st.dataframe(hasil, hide_index=True, use_container_width=True, column_config={
                "Skor": st.column_config.ProgressColumn("Skor", min_value=0.0, max_value=float(max(skor)) * 1.1, format="%.4f")})
            st.download_button("Unduh hasil (CSV)", hasil.to_csv(index=False).encode("utf-8"), "peringkat_ahp.csv", "text/csv")
        with kanan:
            st.subheader("Kontribusi tiap kriteria")
            kontribusi = pd.DataFrame(V * w_krit, columns=KRITERIA)
            kontribusi["Alternatif"] = DATA["Kode"]
            panjang = kontribusi.melt("Alternatif", var_name="Kriteria", value_name="Kontribusi")
            grafik = alt.Chart(panjang).mark_bar().encode(
                y=alt.Y("Alternatif:N", sort=list(DATA["Kode"][urut])),
                x=alt.X("Kontribusi:Q", title="Skor akhir"),
                color=alt.Color("Kriteria:N", sort=KRITERIA),
                tooltip=["Alternatif", "Kriteria", alt.Tooltip("Kontribusi:Q", format=".4f")])
            st.altair_chart(grafik, use_container_width=True)

    # ---------------- Tab 2: Data ----------------
    with tab2:
        st.subheader("Data alternatif (simulasi)")
        st.dataframe(DATA, hide_index=True, use_container_width=True, column_config={
            "Harga (Rp)": st.column_config.NumberColumn(format="Rp%d")})
        st.caption("Kepedasan dinilai dari kesesuaiannya dengan preferensi pedas sedang (tingkat 3). Harga dan natrium: makin rendah makin baik.")

    # ---------------- Tab 3: Bobot & konsistensi ----------------
    with tab3:
        st.subheader("Bobot kriteria")
        df_w = pd.DataFrame({"Kriteria": KRITERIA, "Bobot": w_krit})
        st.altair_chart(alt.Chart(df_w).mark_bar().encode(
            x=alt.X("Kriteria:N", sort=KRITERIA), y="Bobot:Q", tooltip=["Kriteria", alt.Tooltip("Bobot:Q", format=".4f")]),
            use_container_width=True)
        st.subheader("Matriks perbandingan berpasangan")
        pilih = st.selectbox("Pilih matriks", ["Kriteria"] + KRITERIA)
        if pilih == "Kriteria":
            M = matriks_kriteria(nilai) if mode == "Matriks AHP" else matriks_kriteria(NILAI_DASAR)
            if mode != "Matriks AHP":
                st.caption("Menampilkan matriks kriteria dasar (Tabel 4.2). Bobot di sidebar memakai mode lain.")
            lab = KRITERIA
        else:
            M = np.array(MATRIKS_ALT[pilih])
            lab = KODE
        jumlah, N, w, lam, ci, cr = hitung_ahp(M)
        st.write("Matriks")
        st.dataframe(pd.DataFrame(M, index=lab, columns=lab).round(3), use_container_width=True)
        st.write("Normalisasi dan bobot")
        tabel_n = pd.DataFrame(N, index=lab, columns=lab).round(4)
        tabel_n["Bobot"] = w.round(4)
        st.dataframe(tabel_n, use_container_width=True)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("λmax", idn(lam))
        m2.metric("CI", idn(ci))
        m3.metric("CR", idn(cr))
        m4.metric("Status", "Konsisten" if cr < 0.1 else "Tidak konsisten")
        st.write("Ringkasan CR seluruh matriks alternatif")
        ringkas = pd.DataFrame({"Matriks": KRITERIA, "CR": [hitung_ahp(MATRIKS_ALT[k])[5] for k in KRITERIA]})
        ringkas["Status"] = np.where(ringkas["CR"] < 0.1, "Konsisten", "Tidak konsisten")
        st.dataframe(ringkas, hide_index=True, use_container_width=True, column_config={"CR": st.column_config.NumberColumn(format="%.4f")})

    # ---------------- Tab 4: Sensitivitas ----------------
    with tab4:
        st.subheader("Skor pada tiap profil bobot")
        _, _, w_dasar, _, _, _ = hitung_ahp(matriks_kriteria(NILAI_DASAR))
        semua = {"Dasar": w_dasar, **{k: np.array(v) for k, v in PROFIL.items()}}
        baris, panjang_p = [], []
        for nama, wv in semua.items():
            sc = skor_akhir(wv, V)
            baris.append({"Profil": nama, **{k: float(s) for k, s in zip(KODE, sc)}, "Urutan": ", ".join(DATA["Kode"][np.argsort(-sc)])})
            panjang_p += [{"Profil": nama, "Alternatif": k, "Skor": float(s)} for k, s in zip(KODE, sc)]
        st.dataframe(pd.DataFrame(baris), hide_index=True, use_container_width=True,
                     column_config={k: st.column_config.NumberColumn(format="%.4f") for k in KODE})
        st.altair_chart(alt.Chart(pd.DataFrame(panjang_p)).mark_bar().encode(
            x=alt.X("Profil:N", sort=list(semua), axis=alt.Axis(labelAngle=0)), xOffset="Alternatif:N", y="Skor:Q",
            color="Alternatif:N", tooltip=["Profil", "Alternatif", alt.Tooltip("Skor:Q", format=".4f")]),
            use_container_width=True)

        st.subheader("Uji perubahan penilaian")

        def ubah(M, i, j, v):
            M = [r[:] for r in M]
            M[i][j] = v
            M[j][i] = 1 / v
            return M

        K0 = matriks_kriteria(NILAI_DASAR).tolist()
        skenario = [
            ("A. Penilaian dasar", K0, MATRIKS_ALT, 5),
            ("B. Rasa terhadap harga 2 → 1", ubah(K0, 0, 1, 1), MATRIKS_ALT, 5),
            ("C. Rasa terhadap harga 2 → 3", ubah(K0, 0, 1, 3), MATRIKS_ALT, 5),
            ("D. Harga A1 terhadap A2 0,50 → 1", K0, {**MATRIKS_ALT, "Harga": ubah(MATRIKS_ALT["Harga"], 0, 1, 1)}, 5),
            ("E. Alternatif A5 dihapus", K0, {k: [r[:4] for r in v[:4]] for k, v in MATRIKS_ALT.items()}, 4),
        ]
        out = []
        for nama, Kx, Mx, n_alt in skenario:
            _, _, wx, _, _, crx = hitung_ahp(Kx)
            Vx = bobot_lokal(Mx)
            sx = skor_akhir(wx, Vx)
            crs = [crx] + [hitung_ahp(Mx[k])[5] for k in KRITERIA]
            out.append({"Skenario": nama, "CR terbesar": max(crs), **{k: float(sx[i]) for i, k in enumerate(KODE[:n_alt])},
                        "Urutan": ", ".join(KODE[i] for i in np.argsort(-sx))})
        st.dataframe(pd.DataFrame(out), hide_index=True, use_container_width=True,
                     column_config={c: st.column_config.NumberColumn(format="%.4f") for c in ["CR terbesar"] + KODE})

    # ---------------- Tab 5: Tentang ----------------
    with tab5:
        st.markdown("""
**Alur perhitungan AHP**
1. Susun hierarki: tujuan, 4 kriteria (rasa, harga, kepedasan, natrium), dan 5 alternatif.
2. Bandingkan unsur secara berpasangan dengan skala Saaty 1 sampai 9.
3. Normalisasi matriks lalu rata-ratakan baris untuk memperoleh bobot.
4. Uji konsistensi: CI = (λmax − n) / (n − 1) dan CR = CI / RI. Penilaian konsisten bila CR < 0,1.
5. Sintesis: skor akhir = Σ (bobot kriteria × bobot lokal alternatif).

**Catatan**
- Data alternatif dan seluruh penilaian perbandingan adalah simulasi dan dinilai oleh satu penilai.
- Dashboard ini mengikuti perhitungan pada makalah (Tabel 4.2 sampai 6.5).
""")
