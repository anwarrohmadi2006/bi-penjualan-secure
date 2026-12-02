import hmac
import warnings

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests
import streamlit as st
from statsmodels.tsa.holtwinters import Holt
from statsmodels.tsa.statespace.sarimax import SARIMAX

st.set_page_config(
    page_title="Dashboard Penjualan (Secure BI)",
    page_icon="📊",
    layout="wide",
)

COLOR_PALETTE = [
    "#4f46e5",  # Indigo
    "#06b6d4",  # Cyan
    "#10b981",  # Emerald
    "#f59e0b",  # Amber
    "#f43f5e",  # Rose
    "#8b5cf6",  # Violet
]

HEATMAP_SCALE = [
    [0.0, "#eef2ff"],
    [0.35, "#818cf8"],
    [0.7, "#4f46e5"],
    [1.0, "#06b6d4"],
]


def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
        /* Layout spacing */
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2.5rem;
        }

        /* Hero Gradient Banner */
        .hero-banner {
            background: linear-gradient(135deg, #312e81 0%, #4f46e5 52%, #06b6d4 100%);
            padding: 1.75rem 2rem;
            border-radius: 16px;
            color: #ffffff;
            margin-bottom: 1.5rem;
            box-shadow: 0 10px 25px -5px rgba(79, 70, 229, 0.28);
        }
        .hero-badge {
            display: inline-block;
            background: rgba(255, 255, 255, 0.18);
            border: 1px solid rgba(255, 255, 255, 0.28);
            color: #ffffff;
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            padding: 0.25rem 0.75rem;
            border-radius: 999px;
            margin-bottom: 0.65rem;
        }
        .hero-title {
            font-size: 2rem;
            font-weight: 800;
            margin: 0;
            line-height: 1.2;
            letter-spacing: -0.02em;
            color: #ffffff;
        }
        .hero-subtitle {
            font-size: 0.95rem;
            margin: 0.45rem 0 0 0;
            color: rgba(255, 255, 255, 0.9);
            font-weight: 400;
        }

        /* KPI Metric Cards */
        .kpi-card {
            background: #ffffff;
            border-radius: 14px;
            padding: 1.2rem 1.4rem;
            box-shadow: 0 4px 14px rgba(15, 23, 42, 0.06);
            border: 1px solid #e2e8f0;
            border-left-width: 5px;
            transition: transform 0.18s ease, box-shadow 0.18s ease;
        }
        .kpi-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 20px rgba(15, 23, 42, 0.1);
        }
        .kpi-indigo { border-left-color: #4f46e5; }
        .kpi-cyan { border-left-color: #06b6d4; }
        .kpi-emerald { border-left-color: #10b981; }
        .kpi-label {
            font-size: 0.8rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: #64748b;
            margin-bottom: 0.35rem;
        }
        .kpi-value {
            font-size: 1.75rem;
            font-weight: 800;
            color: #0f172a;
            line-height: 1.2;
            letter-spacing: -0.02em;
        }

        /* Login Card */
        .login-header {
            background: linear-gradient(135deg, #312e81 0%, #4f46e5 55%, #06b6d4 100%);
            padding: 1.5rem 1.75rem;
            border-radius: 16px 16px 0 0;
            color: #ffffff;
            text-align: center;
            margin-bottom: -1rem;
            box-shadow: 0 8px 20px rgba(79, 70, 229, 0.22);
        }
        .login-header h2 {
            margin: 0;
            font-size: 1.5rem;
            font-weight: 800;
            color: #ffffff;
        }
        .login-header p {
            margin: 0.4rem 0 0 0;
            font-size: 0.88rem;
            color: rgba(255, 255, 255, 0.9);
        }
        [data-testid="stForm"] {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 0 0 16px 16px;
            padding: 1.75rem 1.75rem 1.5rem 1.75rem;
            box-shadow: 0 10px 25px rgba(15, 23, 42, 0.07);
        }

        /* Tabs Styling */
        .stTabs [data-baseweb="tab-list"] {
            gap: 0.5rem;
            background: #eef2ff;
            padding: 0.35rem;
            border-radius: 12px;
            border: 1px solid #e0e7ff;
        }
        .stTabs [data-baseweb="tab"] {
            border-radius: 9px;
            padding: 0.55rem 1.15rem;
            font-weight: 600;
            color: #475569;
            border: none;
            background: transparent;
        }
        .stTabs [aria-selected="true"] {
            background: #ffffff !important;
            color: #4f46e5 !important;
            box-shadow: 0 2px 8px rgba(79, 70, 229, 0.14);
        }
        .stTabs [data-baseweb="tab-highlight"] {
            display: none;
        }

        /* Sidebar polish */
        [data-testid="stSidebar"] {
            border-right: 1px solid #e0e7ff;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def apply_chart_theme(fig: go.Figure, height: int = 350, margin: dict | None = None) -> go.Figure:
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#ffffff",
        font=dict(family="sans-serif", color="#0f172a", size=12),
        hoverlabel=dict(
            bgcolor="#0f172a",
            font_size=12,
            font_color="#ffffff",
            bordercolor="#4f46e5",
        ),
        margin=margin or dict(l=12, r=16, t=28, b=16),
    )
    fig.update_xaxes(
        showgrid=False,
        linecolor="#e2e8f0",
        tickfont=dict(color="#334155"),
    )
    fig.update_yaxes(
        gridcolor="#f1f5f9",
        zerolinecolor="#cbd5e1",
        tickfont=dict(color="#334155"),
    )
    return fig


inject_custom_css()


# ==================== LAYER 3: PASSWORD GATE ====================
def check_password() -> bool:
    expected_pw = st.secrets.get("APP_PASSWORD", "")
    if not expected_pw:
        return True

    if st.session_state.get("authenticated", False):
        return True

    _, center_col, _ = st.columns([1, 1.35, 1])
    with center_col:
        st.markdown(
            """
            <div class="login-header">
                <h2>🔐 Login Dashboard Penjualan</h2>
                <p>Akses terbatas — masukkan kata sandi untuk memuat data dari Google Sheets.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.form("login_form"):
            pw_input = st.text_input("Kata Sandi", type="password", placeholder="Masukkan kata sandi...")
            submitted = st.form_submit_button("Masuk", type="primary", width="stretch")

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


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    ss_res = float(np.sum((y_true - y_pred) ** 2))
    ss_tot = float(np.sum((y_true - np.mean(y_true)) ** 2))
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 0.0
    mae = float(np.mean(np.abs(y_true - y_pred)))
    nonzero = y_true != 0
    mape = (
        float(np.mean(np.abs((y_true[nonzero] - y_pred[nonzero]) / y_true[nonzero])) * 100.0)
        if np.any(nonzero)
        else 0.0
    )
    return {"r2": r2, "mae": mae, "mape": mape}


def run_forecast_model(
    series: pd.Series,
    model_choice: str = "SARIMA",
    steps: int = 7,
    alpha: float = 0.05,
    is_daily: bool = False,
) -> tuple[pd.DataFrame, np.ndarray, dict, str]:
    """Fit selected forecasting model and return (forecast_df, fitted_values, metrics, label)."""
    y = pd.to_numeric(series, errors="coerce").dropna().reset_index(drop=True)
    n = len(y)

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")

        if model_choice == "SARIMA":
            if is_daily and n >= 14:
                order, seasonal_order = (0, 0, 0), (0, 1, 1, 7)
                label = "SARIMA(0,0,0)(0,1,1,7) [Harian]"
            elif not is_daily and n >= 12:
                order, seasonal_order = (1, 1, 0), (0, 1, 1, 12)
                label = "SARIMA(1,1,0)(0,1,1,12) [Bulanan]"
            elif n >= 6:
                order, seasonal_order = (1, 1, 0), (0, 0, 0, 0)
                label = "SARIMA(1,1,0)(0,0,0,0)"
            else:
                order, seasonal_order = (0, 1, 0), (0, 0, 0, 0)
                label = "SARIMA(0,1,0)(0,0,0,0)"

            model = SARIMAX(
                y,
                order=order,
                seasonal_order=seasonal_order,
                enforce_stationarity=False,
                enforce_invertibility=False,
            )
            res = model.fit(disp=False)
            fitted = np.clip(res.fittedvalues.values, 0, None)
            fc = res.get_forecast(steps=steps)
            mean = fc.predicted_mean.clip(lower=0).values
            ci = fc.conf_int(alpha=alpha)
            lower = ci.iloc[:, 0].clip(lower=0).values
            upper = ci.iloc[:, 1].clip(lower=0).values
            # Skip first differenced point(s) when computing in-sample metrics
            start_idx = 1 if n > 2 else 0
            metrics = compute_metrics(y.values[start_idx:], fitted[start_idx:])

        elif model_choice == "Holt's Linear Trend":
            res = Holt(y, damped_trend=True).fit(optimized=True)
            fitted = np.clip(res.fittedvalues.values, 0, None)
            mean = np.clip(res.forecast(steps).values, 0, None)
            resid_std = float(np.std(y.values - fitted)) if n > 1 else 0.0
            z = {0.05: 1.96, 0.10: 1.645, 0.20: 1.28}.get(alpha, 1.96)
            margin = z * resid_std * np.sqrt(np.arange(1, steps + 1))
            lower = np.clip(mean - margin, 0, None)
            upper = mean + margin
            label = "Holt's Damped Linear Trend"
            metrics = compute_metrics(y.values, fitted)

        else:  # Regresi Linear
            x = np.arange(n, dtype=float)
            slope, intercept = np.polyfit(x, y.values, 1)
            fitted = np.clip(slope * x + intercept, 0, None)
            x_future = np.arange(n, n + steps, dtype=float)
            mean = np.clip(slope * x_future + intercept, 0, None)
            resid_std = float(np.std(y.values - fitted)) if n > 1 else 0.0
            z = {0.05: 1.96, 0.10: 1.645, 0.20: 1.28}.get(alpha, 1.96)
            margin = z * resid_std
            lower = np.clip(mean - margin, 0, None)
            upper = mean + margin
            label = "Regresi Linear (Trend)"
            metrics = compute_metrics(y.values, fitted)

    out = pd.DataFrame(
        {
            "Prediksi": mean,
            "Batas Bawah": lower,
            "Batas Atas": upper,
        }
    )
    return out, fitted, metrics, label


def main() -> None:
    if not check_password():
        st.stop()

    st.markdown(
        """
        <div class="hero-banner">
            <div class="hero-badge">Secure Kimball BI Pipeline</div>
            <h1 class="hero-title">📊 Dashboard Penjualan</h1>
            <p class="hero-subtitle">Arsitektur BI Kimball Aman: Google Sheets (Privat) → Apps Script (doPost + Token) → Streamlit</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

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

    k1.markdown(
        f"""
        <div class="kpi-card kpi-indigo">
            <div class="kpi-label">💰 Total Penjualan</div>
            <div class="kpi-value">{format_rupiah(total_penjualan)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    k2.markdown(
        f"""
        <div class="kpi-card kpi-cyan">
            <div class="kpi-label">📦 Total Unit Terjual</div>
            <div class="kpi-value">{f"{total_terjual:,}".replace(",", ".")}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    k3.markdown(
        f"""
        <div class="kpi-card kpi-emerald">
            <div class="kpi-label">🧾 Jumlah Transaksi</div>
            <div class="kpi-value">{f"{jumlah_transaksi:,}".replace(",", ".")}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

    tab_viz, tab_pred, tab_data, tab_quarantine = st.tabs(
        ["📈 Visualisasi", "🔮 Prediksi (SARIMA)", "📋 Data Matang", f"🛡️ Karantina ({len(quarantine)})"]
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
                    line=dict(color="#4f46e5", width=3),
                    marker=dict(size=8, color="#4f46e5", line=dict(width=2, color="#ffffff")),
                    fill="tozeroy",
                    fillcolor="rgba(79,70,229,0.14)",
                    texttemplate="%{text:.1f}",
                    textposition="top center",
                    cliponaxis=False,
                    hovertemplate="<b>%{x}</b><br>Penjualan: Rp %{y:.1f} Juta<extra></extra>",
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
                    color_discrete_sequence=COLOR_PALETTE,
                )
                fig1.update_traces(
                    line=dict(width=2.5),
                    marker=dict(size=7, line=dict(width=1.5, color="#ffffff")),
                    hovertemplate="<b>%{fullData.name}</b><br>%{x}: Rp %{y:.1f} Juta<extra></extra>",
                )
            fig1.update_layout(
                xaxis_title=None,
                yaxis_title="Juta Rp",
                hovermode="x unified",
                yaxis_rangemode="tozero",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            apply_chart_theme(fig1, height=350)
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
                color_discrete_sequence=COLOR_PALETTE,
            )
            fig2.update_traces(
                texttemplate="%{text:.1f}",
                textposition="outside",
                cliponaxis=False,
                marker_line_width=0,
                hovertemplate="<b>%{x}</b><br>Kategori: %{fullData.name}<br>Penjualan: Rp %{y:.1f} Juta<extra></extra>",
            )
            fig2.update_layout(
                xaxis_title=None,
                yaxis_title="Juta Rp",
                yaxis_rangemode="tozero",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            apply_chart_theme(fig2, height=350)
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
                color_discrete_sequence=COLOR_PALETTE,
            )
            fig_sun.update_traces(
                textinfo="label+percent parent",
                marker=dict(line=dict(color="#ffffff", width=1.5)),
                hovertemplate="<b>%{label}</b><br>Penjualan: Rp %{value:,.0f}<br>Kontribusi: %{percentParent:.1%}<extra></extra>",
            )
            apply_chart_theme(fig_sun, height=380, margin=dict(l=10, r=10, t=20, b=10))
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
                color_continuous_scale=HEATMAP_SCALE,
                labels=dict(x="Produk", y="Cabang", color="Juta Rp"),
            )
            fig_heat.update_traces(
                hovertemplate="<b>%{y} — %{x}</b><br>Penjualan: Rp %{z:.1f} Juta<extra></extra>",
            )
            apply_chart_theme(fig_heat, height=380, margin=dict(l=10, r=10, t=20, b=10))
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
                    marker=dict(color="rgba(6,182,212,0.55)", line=dict(color="#06b6d4", width=1)),
                    hovertemplate="<b>%{x}</b><br>Unit Terjual: %{y:,.0f}<extra></extra>",
                ),
                secondary_y=False,
            )
            fig_combo.add_trace(
                go.Scatter(
                    x=bulanan["Bulan_Label"],
                    y=bulanan["Penjualan (Juta)"],
                    name="Omzet (Juta Rp)",
                    mode="lines+markers",
                    line=dict(color="#f43f5e", width=3),
                    marker=dict(size=8, color="#f43f5e", line=dict(width=2, color="#ffffff")),
                    hovertemplate="<b>%{x}</b><br>Omzet: Rp %{y:.1f} Juta<extra></extra>",
                ),
                secondary_y=True,
            )
            fig_combo.update_yaxes(title_text="Unit", secondary_y=False, showgrid=True, gridcolor="#f1f5f9")
            fig_combo.update_yaxes(title_text="Juta Rp", secondary_y=True, showgrid=False)
            fig_combo.update_layout(
                hovermode="x unified",
                legend=dict(orientation="h", y=1.12, xanchor="right", x=1),
            )
            apply_chart_theme(fig_combo, height=350, margin=dict(l=10, r=10, t=34, b=15))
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
                    color_discrete_map={"Naik": "#10b981", "Turun": "#f43f5e"},
                    text="MoM (%)",
                )
                fig_mom.update_traces(
                    texttemplate="%{text:+.1f}%",
                    textposition="outside",
                    cliponaxis=False,
                    hovertemplate="<b>%{x}</b><br>Pertumbuhan MoM: %{y:+.1f}%<extra></extra>",
                )
                fig_mom.add_hline(y=0, line_color="#94a3b8", line_width=1.2)
                fig_mom.update_layout(
                    xaxis_title=None,
                    yaxis_title="Perubahan (%)",
                    showlegend=False,
                )
                apply_chart_theme(fig_mom, height=350, margin=dict(l=10, r=10, t=30, b=15))
                st.plotly_chart(fig_mom, width="stretch")

    with tab_pred:
        st.subheader("🔮 Prediksi Penjualan (Harian & Bulanan)")

        has_daily = False
        daily_df = pd.DataFrame()
        if "Tanggal" in df.columns:
            tmp_dt = pd.to_datetime(df["Tanggal"], errors="coerce")
            if tmp_dt.notna().sum() >= 3:
                has_daily = True
                tmp = df.assign(_dt=tmp_dt).dropna(subset=["_dt"])
                daily_df = (
                    tmp.groupby("_dt", as_index=False)
                    .agg({"Total Penjualan": "sum", "Jumlah Terjual": "sum"})
                    .sort_values("_dt")
                )
                daily_df["Penjualan (Juta)"] = daily_df["Total Penjualan"] / 1_000_000
                daily_df["Label"] = daily_df["_dt"].dt.strftime("%Y-%m-%d")

        if has_daily:
            st.caption(
                f"Mode **Harian** aktif ({len(daily_df)} hari terdeteksi dari kolom `Tanggal`)."
            )
        else:
            st.info(
                "Kolom `Tanggal` harian belum ada di Google Sheets, sehingga prediksi otomatis memakai agregat bulanan. "
                "Tambahkan kolom `Tanggal` (format `YYYY-MM-DD`) di `Fakta Penjualan` atau `Dimensi Waktu` lalu klik **Sync ETL** untuk mengaktifkan mode **Harian**."
            )

        p_col1, p_col2, p_col3, p_col4 = st.columns(4)
        model_choice = p_col1.selectbox(
            "Model Prediksi",
            ["SARIMA", "Holt's Linear Trend", "Regresi Linear"],
        )
        target_metric = p_col2.selectbox(
            "Target Prediksi",
            ["Total Penjualan (Juta Rp)", "Jumlah Terjual (Unit)"],
        )
        if has_daily:
            horizon = p_col3.slider("Horizon (Hari)", min_value=1, max_value=30, value=7)
            period_unit = "Hari"
        else:
            horizon = p_col3.slider("Horizon (Bulan)", min_value=1, max_value=6, value=3)
            period_unit = "Bulan"

        ci_level = p_col4.selectbox("Interval Kepercayaan", ["95%", "90%", "80%"], index=0)
        alpha_map = {"95%": 0.05, "90%": 0.10, "80%": 0.20}

        base_df = daily_df if has_daily else bulanan
        x_hist_labels = base_df["Label"].tolist() if has_daily else base_df["Bulan_Label"].tolist()

        if len(base_df) < 3:
            st.warning(f"Minimal dibutuhkan 3 {period_unit.lower()} data untuk menjalankan prediksi.")
        else:
            is_omzet = target_metric.startswith("Total Penjualan")
            y_hist = base_df["Penjualan (Juta)"] if is_omzet else base_df["Jumlah Terjual"]
            unit_label = "Juta Rp" if is_omzet else "Unit"

            try:
                fc_df, fitted_vals, metrics, model_label = run_forecast_model(
                    y_hist,
                    model_choice=model_choice,
                    steps=horizon,
                    alpha=alpha_map[ci_level],
                    is_daily=has_daily,
                )
            except Exception as exc:
                st.error(f"Gagal menjalankan model {model_choice}: {exc}")
                st.stop()

            if has_daily:
                last_dt = base_df["_dt"].iloc[-1]
                future_labels = [
                    (last_dt + pd.Timedelta(days=i)).strftime("%Y-%m-%d")
                    for i in range(1, horizon + 1)
                ]
                col_time_name = "Tanggal"
            else:
                last_bulan_str = str(bulanan["Bulan"].iloc[-1])
                try:
                    last_m = int(last_bulan_str.split("-")[0])
                except ValueError:
                    last_m = len(bulanan)
                future_labels = [
                    BULAN_ID[((last_m - 1 + i) % 12) + 1].split("-")[-1] + " (Pred)"
                    for i in range(1, horizon + 1)
                ]
                col_time_name = "Bulan"

            fc_df.insert(0, col_time_name, future_labels)

            # Evaluation Metrics (R2, MAE, MAPE)
            m1, m2, m3, m4 = st.columns(4)
            total_fc = float(fc_df["Prediksi"].sum())
            fmt_val = (
                (lambda v: f"Rp {v:.2f} Jt")
                if is_omzet
                else (lambda v: f"{v:,.0f} Unit".replace(",", "."))
            )
            m1.markdown(
                f"""
                <div class="kpi-card kpi-indigo">
                    <div class="kpi-label">📐 R² (Koef. Determinasi)</div>
                    <div class="kpi-value">{metrics['r2']:.3f}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            m2.markdown(
                f"""
                <div class="kpi-card kpi-cyan">
                    <div class="kpi-label">🎯 MAPE (Error %)</div>
                    <div class="kpi-value">{metrics['mape']:.1f}%</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            m3.markdown(
                f"""
                <div class="kpi-card kpi-emerald">
                    <div class="kpi-label">📏 MAE</div>
                    <div class="kpi-value">{fmt_val(metrics['mae'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            m4.markdown(
                f"""
                <div class="kpi-card kpi-indigo">
                    <div class="kpi-label">🔮 Total Prediksi ({horizon} {period_unit})</div>
                    <div class="kpi-value">{fmt_val(total_fc)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.caption(
                f"Model aktif: **{model_label}** • Granularitas: **{'Harian' if has_daily else 'Bulanan'}** • Confidence Interval: **{ci_level}**"
            )

            # Forecast Plotly Chart
            fig_fc = go.Figure()
            fig_fc.add_trace(
                go.Scatter(
                    x=x_hist_labels,
                    y=y_hist,
                    mode="lines+markers",
                    name="Aktual",
                    line=dict(color="#4f46e5", width=3),
                    marker=dict(size=7, color="#4f46e5"),
                )
            )
            fig_fc.add_trace(
                go.Scatter(
                    x=x_hist_labels,
                    y=fitted_vals,
                    mode="lines",
                    name="Fitted (Model)",
                    line=dict(color="#10b981", width=2, dash="dot"),
                )
            )

            last_actual = float(y_hist.iloc[-1])
            bridge_x = [x_hist_labels[-1]] + fc_df[col_time_name].tolist()
            bridge_y = [last_actual] + fc_df["Prediksi"].tolist()

            fig_fc.add_trace(
                go.Scatter(
                    x=fc_df[col_time_name].tolist() + fc_df[col_time_name].tolist()[::-1],
                    y=fc_df["Batas Atas"].tolist() + fc_df["Batas Bawah"].tolist()[::-1],
                    fill="toself",
                    fillcolor="rgba(244, 63, 94, 0.14)",
                    line=dict(color="rgba(255,255,255,0)"),
                    hoverinfo="skip",
                    name=f"Interval {ci_level}",
                )
            )
            fig_fc.add_trace(
                go.Scatter(
                    x=bridge_x,
                    y=bridge_y,
                    mode="lines+markers",
                    name=f"Prediksi ({model_choice})",
                    line=dict(color="#f43f5e", width=3, dash="dash"),
                    marker=dict(size=8, symbol="diamond", color="#f43f5e"),
                )
            )
            fig_fc.update_layout(
                xaxis_title=None,
                yaxis_title=unit_label,
                hovermode="x unified",
                legend=dict(orientation="h", y=1.12),
                yaxis_rangemode="tozero",
            )
            apply_chart_theme(fig_fc, height=400, margin=dict(l=10, r=15, t=35, b=15))
            st.plotly_chart(fig_fc, width="stretch")

            st.subheader("Tabel Hasil Prediksi")
            display_fc = fc_df.copy()
            for col in ("Prediksi", "Batas Bawah", "Batas Atas"):
                display_fc[col] = display_fc[col].map(
                    (lambda v: f"Rp {v:.2f} Jt")
                    if is_omzet
                    else (lambda v: f"{v:,.0f}".replace(",", "."))
                )
            st.dataframe(display_fc, hide_index=True, width="stretch")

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
