import hmac

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests
import streamlit as st

st.set_page_config(
    page_title="Dashboard Penjualan (Secure BI)",
    page_icon="📊",
    layout="wide",
)


# ==================== LAYER 3: PASSWORD GATE ====================
def check_password() -> bool:
    expected_pw = st.secrets.get("APP_PASSWORD", "")
    if not expected_pw:
        return True

    if st.session_state.get("authenticated", False):
        return True

    st.title("🔐 Login Dashboard Penjualan")
    st.caption("Akses terbatas — masukkan kata sandi untuk memuat data dari Google Sheets.")

    with st.form("login_form"):
        pw_input = st.text_input("Kata Sandi", type="password")
        submitted = st.form_submit_button("Masuk")

    if submitted:
        if hmac.compare_digest(pw_input, str(expected_pw)):
            st.session_state["authenticated"] = True
            st.rerun()
        else:
            st.error("Kata sandi salah.")

    return False


DEFAULT_API_URL = (
    "https://script.google.com/macros/s/"
    "AKfycbwcgS34uqaWRKRmezpA_rQguZE2F_mozAXpvEfrYiNfq0OARtD7TZrZq8DHeeCmS65u/exec"
)


# ==================== LAYER 2: SECURE API CLIENT ====================
@st.cache_data(ttl=300, show_spinner="Mengambil data matang dari Apps Script API...")
def fetch_kimball_data(action: str = "get_data") -> dict:
    api_url = st.secrets.get("API_URL", DEFAULT_API_URL)
    api_token = st.secrets["API_TOKEN"]

    resp = requests.post(
        api_url,
        json={"token": api_token, "action": action},
        timeout=30,
    )
    resp.raise_for_status()
    payload = resp.json()

    if not payload.get("ok"):
        raise RuntimeError(payload.get("error", "API mengembalikan status gagal."))

    return payload


BULAN_ID = {
    1: "01-Jan", 2: "02-Feb", 3: "03-Mar", 4: "04-Apr",
    5: "05-Mei", 6: "06-Jun", 7: "07-Jul", 8: "08-Agu",
    9: "09-Sep", 10: "10-Okt", 11: "11-Nov", 12: "12-Des",
}


def normalize_bulan(val) -> str:
    s = str(val).strip()
    if "T" in s and len(s) >= 10:
        dt = pd.to_datetime(s, errors="coerce", utc=True)
        if pd.notna(dt):
            dt_wib = dt.tz_convert("Asia/Jakarta")
            return BULAN_ID.get(dt_wib.month, s)
    return s


def format_angka(value: float) -> str:
    return f"{value:,.0f}".replace(",", ".")


def format_rupiah(value: float) -> str:
    return f"Rp {format_angka(value)}"


def main() -> None:
    if not check_password():
        st.stop()

    st.title("📊 Dashboard Penjualan")
    st.caption("Arsitektur BI Kimball Aman: Google Sheets (Privat) → Apps Script (doPost + Token) → Streamlit")

    with st.sidebar:
        st.header("🔄 Sinkronisasi Data")
        col_btn1, col_btn2 = st.columns(2)
        if col_btn1.button("Refresh Cache", width="stretch"):
            fetch_kimball_data.clear()
            st.rerun()
        if col_btn2.button("Sync ETL", width="stretch"):
            fetch_kimball_data.clear()
            try:
                fetch_kimball_data(action="sync")
                st.success("ETL berhasil dijalankan!")
            except Exception as exc:
                st.error(f"Gagal sync: {exc}")

    try:
        payload = fetch_kimball_data(action="get_data")
    except KeyError as missing:
        st.error(
            f"Konfigurasi secret {missing} belum diisi. "
            "Tambahkan `API_URL`, `API_TOKEN`, dan `APP_PASSWORD` di `.streamlit/secrets.toml` atau Streamlit Cloud Secrets."
        )
        st.stop()
    except Exception as exc:
        st.error(f"Gagal mengambil data dari API: {exc}")
        st.stop()

    meta = payload.get("meta", {})
    data = pd.DataFrame(payload.get("data", []))
    quarantine = pd.DataFrame(payload.get("quarantine", []))

    with st.sidebar:
        st.info(
            f"**Last Sync:** {meta.get('last_sync', '-')}\n\n"
            f"**Baris Valid:** {meta.get('valid_count', len(data))}\n\n"
            f"**Karantina:** {meta.get('quarantine_count', len(quarantine))}"
        )
        if st.session_state.get("authenticated", False):
            if st.button("Keluar (Logout)", width="stretch"):
                st.session_state["authenticated"] = False
                st.rerun()

    if data.empty:
        st.warning("Data `FACT_PENJUALAN_MART` masih kosong. Klik **Sync ETL** di sidebar.")
        st.stop()

    for col in ("Jumlah Terjual", "Harga Satuan", "Total Penjualan"):
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce").fillna(0)

    if "Bulan" in data.columns:
        data["Bulan"] = data["Bulan"].map(normalize_bulan)

    # Filter Dashboard
    col1, col2 = st.columns(2)
    pilih_cabang = col1.selectbox(
        "Pilih Cabang", ["Semua"] + sorted(data["Nama_Cabang"].dropna().unique().tolist())
    )
    pilih_kategori = col2.selectbox(
        "Pilih Kategori", ["Semua"] + sorted(data["Kategori"].dropna().unique().tolist())
    )

    df = data.copy()
    if pilih_cabang != "Semua":
        df = df[df["Nama_Cabang"] == pilih_cabang]
    if pilih_kategori != "Semua":
        df = df[df["Kategori"] == pilih_kategori]

    # KPI Ringkasan
    k1, k2, k3 = st.columns(3)
    total_penjualan = df["Total Penjualan"].sum()
    total_terjual = int(df["Jumlah Terjual"].sum())
    jumlah_transaksi = len(df)
    k1.metric("Total Penjualan", format_rupiah(total_penjualan))
    k2.metric("Total Unit Terjual", f"{total_terjual:,}".replace(",", "."))
    k3.metric("Jumlah Transaksi", f"{jumlah_transaksi:,}".replace(",", "."))

    st.divider()

    tab_viz, tab_data, tab_quarantine = st.tabs(
        ["📈 Visualisasi", "📋 Data Matang", f"🛡️ Karantina ({len(quarantine)})"]
    )

    with tab_viz:
        bulanan = (
            df.groupby("Bulan", as_index=False)
            .agg({"Total Penjualan": "sum", "Jumlah Terjual": "sum"})
            .sort_values("Bulan")
        )
        bulanan["Bulan_Label"] = bulanan["Bulan"].str.split("-").str[-1]
        bulanan["Penjualan (Juta)"] = bulanan["Total Penjualan"] / 1_000_000
        bulanan["MoM (%)"] = bulanan["Total Penjualan"].pct_change() * 100

        per_produk = (
            df.groupby(["Nama Produk", "Kategori"], as_index=False)
            .agg({"Total Penjualan": "sum", "Jumlah Terjual": "sum"})
            .sort_values("Total Penjualan", ascending=False)
        )
        per_produk["Penjualan (Juta)"] = per_produk["Total Penjualan"] / 1_000_000

        # ===== BARIS 1: Tren Bulanan (dengan Breakdown) & Penjualan per Produk =====
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Tren Penjualan Bulanan")
            mode_tren = st.radio(
                "Tampilan tren:",
                ["Total", "Per Cabang", "Per Kategori"],
                horizontal=True,
                label_visibility="collapsed",
            )
            if mode_tren == "Total":
                fig1 = px.line(
                    bulanan,
                    x="Bulan_Label",
                    y="Penjualan (Juta)",
                    markers=True,
                    text="Penjualan (Juta)",
                )
                fig1.update_traces(
                    line_color="#4389cc",
                    fill="tozeroy",
                    fillcolor="rgba(67,137,204,0.12)",
                    texttemplate="%{text:.1f}",
                    textposition="top center",
                    cliponaxis=False,
                )
            else:
                grp_col = "Nama_Cabang" if mode_tren == "Per Cabang" else "Kategori"
                tren_grp = (
                    df.groupby(["Bulan", grp_col], as_index=False)["Total Penjualan"]
                    .sum()
                    .sort_values("Bulan")
                )
                tren_grp["Bulan_Label"] = tren_grp["Bulan"].str.split("-").str[-1]
                tren_grp["Penjualan (Juta)"] = tren_grp["Total Penjualan"] / 1_000_000
                fig1 = px.line(
                    tren_grp,
                    x="Bulan_Label",
                    y="Penjualan (Juta)",
                    color=grp_col,
                    markers=True,
                )
            fig1.update_layout(
                height=350,
                xaxis_title=None,
                yaxis_title="Juta Rp",
                hovermode="x unified",
                margin=dict(l=10, r=15, t=25, b=15),
                yaxis_rangemode="tozero",
            )
            st.plotly_chart(fig1, width="stretch")

        with c2:
            st.subheader("Penjualan per Produk")
            st.caption("Dalam juta rupiah (dikelompokkan per kategori)")
            fig2 = px.bar(
                per_produk,
                x="Nama Produk",
                y="Penjualan (Juta)",
                color="Kategori",
                text="Penjualan (Juta)",
            )
            fig2.update_traces(
                texttemplate="%{text:.1f}",
                textposition="outside",
                cliponaxis=False,
            )
            fig2.update_layout(
                height=350,
                xaxis_title=None,
                yaxis_title="Juta Rp",
                margin=dict(l=10, r=15, t=25, b=15),
                yaxis_rangemode="tozero",
            )
            st.plotly_chart(fig2, width="stretch")

        st.divider()

        # ===== BARIS 2: Sunburst Hierarki & Heatmap Cabang x Produk =====
        c3, c4 = st.columns(2)
        with c3:
            st.subheader("Hierarki Kontribusi Penjualan")
            st.caption("Klik segmen untuk drill-down: Cabang → Kategori → Produk")
            fig_sun = px.sunburst(
                df,
                path=["Nama_Cabang", "Kategori", "Nama Produk"],
                values="Total Penjualan",
                color="Nama_Cabang",
            )
            fig_sun.update_traces(textinfo="label+percent parent")
            fig_sun.update_layout(height=380, margin=dict(l=10, r=10, t=20, b=10))
            st.plotly_chart(fig_sun, width="stretch")

        with c4:
            st.subheader("Heatmap Cabang × Produk")
            st.caption("Total penjualan dalam juta rupiah")
            pivot_df = (
                df.pivot_table(
                    index="Nama_Cabang",
                    columns="Nama Produk",
                    values="Total Penjualan",
                    aggfunc="sum",
                    fill_value=0,
                )
                / 1_000_000
            )
            fig_heat = px.imshow(
                pivot_df,
                text_auto=".1f",
                aspect="auto",
                color_continuous_scale="Blues",
                labels=dict(x="Produk", y="Cabang", color="Juta Rp"),
            )
            fig_heat.update_layout(height=380, margin=dict(l=10, r=10, t=20, b=10))
            st.plotly_chart(fig_heat, width="stretch")

        st.divider()

        # ===== BARIS 3: Dual-Axis (Unit vs Omzet) & Pertumbuhan MoM (%) =====
        c5, c6 = st.columns(2)
        with c5:
            st.subheader("Unit Terjual vs Omzet Bulanan")
            st.caption("Kombinasi Bar (Unit) dan Garis (Juta Rp)")
            fig_combo = make_subplots(specs=[[{"secondary_y": True}]])
            fig_combo.add_trace(
                go.Bar(
                    x=bulanan["Bulan_Label"],
                    y=bulanan["Jumlah Terjual"],
                    name="Unit Terjual",
                    marker_color="rgba(67,137,204,0.45)",
                ),
                secondary_y=False,
            )
            fig_combo.add_trace(
                go.Scatter(
                    x=bulanan["Bulan_Label"],
                    y=bulanan["Penjualan (Juta)"],
                    name="Omzet (Juta Rp)",
                    mode="lines+markers",
                    line=dict(color="#e11d48", width=3),
                ),
                secondary_y=True,
            )
            fig_combo.update_yaxes(title_text="Unit", secondary_y=False)
            fig_combo.update_yaxes(title_text="Juta Rp", secondary_y=True)
            fig_combo.update_layout(
                height=350,
                hovermode="x unified",
                legend=dict(orientation="h", y=1.12),
                margin=dict(l=10, r=10, t=30, b=15),
            )
            st.plotly_chart(fig_combo, width="stretch")

        with c6:
            st.subheader("Pertumbuhan Bulanan (MoM %)")
            st.caption("Perubahan persentase omzet dibanding bulan sebelumnya")
            mom_df = bulanan.dropna(subset=["MoM (%)"]).copy()
            if mom_df.empty:
                st.info("Minimal butuh 2 bulan data untuk menghitung pertumbuhan MoM.")
            else:
                mom_df["Warna"] = mom_df["MoM (%)"].apply(lambda x: "Naik" if x >= 0 else "Turun")
                fig_mom = px.bar(
                    mom_df,
                    x="Bulan_Label",
                    y="MoM (%)",
                    color="Warna",
                    color_discrete_map={"Naik": "#059669", "Turun": "#dc2626"},
                    text="MoM (%)",
                )
                fig_mom.update_traces(texttemplate="%{text:+.1f}%", textposition="outside", cliponaxis=False)
                fig_mom.add_hline(y=0, line_color="#64748b", line_width=1)
                fig_mom.update_layout(
                    height=350,
                    xaxis_title=None,
                    yaxis_title="Perubahan (%)",
                    showlegend=False,
                    margin=dict(l=10, r=10, t=30, b=15),
                )
                st.plotly_chart(fig_mom, width="stretch")

    with tab_data:
        st.subheader("Detail Penjualan")
        detail = df[["Bulan", "Nama Produk", "Nama_Cabang", "Jumlah Terjual", "Total Penjualan"]].copy()
        detail["Bulan"] = detail["Bulan"].str.split("-").str[-1]
        detail.columns = ["Bulan", "Produk", "Cabang", "Unit", "Penjualan (Rp)"]
        detail["Penjualan (Rp)"] = detail["Penjualan (Rp)"].map(format_angka)
        st.dataframe(detail, hide_index=True, width="stretch")

    with tab_quarantine:
        if quarantine.empty:
            st.success("Tidak ada baris error di tab QUARANTINE.")
        else:
            st.warning("Baris berikut ditahan oleh ETL karena tidak lolos validasi:")
            st.dataframe(quarantine, width="stretch", hide_index=True)


if __name__ == "__main__":
    main()
