import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import os
import sys
import zipfile
import io as _io
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / '.env')
sys.path.insert(0, str(BASE_DIR))

from src.cleaner import clean_data
from src.metrics import (
    calc_mrr, calc_churn_rate, calc_cltv,
    calc_cohort_retention, calc_platform_comparison,
    calc_camera_impact, calc_nmrr_trend, calc_diagnostics,
    calc_cmrr_chart, calc_retention_by_era, calc_health_score,
)
from src.audiences import build_audiences, mrr_recovery_potential
from src import charts
from src.recommendations import (
    get_recommendation,
    format_mrr_prompt, format_churn_prompt, format_cltv_prompt,
    format_camera_prompt, format_platform_prompt, format_audiences_prompt
)
from src.chat import chat, build_data_context
from src.audience_ai import ask_audience, create_email, create_push

st.set_page_config(
    page_title='Sosafe Analytics',
    page_icon='🔐',
    layout='wide',
    initial_sidebar_state='expanded'
)

# ── LOGIN ─────────────────────────────────────────────────────────────────────
def _get_password() -> str:
    try:
        return st.secrets['APP_PASSWORD']
    except Exception:
        return os.environ.get('APP_PASSWORD', '')

if not st.session_state.get('authenticated'):
    st.markdown("""
    <div style="max-width:360px;margin:80px auto;padding:40px;background:#fff;
    border-radius:16px;box-shadow:0 4px 24px rgba(0,0,0,0.10);text-align:center">
        <div style="font-size:36px;margin-bottom:8px">🔐</div>
        <div style="font-size:22px;font-weight:700;color:#1A1D2E;margin-bottom:4px">Sosafe Analytics</div>
        <div style="font-size:13px;color:#5C6280;margin-bottom:28px">Acceso restringido</div>
    </div>
    """, unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        pwd = st.text_input('Contraseña', type='password', label_visibility='collapsed',
                            placeholder='Ingresa la contraseña')
        if st.button('Entrar', use_container_width=True):
            if pwd == _get_password():
                st.session_state['authenticated'] = True
                st.rerun()
            else:
                st.error('Contraseña incorrecta.')
    st.stop()

# ── ESTILOS ───────────────────────────────────────────────────────────────────
try:
    from src.styles import apply_styles, kpi_card, render_header, section_title
    st.markdown(apply_styles(), unsafe_allow_html=True)
    HAS_STYLES = True
except ImportError:
    HAS_STYLES = False

# ── HELPERS ───────────────────────────────────────────────────────────────────
def clp(value: float) -> str:
    """Formatea número como CLP con puntos como separador de miles."""
    return f"${value:,.0f}".replace(',', '.')

def pct(value: float) -> str:
    return f"{value*100:.1f}%"

def chart_caption(color: str, text: str):
    """Semáforo + descripción corta sobre un gráfico. color: 'green'|'yellow'|'red'."""
    dot = {'green': '🟢', 'yellow': '🟡', 'red': '🔴'}.get(color, '⚪')
    st.markdown(
        f'<div style="font-size:12px;color:#5C6280;margin-bottom:2px;line-height:1.4">'
        f'{dot} {text}</div>',
        unsafe_allow_html=True,
    )

def ai_box(prompt_fn, *args):
    """Expander con análisis IA, desactivado si no hay API key."""
    with st.expander('🤖 Análisis IA — Diagnóstico + Accionable'):
        if not os.environ.get('ANTHROPIC_API_KEY'):
            st.info('🔑 Configura tu `ANTHROPIC_API_KEY` en `.env` para activar el análisis con IA.')
        else:
            with st.spinner('Analizando con Claude...'):
                st.markdown(get_recommendation(prompt_fn(*args)))

# ── SIDEBAR ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('# 🔐 Sosafe Analytics')
    st.markdown('---')
    uploaded = st.file_uploader('📂 Subir CSV de Retool', type='csv')
    st.markdown('---')

if uploaded is None:
    st.markdown('## 👈 Sube el CSV exportado desde Retool para comenzar')
    st.stop()

# ── PROCESAR DATA ─────────────────────────────────────────────────────────────
@st.cache_data
def load_raw(file_bytes: bytes) -> pd.DataFrame:
    import io
    return pd.read_csv(io.BytesIO(file_bytes), dtype=str)

@st.cache_data
def process(file_bytes: bytes) -> pd.DataFrame:
    import io
    raw = pd.read_csv(io.BytesIO(file_bytes), dtype=str)
    return clean_data(raw)

file_bytes = uploaded.read()

with st.spinner('Procesando base de datos...'):
    raw_df = load_raw(file_bytes)
    df_full = process(file_bytes)

if df_full.empty:
    st.error('No se encontraron registros válidos de Chile en el CSV.')
    st.stop()

# ── FILTRO DE PERÍODO (top derecha) ──────────────────────────────────────────
if HAS_STYLES:
    st.markdown(render_header(
        subtitle='Data Analytics',
        record_count=f"{len(df_full):,} registros".replace(',', '.'),
        last_updated='Live'
    ), unsafe_allow_html=True)

col_title, col_filter = st.columns([3, 1])
with col_title:
    if not HAS_STYLES:
        st.markdown('## Sosafe Analytics Engine')
with col_filter:
    periodo = st.radio(
        'Período de análisis',
        ['📊 Análisis General', '📅 Nov 2025 — Hoy'],
        horizontal=True,
    )

NOV_2025_STR = '2025-11'

if periodo == '📅 Nov 2025 — Hoy':
    df = df_full[df_full['cohort_month'] >= NOV_2025_STR].copy()
    st.caption(f'Mostrando {len(df):,} usuarios con suscripción desde noviembre 2025')
else:
    df = df_full.copy()
    st.caption(f'Mostrando {len(df):,} usuarios Chile (base completa)')

st.markdown('---')

# ── CALCULAR MÉTRICAS ─────────────────────────────────────────────────────────
@st.cache_data
def compute_all(n: int, period: str):
    _df = df_full if period == 'general' else df_full[df_full['cohort_month'] >= NOV_2025_STR].copy()
    return (
        calc_mrr(_df),
        calc_churn_rate(_df),
        calc_cltv(_df),
        calc_cohort_retention(_df),
        calc_platform_comparison(_df),
        calc_camera_impact(_df),
        calc_nmrr_trend(_df),
        build_audiences(_df),
        calc_diagnostics(raw_df, _df),
        calc_cmrr_chart(_df),
        calc_retention_by_era(_df),
    )

period_key = 'nov2025' if periodo == '📅 Nov 2025 — Hoy' else 'general'
mrr, churn, cltv, cohorts, platform_data, camera, nmrr, audiences, diagnostics, cmrr_df, era_retention = compute_all(len(df_full), period_key)

# ── DASHBOARD ────────────────────────────────────────────────────────────────
if True:
    tabs = st.tabs([
        '🔍 Diagnóstico', '📋 Resumen', '💰 MRR', '📈 MoM',
        '📉 Churn', '📅 Cohorts', '💎 CLTV',
        '📱 Plataformas', '📷 Cámaras', '🎯 Audiencias'
    ])

    # ── DIAGNÓSTICO ──
    with tabs[0]:
        score = calc_health_score(diagnostics)
        score_color = '#10B97E' if score >= 80 else ('#F59E0B' if score >= 60 else '#EF4444')
        score_label = 'Buena calidad' if score >= 80 else ('Calidad media' if score >= 60 else 'Requiere atención')

        st.markdown(f"""
        <div style="text-align:center;padding:20px;background:#F4F6FA;border-radius:12px;margin-bottom:24px;font-family:Inter,sans-serif">
            <div style="font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:#9099B5;margin-bottom:4px">DATA QUALITY SCORE</div>
            <div style="font-size:56px;font-weight:800;color:{score_color};line-height:1">{score}</div>
            <div style="font-size:13px;color:#5C6280">/100 — {score_label}</div>
        </div>
        """, unsafe_allow_html=True)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric('Total registros CSV', f"{diagnostics['total_raw']:,}".replace(',', '.'))
        c2.metric('Usuarios Chile (+56)', f"{diagnostics['total_chile']:,}".replace(',', '.'))
        c3.metric('Excluidos (otros países)', f"{diagnostics['no_chile']:,}".replace(',', '.'))
        c4.metric('Usuarios activos hoy', f"{mrr['active_users']:,}".replace(',', '.'))

        st.markdown('---')
        st.markdown('### ⚠️ Inconsistencias detectadas')

        issues = [
            ('Store Active pero SOSAFE Inactive', diagnostics['inconsistency_store_active_sosafe_inactive'],
             'Usuarios que la tienda marca como activos pero Sosafe como inactivos.'),
            ('Expirados/Cancelados pero SOSAFE Active', diagnostics['inconsistency_expired_but_active'],
             'Usuarios con suscripción vencida pero marcados como activos en Sosafe.'),
            ('Sin dirección', diagnostics['no_address'],
             'Registros sin Home address — limitan segmentación geográfica.'),
            ('Emails duplicados', diagnostics['duplicate_emails'],
             'Usuarios con el mismo email en múltiples registros.'),
            ('Sin precio mapeado (MRR = 0)', diagnostics['no_price_mapped'],
             'Planes sin precio definido — no contribuyen al cálculo de MRR.'),
        ]

        cols_issues = st.columns(2)
        for i, (label, count, desc) in enumerate(issues):
            count_str = f"{count:,}".replace(',', '.')
            with cols_issues[i % 2]:
                if count > 0:
                    st.markdown(f"""
                    <div style="background:#FEF2F2;border:1px solid #FECACA;border-radius:8px;padding:12px;margin-bottom:10px;font-family:Inter,sans-serif">
                        <div style="font-weight:700;color:#EF4444;margin-bottom:2px">⚠️ {label}: {count_str} registros</div>
                        <div style="font-size:12px;color:#5C6280">{desc}</div>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown(f"""
                    <div style="background:#F0FDF4;border:1px solid #BBF7D0;border-radius:8px;padding:12px;margin-bottom:10px;font-family:Inter,sans-serif">
                        <div style="font-weight:700;color:#10B97E">✅ {label}: sin inconsistencias</div>
                    </div>
                    """, unsafe_allow_html=True)

        st.markdown('---')
        st.markdown('### Estado de suscripciones')
        col1, col2 = st.columns(2)
        with col1:
            st.markdown('**SOSAFE Status**')
            for k, v in sorted(diagnostics['status_counts'].items(), key=lambda x: -x[1]):
                st.write(f"- `{k}`: **{v:,}**".replace(',', '.'))
        with col2:
            st.markdown('**Store Status**')
            for k, v in sorted(diagnostics['store_counts'].items(), key=lambda x: -x[1]):
                label = k if k else '*(vacío)*'
                st.write(f"- `{label}`: **{v:,}**".replace(',', '.'))

        st.markdown('---')
        st.markdown('### Plataforma y planes')
        col1, col2 = st.columns(2)
        with col1:
            st.markdown('**Plataforma**')
            for k, v in diagnostics['platform_counts'].items():
                st.write(f"- {k}: **{v:,}**".replace(',', '.'))
        with col2:
            st.markdown('**Planes (top 10)**')
            top_plans = sorted(diagnostics['plan_counts'].items(), key=lambda x: -x[1])[:10]
            for k, v in top_plans:
                st.write(f"- `{k}`: **{v:,}**".replace(',', '.'))

    # ── RESUMEN ──
    with tabs[1]:
        st.markdown('## Resumen ejecutivo')

        # Fila 1: Salud del negocio
        st.markdown('<div style="font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:#9099B5;margin-bottom:8px">SALUD DEL NEGOCIO</div>', unsafe_allow_html=True)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric('MRR Total', clp(mrr['total']))
        c2.metric('Usuarios Activos', f"{mrr['active_users']:,}".replace(',', '.'))
        c3.metric('Churn Global', pct(churn['overall']))
        c4.metric('CLTV Promedio', clp(cltv['avg_clv_pesos']))

        st.markdown('')

        # Fila 2: Oportunidad
        st.markdown('<div style="font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:#9099B5;margin-bottom:8px">OPORTUNIDAD</div>', unsafe_allow_html=True)
        c5, c6, c7 = st.columns(3)
        c5.metric('Total en Base', f"{churn['total_users']:,}".replace(',', '.'))
        c6.metric('Churneados', f"{churn['total_churned']:,}".replace(',', '.'))
        at_risk_n = len(audiences['at_risk_active'])
        c7.metric('Activos en Riesgo', f"{at_risk_n:,}".replace(',', '.'),
                  help='Activos con menos de 60 días de uso y sin cámara Sosafe Home — riesgo alto de churn.')

        st.markdown('---')

        # Gráfico CMRR principal
        if not cmrr_df.empty and len(cmrr_df) >= 2:
            _c_last = int(cmrr_df.iloc[-1]['total_mrr'])
            _c_prev = int(cmrr_df.iloc[-2]['total_mrr'])
            _c_chg = (_c_last - _c_prev) / abs(_c_prev) * 100 if _c_prev else 0
            _c_col = 'green' if _c_chg > 0 else ('yellow' if _c_chg == 0 else 'red')
            chart_caption(_c_col, f"MRR total {clp(_c_last)}. {'Sube' if _c_chg > 0 else 'Baja'} {abs(_c_chg):.1f}% vs mes anterior.")
        st.plotly_chart(charts.cmrr_chart(cmrr_df), use_container_width=True)

        st.markdown('---')

        # 3 Insights automáticos
        cam_with = camera.get('with_camera', {})
        cam_without = camera.get('without_camera', {})
        churn_cam = cam_with.get('churn_rate', 0)
        churn_no_cam = cam_without.get('churn_rate', 0)
        cam_diff_pct = round((churn_no_cam - churn_cam) * 100, 1) if churn_no_cam > 0 else 0

        ios_mrr = mrr.get('by_platform', {}).get('iOS', 0)
        ios_pct = round(ios_mrr / mrr['total'] * 100) if mrr['total'] > 0 else 0

        canceled_n = len(audiences['canceled_in_window'])
        canceled_mrr = mrr_recovery_potential(audiences['canceled_in_window'])
        canceled_mrr_str = clp(canceled_mrr)

        st.markdown(f"""
        <div style="background:#F0FDF4;border:1px solid #BBF7D0;border-radius:10px;padding:16px;font-family:Inter,sans-serif">
            <div style="font-size:11px;font-weight:700;color:#10B97E;margin-bottom:8px">3 INSIGHTS CLAVE</div>
            <div style="font-size:13px;color:#1A1D2E;line-height:1.8">
                • Usuarios con cámara Sosafe tienen <b>{cam_diff_pct}% menos churn</b> que sin cámara<br>
                • iOS genera el <b>{ios_pct}% del MRR</b> total<br>
                • <b>{canceled_n} usuarios cancelaron</b> pero siguen activos — representan <b>{canceled_mrr_str}/mes</b> en riesgo inmediato
            </div>
        </div>
        """, unsafe_allow_html=True)

    # ── MRR ──
    with tabs[2]:
        st.markdown('## 💰 MRR — Monthly Recurring Revenue (CLP)')

        ios_mrr = mrr.get('by_platform', {}).get('iOS', 0)
        android_mrr = mrr.get('by_platform', {}).get('Android', 0)
        cam_mrr = mrr.get('by_camera', {}).get(True, 0)
        total = mrr['total'] or 1

        c1, c2, c3, c4 = st.columns(4)
        c1.metric('MRR Total', clp(mrr['total']))
        c2.metric('MRR iOS', clp(ios_mrr), delta=f"{round(ios_mrr/total*100)}% del total")
        c3.metric('MRR Android', clp(android_mrr), delta=f"{round(android_mrr/total*100)}% del total")
        c4.metric('MRR con Cámara', clp(cam_mrr), delta=f"{round(cam_mrr/total*100)}% del total")

        col_bar, col_donut = st.columns([2, 1])
        with col_bar:
            _top_plan = max(mrr['by_plan'], key=mrr['by_plan'].get) if mrr['by_plan'] else ''
            _top_pct = round(mrr['by_plan'].get(_top_plan, 0) / (mrr['total'] or 1) * 100)
            chart_caption('yellow', f"Plan con más MRR: {_top_plan[:40]} ({_top_pct}% del total).")
            st.plotly_chart(charts.mrr_by_plan_bar(mrr['by_plan']), use_container_width=True)
        with col_donut:
            by_plat = mrr.get('by_platform', {})
            if by_plat:
                _dom_plat = max(by_plat, key=by_plat.get)
                _dom_pct = round(by_plat[_dom_plat] / (mrr['total'] or 1) * 100)
                chart_caption('yellow', f"{_dom_plat} domina con {_dom_pct}% del MRR.")
                donut = go.Figure(go.Pie(
                    labels=list(by_plat.keys()),
                    values=list(by_plat.values()),
                    hole=0.55,
                    marker_colors=['#4F8EF7', '#10B97E'],
                ))
                donut.update_layout(title='MRR por Plataforma', height=340,
                                    legend=dict(orientation='h', y=-0.1))
                st.plotly_chart(donut, use_container_width=True)

        st.markdown('### Detalle por plan')
        activos_por_plan = df_full[df_full['is_active']].groupby('Description').agg(
            mrr=('mrr_contribution', 'sum'),
            suscriptores=('mrr_contribution', 'count'),
        ).reset_index()
        activos_por_plan['precio_unitario'] = (activos_por_plan['mrr'] / activos_por_plan['suscriptores']).round(0).astype(int)
        activos_por_plan['pct_total'] = (activos_por_plan['mrr'] / activos_por_plan['mrr'].sum() * 100).round(1)
        activos_por_plan = activos_por_plan.sort_values('mrr', ascending=False)
        activos_por_plan.columns = ['Plan', 'MRR (CLP)', 'Suscriptores activos', 'Precio unitario (CLP)', '% del total']
        activos_por_plan['MRR (CLP)'] = activos_por_plan['MRR (CLP)'].apply(clp)
        activos_por_plan['Precio unitario (CLP)'] = activos_por_plan['Precio unitario (CLP)'].apply(clp)
        activos_por_plan['% del total'] = activos_por_plan['% del total'].apply(lambda x: f"{x}%")
        st.dataframe(activos_por_plan, use_container_width=True, hide_index=True)

        csv_mrr = df_full[df_full['is_active']].to_csv(index=False).encode('utf-8')
        st.download_button('Descargar tabla MRR CSV', csv_mrr, 'sosafe_mrr_planes.csv', 'text/csv')

        ai_box(format_mrr_prompt, mrr)

    # ── MoM ──
    with tabs[3]:
        st.markdown('## 📈 Crecimiento MoM — Month over Month (CLP)')

        _MES_ES = {
            '01': 'Enero', '02': 'Febrero', '03': 'Marzo', '04': 'Abril',
            '05': 'Mayo', '06': 'Junio', '07': 'Julio', '08': 'Agosto',
            '09': 'Septiembre', '10': 'Octubre', '11': 'Noviembre', '12': 'Diciembre',
        }

        def _mes_label(ym: str) -> str:
            """'2026-03' → 'Marzo 2026'"""
            try:
                y, m = ym.split('-')
                return f"{_MES_ES.get(m, m)} {y}"
            except Exception:
                return ym

        # Usar sólo meses cerrados (excluir el mes en curso)
        _current_month = pd.Timestamp.now().strftime('%Y-%m')
        nmrr_closed = nmrr[nmrr['month'] < _current_month]

        if not nmrr_closed.empty and len(nmrr_closed) >= 1:
            last = nmrr_closed.iloc[-1]
            prev = nmrr_closed.iloc[-2] if len(nmrr_closed) >= 2 else None
            best_row = nmrr_closed.loc[nmrr_closed['nmrr'].idxmax()]
            churn_last = int(last['churned_mrr'])
            last_label = _mes_label(last['month'])
            best_label = _mes_label(best_row['month'])

            def _delta_pct(curr, prev_val):
                """Retorna string '+12.3%' o None si no hay mes anterior."""
                if prev_val is None or prev_val == 0:
                    return None
                pct_change = (curr - prev_val) / abs(prev_val) * 100
                return f"{pct_change:+.1f}% vs {_mes_label(prev['month'])}"

            # Total MRR del mes cerrado desde cmrr_df
            _cmrr_closed = cmrr_df[cmrr_df['month'] < _current_month] if not cmrr_df.empty else pd.DataFrame()
            _total_mrr_last = int(_cmrr_closed.iloc[-1]['total_mrr']) if not _cmrr_closed.empty else 0
            _total_mrr_prev = int(_cmrr_closed.iloc[-2]['total_mrr']) if len(_cmrr_closed) >= 2 else None

            c1, c2, c3, c4 = st.columns(4)
            c1.metric(f'MRR Total — {last_label}', clp(_total_mrr_last),
                      delta=_delta_pct(_total_mrr_last, _total_mrr_prev))
            c2.metric(f'MRR Nuevo — {last_label}', clp(int(last['new_mrr'])),
                      delta=_delta_pct(int(last['new_mrr']), int(prev['new_mrr']) if prev is not None else None))
            nmrr_val = int(last['nmrr'])
            nmrr_prev = int(prev['nmrr']) if prev is not None else None
            c3.metric(f'NMRR neto — {last_label}', clp(nmrr_val),
                      delta=_delta_pct(nmrr_val, nmrr_prev))
            churn_prev = int(prev['churned_mrr']) if prev is not None else None
            c4.metric(f'Churn — {last_label}', clp(churn_last),
                      delta=_delta_pct(churn_last, churn_prev),
                      delta_color='inverse')

            if len(nmrr_closed) >= 3:
                last3 = nmrr_closed.tail(3)['nmrr'].tolist()
                if last3[2] > last3[1] > last3[0]:
                    st.success('Tu crecimiento lleva 3 meses consecutivos acelerando.')
                elif last3[2] < last3[1] < last3[0]:
                    st.warning('Tu crecimiento lleva 3 meses consecutivos desacelerando — revisa retención.')
                elif last3[2] > last3[1]:
                    st.info('El último mes recuperó crecimiento respecto al anterior.')
                else:
                    st.info('El crecimiento del último mes bajó respecto al anterior.')

        if not nmrr_closed.empty:
            _mom_last_nmrr = int(nmrr_closed.iloc[-1]['nmrr'])
            _mom_col = 'green' if _mom_last_nmrr > 0 else ('yellow' if _mom_last_nmrr == 0 else 'red')
            _mom_trend = 'NMRR positivo' if _mom_last_nmrr >= 0 else 'NMRR negativo'
            chart_caption(_mom_col, f"Último mes cerrado ({_mes_label(nmrr_closed.iloc[-1]['month'])}): {_mom_trend} {clp(_mom_last_nmrr)}.")
        st.plotly_chart(charts.mom_growth_chart(nmrr), use_container_width=True)

        if not nmrr.empty and len(nmrr) >= 2:
            st.markdown('### Tabla detalle MoM')
            # Unir con cmrr_df para tener el total_mrr real por mes
            if not cmrr_df.empty and 'total_mrr' in cmrr_df.columns:
                display_nmrr = nmrr.merge(cmrr_df[['month', 'total_mrr']], on='month', how='left')
            else:
                display_nmrr = nmrr.copy()
                display_nmrr['total_mrr'] = None
            display_nmrr['growth_pct'] = display_nmrr['total_mrr'].pct_change() * 100
            display_nmrr['new_mrr'] = display_nmrr['new_mrr'].apply(clp)
            display_nmrr['churned_mrr'] = display_nmrr['churned_mrr'].apply(clp)
            display_nmrr['nmrr'] = display_nmrr['nmrr'].apply(clp)
            display_nmrr['total_mrr'] = display_nmrr['total_mrr'].apply(lambda x: clp(x) if pd.notna(x) else '-')
            display_nmrr['growth_pct'] = display_nmrr['growth_pct'].apply(
                lambda x: f"{x:+.1f}%" if pd.notna(x) else '-'
            )
            display_cols = ['month', 'new_mrr', 'churned_mrr', 'nmrr', 'total_mrr', 'growth_pct']
            display_nmrr = display_nmrr[[c for c in display_cols if c in display_nmrr.columns]]
            display_nmrr.columns = ['Mes', 'MRR Nuevo', 'MRR Churneado', 'NMRR Neto', 'MRR Total del Mes', '% Growth MoM'][:len(display_nmrr.columns)]
            st.dataframe(display_nmrr, use_container_width=True, hide_index=True)

    # ── CHURN ──
    with tabs[4]:
        st.markdown('## 📉 Churn')

        churn_post = churn.get('by_era', {}).get('post_nov_2025', 0)
        churn_pre = churn.get('by_era', {}).get('pre_nov_2025', 0)
        churned_df = df_full[~df_full['is_active']]
        mrr_perdido = int(churned_df['mrr_contribution'].sum())

        c1, c2, c3, c4 = st.columns(4)
        c1.metric('Churn Rate Global', pct(churn['overall']))
        c2.metric('Churn Pre-Nov 2025', pct(churn_pre))
        c3.metric('Churn Post-Nov 2025', pct(churn_post))
        c4.metric('MRR Perdido Histórico', clp(mrr_perdido))

        col1, col2, col3 = st.columns(3)
        with col1:
            _plat_churn = churn.get('by_platform', {})
            _worst_plat = max(_plat_churn, key=_plat_churn.get) if _plat_churn else ''
            _worst_plat_val = _plat_churn.get(_worst_plat, 0) * 100
            _pc_col = 'red' if _worst_plat_val > 10 else ('yellow' if _worst_plat_val > 5 else 'green')
            chart_caption(_pc_col, f"{_worst_plat} tiene mayor churn: {_worst_plat_val:.1f}%.")
            st.plotly_chart(charts.churn_by_platform_bar(_plat_churn), use_container_width=True)
        with col2:
            _plan_churn = churn.get('by_plan', {})
            _worst_plan = max(_plan_churn, key=_plan_churn.get) if _plan_churn else ''
            _worst_plan_val = _plan_churn.get(_worst_plan, 0) * 100
            _pp_col = 'red' if _worst_plan_val > 15 else ('yellow' if _worst_plan_val > 7 else 'green')
            chart_caption(_pp_col, f"Plan con más churn: {str(_worst_plan)[:35]} ({_worst_plan_val:.1f}%).")
            st.plotly_chart(charts.churn_by_plan_bar(_plan_churn), use_container_width=True)
        with col3:
            _era_churn = churn.get('by_era', {})
            _post = _era_churn.get('post_nov_2025', 0) * 100
            _pre = _era_churn.get('pre_nov_2025', 0) * 100
            _era_col = 'green' if _post < _pre else 'red'
            chart_caption(_era_col, f"Post-paywall {_post:.1f}% vs pre-paywall {_pre:.1f}%. {'Mejorando.' if _post < _pre else 'Atencion.'}")
            st.plotly_chart(charts.churn_by_era_bar(_era_churn), use_container_width=True)

        st.markdown("""
        <div style="background:#FEF2F2;border:1px solid #FECACA;border-radius:10px;padding:16px;font-family:Inter,sans-serif;margin:16px 0">
            <b style="color:#EF4444">Por que el churn global se ve tan alto?</b><br>
            <span style="font-size:13px;color:#1A1D2E">
            El grueso de los churneados se fueron <i>antes de noviembre 2025</i>, cuando Sosafe no tenia paywall
            ni el producto completo. Ese churn historico no es recuperable con campanas de reactivacion normales.
            El churn real post-producto (post-Nov 2025) es significativamente menor y mas manejable.
            </span>
        </div>
        """, unsafe_allow_html=True)

        st.markdown('### Churneados últimos 90 días — Lista para win-back')
        cutoff_90 = (pd.Timestamp.now(tz='UTC') - pd.Timedelta(days=90)).strftime('%Y-%m-%d')
        recent_churn = df_full[
            (~df_full['is_active']) &
            (pd.to_datetime(df_full['Next Billing Date'], utc=True, errors='coerce') >= pd.Timestamp(cutoff_90, tz='UTC'))
        ][['Email', 'First name', 'Description', 'mrr_contribution', 'has_sosafe_camera', 'Next Billing Date', 'platform']].copy()
        recent_churn.columns = ['Email', 'Nombre', 'Plan', 'MRR (CLP)', 'Tiene camara', 'Fecha churn', 'Plataforma']
        st.dataframe(recent_churn, use_container_width=True, hide_index=True, height=300)
        st.download_button(
            'Descargar lista win-back CSV',
            recent_churn.to_csv(index=False).encode('utf-8'),
            'sosafe_winback_90dias.csv', 'text/csv'
        )

        ai_box(format_churn_prompt, churn)

    # ── COHORTS ──
    with tabs[5]:
        st.markdown('## 📅 Análisis de Cohortes')

        if not cohorts.empty:
            avg_1m = cohorts['1m'].mean() if '1m' in cohorts.columns else 0
            avg_3m = cohorts['3m'].mean() if '3m' in cohorts.columns else 0
            avg_6m = cohorts['6m'].mean() if '6m' in cohorts.columns else 0
            c1, c2, c3 = st.columns(3)
            c1.metric('Retención 1 mes (prom.)', f"{avg_1m:.1f}%")
            c2.metric('Retención 3 meses (prom.)', f"{avg_3m:.1f}%")
            c3.metric('Retención 6 meses (prom.)', f"{avg_6m:.1f}%")

            st.markdown('### Retención mes a mes por cohorte (%)')
            st.markdown('*Scroll horizontal para ver todos los meses.*')
            _coh_col = 'green' if avg_3m >= 60 else ('yellow' if avg_3m >= 30 else 'red')
            chart_caption(_coh_col, f"Retención promedio a 3 meses: {avg_3m:.1f}%. {'Saludable.' if avg_3m >= 60 else 'Mejorable.' if avg_3m >= 30 else 'Critico.'}")
            st.plotly_chart(charts.cohort_heatmap(cohorts), use_container_width=True)

            if '3m' in cohorts.columns:
                best_cohort = cohorts['3m'].idxmax()
                worst_cohort = cohorts['3m'].idxmin()
                st.markdown(f"""
                <div style="background:#F4F6FA;border-radius:8px;padding:12px;font-family:Inter,sans-serif;margin-top:8px">
                    <span style="color:#10B97E;font-weight:700">Mejor cohorte a 3m:</span> {best_cohort} — {cohorts.loc[best_cohort,'3m']:.1f}% retencion<br>
                    <span style="color:#EF4444;font-weight:700">Peor cohorte a 3m:</span> {worst_cohort} — {cohorts.loc[worst_cohort,'3m']:.1f}% retencion
                </div>
                """, unsafe_allow_html=True)

            if not era_retention.empty:
                st.markdown('### Retención pre vs post Nov 2025')
                _post_ret = era_retention[era_retention['era'] == 'post_nov_2025']['retention_pct'].mean() if 'era' in era_retention.columns else 0
                _pre_ret = era_retention[era_retention['era'] == 'pre_nov_2025']['retention_pct'].mean() if 'era' in era_retention.columns else 0
                _era_ret_col = 'green' if _post_ret >= _pre_ret else 'yellow'
                chart_caption(_era_ret_col, f"Post-paywall retiene {_post_ret:.1f}% promedio vs {_pre_ret:.1f}% pre-Nov 2025.")
                st.plotly_chart(charts.retention_by_era_line(era_retention), use_container_width=True)
        else:
            st.info('No hay suficientes datos para generar el análisis de cohortes.')

    # ── CLTV ──
    with tabs[6]:
        st.markdown('## CLTV — Customer Lifetime Value (CLP)')

        cam_cltv = cltv.get('by_camera', {})
        cltv_cam = cam_cltv.get(True, {}).get('avg_pesos', 0)
        cltv_no_cam = cam_cltv.get(False, {}).get('avg_pesos', 0)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric('CLTV Promedio', clp(cltv['avg_clv_pesos']))
        c2.metric('Días activo promedio', f"{cltv['avg_days_active']:.0f} días")
        c3.metric('CLTV con cámara Sosafe', clp(cltv_cam))
        c4.metric('CLTV sin cámara', clp(cltv_no_cam))

        _top_cltv_plan = max(cltv['by_plan'], key=lambda k: cltv['by_plan'][k].get('avg_pesos', 0)) if cltv['by_plan'] else ''
        _top_cltv_val = cltv['by_plan'].get(_top_cltv_plan, {}).get('avg_pesos', 0) if _top_cltv_plan else 0
        _cltv_col = 'green' if cltv['avg_clv_pesos'] > 50000 else ('yellow' if cltv['avg_clv_pesos'] > 20000 else 'red')
        chart_caption(_cltv_col, f"CLTV promedio {clp(cltv['avg_clv_pesos'])}. Mejor plan: {str(_top_cltv_plan)[:35]} ({clp(_top_cltv_val)}).")
        st.plotly_chart(charts.cltv_by_plan_bar(cltv['by_plan']), use_container_width=True)
        ai_box(format_cltv_prompt, cltv)

    # ── PLATAFORMAS ──
    with tabs[7]:
        st.markdown('## iOS vs Android')
        _plat_list = list(platform_data.items())
        if len(_plat_list) >= 2:
            _pa, _da = _plat_list[0]
            _pb, _db = _plat_list[1]
            _better = _pa if _da.get('churn_rate', 1) <= _db.get('churn_rate', 1) else _pb
            _p_col = 'green' if abs(_da.get('churn_rate', 0) - _db.get('churn_rate', 0)) < 0.05 else 'yellow'
            chart_caption(_p_col, f"{_better} tiene menor churn. iOS: {pct(_da.get('churn_rate',0))} · Android: {pct(_db.get('churn_rate',0))}.")
        st.plotly_chart(charts.platform_comparison_bar(platform_data), use_container_width=True)

        cols = st.columns(len(platform_data))
        for i, (plat, data) in enumerate(platform_data.items()):
            with cols[i]:
                st.markdown(f'### {plat}')
                st.metric('Usuarios totales', f"{data['total_users']:,}".replace(',', '.'))
                st.metric('Activos', f"{data['active_users']:,}".replace(',', '.'))
                st.metric('MRR', clp(data['mrr']))
                st.metric('Churn rate', pct(data['churn_rate']))
                st.metric('Días activo prom.', f"{data['avg_days_active']:.0f}")
                st.metric('CLTV promedio', clp(data['avg_clv_pesos']))

        ai_box(format_platform_prompt, platform_data)

    # ── CÁMARAS ──
    with tabs[8]:
        st.markdown('## Camaras — Impacto en Retención')

        # SECCIÓN 1: SOSAFE HOME
        st.markdown('### Sosafe Home')
        cam_with = camera.get('with_camera', {})
        cam_without = camera.get('without_camera', {})
        churn_diff = round((cam_without.get('churn_rate', 0) - cam_with.get('churn_rate', 0)) * 100, 1)
        days_diff = round(cam_with.get('avg_days_active', 0) - cam_without.get('avg_days_active', 0), 0)

        if churn_diff > 0:
            st.markdown(f"""
            <div style="background:#F0FDF4;border:1px solid #BBF7D0;border-radius:10px;padding:14px;margin-bottom:16px;font-family:Inter,sans-serif;text-align:center">
                <b style="color:#10B97E">La camara Sosafe hace la diferencia</b><br>
                <span style="font-size:13px;color:#1A1D2E">Con camara: <b>{churn_diff}% menos churn</b> · <b>{int(days_diff)} dias mas activos en promedio</b></span>
            </div>
            """, unsafe_allow_html=True)

        col1, col2 = st.columns(2)
        for i, (key, label) in enumerate([('with_camera', 'Con camara Sosafe'), ('without_camera', 'Sin camara')]):
            data = camera.get(key, {})
            with [col1, col2][i]:
                st.markdown(f'#### {label}')
                st.metric('Usuarios', f"{data.get('total_users', 0):,}".replace(',', '.'))
                st.metric('Churn rate', pct(data.get('churn_rate', 0)))
                st.metric('Dias activo promedio', f"{data.get('avg_days_active', 0):.0f}")
                st.metric('MRR', clp(data.get('mrr', 0)))

        _cam_churn_with = cam_with.get('churn_rate', 0) * 100
        _cam_churn_without = cam_without.get('churn_rate', 0) * 100
        _cam_diff = _cam_churn_without - _cam_churn_with
        _cam_col = 'green' if _cam_diff > 5 else ('yellow' if _cam_diff > 0 else 'red')
        chart_caption(_cam_col, f"Con camara: {_cam_churn_with:.1f}% churn vs sin camara: {_cam_churn_without:.1f}%. Diferencia: {_cam_diff:.1f} puntos.")
        st.plotly_chart(charts.camera_impact_bar(camera), use_container_width=True)
        ai_box(format_camera_prompt, camera)

        st.markdown('---')

        # SECCIÓN 2: HISTORIA SMARTLAB
        st.markdown('### Historia Smartlab — Prediccion para Tuya')
        if 'has_smartlab_camera' in df_full.columns:
            smartlab_users = df_full[df_full['has_smartlab_camera']]
        else:
            smartlab_users = pd.DataFrame()

        if not smartlab_users.empty:
            sl_total = len(smartlab_users)
            sl_churned = len(smartlab_users[~smartlab_users['is_active']])
            sl_churn_rate = sl_churned / sl_total if sl_total > 0 else 0
            sl_avg_days = smartlab_users['days_active'].mean()
            churn_no_cam_pct = pct(camera.get('without_camera', {}).get('churn_rate', 0))

            c1, c2, c3 = st.columns(3)
            c1.metric('Usuarios Smartlab', f"{sl_total:,}".replace(',', '.'))
            c2.metric('Churn Smartlab', pct(sl_churn_rate))
            c3.metric('Dias activo prom. Smartlab', f"{sl_avg_days:.0f}")

            st.markdown(f"""
            <div style="background:#F4F6FA;border-radius:8px;padding:12px;font-family:Inter,sans-serif;font-size:13px;color:#1A1D2E;line-height:1.7;margin-top:8px">
                <b>Que predice esto para Tuya?</b><br>
                Los usuarios con camara Smartlab tuvieron {pct(sl_churn_rate)} de churn vs {churn_no_cam_pct} sin camara.
                Esto sugiere que cualquier camara integrada al producto mejora la retencion.
                Con Tuya esperamos un comportamiento similar o mejor dado que la integracion es mas fluida.
            </div>
            """, unsafe_allow_html=True)
        else:
            st.info('No se encontraron usuarios con camara Smartlab en los datos.')

        st.markdown('---')

        # SECCIÓN 3: OPORTUNIDAD UPSELL
        st.markdown('### Oportunidad — Activos sin camara')
        no_cam_active = df_full[
            df_full['is_active'] &
            (~df_full['has_sosafe_camera'])
        ][['Email', 'First name', 'Description', 'mrr_contribution', 'platform', 'days_active']].copy()
        no_cam_active.columns = ['Email', 'Nombre', 'Plan', 'MRR actual', 'Plataforma', 'Dias activo']

        st.metric('Activos sin camara Sosafe Home', f"{len(no_cam_active):,}".replace(',', '.'),
                  help='Usuarios activos que aun no tienen camara — oportunidad de upsell.')
        st.dataframe(no_cam_active, use_container_width=True, hide_index=True, height=250)
        st.download_button('Descargar activos sin camara CSV',
                           no_cam_active.to_csv(index=False).encode('utf-8'),
                           'sosafe_upsell_sin_camara.csv', 'text/csv')

        if 'has_tuya_camera' in df_full.columns:
            tuya_churned = df_full[
                (~df_full['is_active']) &
                (df_full['has_tuya_camera'])
            ][['Email', 'First name', 'Description', 'mrr_contribution', 'platform', 'Next Billing Date']].copy()
            tuya_churned.columns = ['Email', 'Nombre', 'Plan', 'MRR perdido', 'Plataforma', 'Fecha churn']
            if not tuya_churned.empty:
                st.markdown(f'**Churneados con camara Tuya: {len(tuya_churned)} usuarios** — lista para win-back especifico.')
                st.download_button('Descargar churneados Tuya CSV',
                                   tuya_churned.to_csv(index=False).encode('utf-8'),
                                   'sosafe_winback_tuya.csv', 'text/csv')

    # ── AUDIENCIAS ──
    with tabs[9]:
        st.markdown('## Audiencias Accionables')

        seg_config = [
            ('canceled_in_window', 'Cancelados en Ventana', """
Usuarios que cancelaron su suscripción en la tienda (App Store o Google Play) pero cuyo acceso Sosafe sigue activo hasta la próxima fecha de facturación. Son clientes que tomaron la decisión de irse pero aún no se han ido — están en una ventana de gracia donde todavía pueden ser recuperados sin fricciones técnicas. Es el segmento de mayor urgencia porque el tiempo corre: una vez que venza su fecha, se van definitivamente. La conversación con ellos debe ser inmediata, directa y con una oferta concreta.
            """.strip(), '#EF4444'),

            ('at_risk_active', 'Activos en Riesgo', """
Clientes que están pagando y activos, pero que presentan las dos señales de alerta más fuertes de churn temprano: llevan menos de 60 días usando Sosafe y no tienen una cámara Sosafe Home instalada. Los datos históricos muestran que los usuarios sin cámara tienen una tasa de churn significativamente mayor. En sus primeros 60 días, el cliente aún está decidiendo si Sosafe vale la pena — si en ese período no experimenta el producto con cámara, la probabilidad de que no renueve es alta. Este segmento requiere activación de hardware urgente o acompañamiento para que el usuario entienda el valor antes de que sea tarde.
            """.strip(), '#E8431A'),

            ('no_tuya_active', 'Activos sin Cámara Tuya', """
Clientes activos en cualquier plan que aún no tienen una cámara Tuya integrada. Las cámaras Tuya amplían el ecosistema de vigilancia del hogar del usuario y generan una adhesión adicional al producto — mientras más hardware conectado, mayor es la fricción de irse. Este segmento representa la oportunidad de upsell más directa: el cliente ya confía en Sosafe y está pagando, solo falta darle el incentivo para agregar hardware. Una oferta de cámara Tuya a precio especial puede aumentar su LTV y reducir su probabilidad de churn de forma significativa.
            """.strip(), '#F59E0B'),

            ('smartlab_migration', 'Smartlab a Migrar', """
Usuarios que se fueron (churnearon) después de noviembre 2025 y que tenían instalada una cámara Smartlab — el modelo que Sosafe deprecó en ese período. Estos clientes tuvieron una experiencia real con el producto y se fueron mayoritariamente por la discontinuación de su hardware, no porque Sosafe no les sirviera. Son usuarios de alto potencial de reactivación porque ya vivieron el valor del servicio con cámara, ya entendieron el producto, y su motivo de salida fue técnico y puntual, no insatisfacción profunda. Una oferta de migración a cámara Sosafe Home o Tuya es el mensaje correcto para este grupo.
            """.strip(), '#4F8EF7'),

            ('high_value_lost', 'High Value Perdidos', """
Clientes churneados que estaban en los planes de mayor valor de Sosafe: Basic, Standard, Pro o Chubb. Son pocos en número pero representan el mayor MRR potencial recuperable por persona. Eligieron un plan premium, lo que indica que en su momento evaluaron el producto y decidieron pagar más por más funcionalidades — tienen un perfil de alta disposición a pagar. Su churn puede deberse a múltiples razones (precio, experiencia, competencia), pero su historial demuestra que son el tipo de cliente que Sosafe quiere retener. Una propuesta personalizada con beneficios exclusivos tiene alta probabilidad de resonar.
            """.strip(), '#10B97E'),

            ('paywall_churned', 'Activados por Paywall Churneados', """
Usuarios que se suscribieron a Sosafe a partir de noviembre 2025 — es decir, fueron los primeros en convertir bajo el nuevo modelo de paywall (límite de 8 visualizaciones gratuitas) — y que posteriormente churnearon. Son relevantes porque ya conocen el producto real, pagaron por él al menos una vez, y representan la cohorte más reciente de ex-clientes. Su churn puede indicar que el producto no cumplió la promesa percibida durante el período gratuito, o que la propuesta de valor no fue suficiente para sostener la suscripción. Es el segmento ideal para entender qué falló en la experiencia post-conversión.
            """.strip(), '#9099B5'),

            ('no_value_pre2025', 'Sin Valor Pre-2025', """
Usuarios churneados que se suscribieron antes de noviembre 2025, cuando Sosafe operaba sin paywall y con un modelo de producto diferente — sin el límite de visualizaciones y sin las mejoras de la plataforma actual. Nunca experimentaron el Sosafe de hoy: la app con paywall activo, las nuevas funcionalidades y la integración de cámaras mejorada. Su salida se dio en un contexto de producto distinto, por lo que reactivarlos implica presentarles esencialmente un producto nuevo. Requieren una comunicación de reintroducción total, no de "bienvenida de vuelta", sino de "este es el Sosafe que no conociste".
            """.strip(), '#9099B5'),

            ('churned_no_camera', 'Churneados sin Cámara', """
Ex-clientes que durante toda su relación con Sosafe nunca tuvieron ninguna cámara instalada — ni Sosafe Home, ni Smartlab, ni Tuya. Son el segmento de menor engagement histórico: usaron el servicio sin el componente de hardware que más correlaciona con retención y valor percibido. Sin cámara, la experiencia de Sosafe se reduce a la alarma comunitaria y la app, sin la capa de videovigilancia que diferencia el producto. Su disposición a re-suscribirse es la más baja de todos los segmentos. Si se activa este grupo, debe hacerse con una propuesta que incluya hardware desde el inicio — de lo contrario, el patrón de churn se repetirá.
            """.strip(), '#9099B5'),
        ]

        _active_keys = {'canceled_in_window', 'at_risk_active', 'no_tuya_active'}
        _churned_keys = {'smartlab_migration', 'high_value_lost', 'paywall_churned', 'no_value_pre2025', 'churned_no_camera'}
        mrr_en_riesgo = sum(mrr_recovery_potential(audiences.get(k, pd.DataFrame())) for k in _active_keys)
        mrr_recuperable = sum(mrr_recovery_potential(audiences.get(k, pd.DataFrame())) for k in _churned_keys)
        total_personas = sum(len(audiences.get(k, pd.DataFrame())) for k, *_ in seg_config)
        total_personas_str = f"{total_personas:,}".replace(',', '.')
        col_h1, col_h2 = st.columns(2)
        with col_h1:
            st.markdown(f"""
            <div style="background:linear-gradient(135deg,#EF444415,#E8431A15);border:1px solid #EF444440;border-radius:12px;padding:20px;font-family:Inter,sans-serif;text-align:center">
                <div style="font-size:10px;text-transform:uppercase;letter-spacing:0.08em;color:#EF4444;font-weight:700">MRR EN RIESGO (ACTIVOS)</div>
                <div style="font-size:32px;font-weight:800;color:#1A1D2E;line-height:1.1">{clp(mrr_en_riesgo)}<span style="font-size:13px;font-weight:400;color:#5C6280">/mes</span></div>
                <div style="font-size:12px;color:#5C6280;margin-top:4px">usuarios activos en segmentos de riesgo</div>
            </div>
            """, unsafe_allow_html=True)
        with col_h2:
            st.markdown(f"""
            <div style="background:linear-gradient(135deg,#10B97E15,#4F8EF715);border:1px solid #10B97E40;border-radius:12px;padding:20px;font-family:Inter,sans-serif;text-align:center">
                <div style="font-size:10px;text-transform:uppercase;letter-spacing:0.08em;color:#10B97E;font-weight:700">MRR POTENCIAL RECUPERABLE (CHURNEADOS)</div>
                <div style="font-size:32px;font-weight:800;color:#1A1D2E;line-height:1.1">{clp(mrr_recuperable)}<span style="font-size:13px;font-weight:400;color:#5C6280">/mes</span></div>
                <div style="font-size:12px;color:#5C6280;margin-top:4px">{total_personas_str} personas totales en todos los segmentos</div>
            </div>
            """, unsafe_allow_html=True)
        st.markdown('<div style="margin-bottom:16px"></div>', unsafe_allow_html=True)

        for key, label, desc, color in seg_config:
            seg = audiences.get(key, pd.DataFrame())
            mrr_pot = mrr_recovery_potential(seg)
            n = len(seg)
            count_str = f"{n:,}".replace(',', '.')
            mrr_str = clp(mrr_pot)
            with st.expander(f'{label} — {count_str} personas | {mrr_str}/mes potencial'):
                st.markdown(f'<div style="font-size:12px;color:#5C6280;margin-bottom:8px">{desc}</div>', unsafe_allow_html=True)
                if not seg.empty:
                    if key == 'canceled_in_window' and 'days_until_expiry' in seg.columns:
                        st.caption('Ordenado por urgencia (menos dias restantes primero).')
                        seg = seg.sort_values('days_until_expiry')
                    st.dataframe(seg, use_container_width=True, height=280)
                    st.download_button(
                        label=f'Descargar {label} CSV',
                        data=seg.to_csv(index=False).encode('utf-8'),
                        file_name=f'sosafe_{key}.csv',
                        mime='text/csv',
                        key=f'dl_{key}',
                    )
                else:
                    st.info('No hay usuarios en este segmento.')

                if not seg.empty:
                    st.markdown('---')

                    # ── Q&A CON IA ──
                    st.markdown('#### 🤖 Pregunta a Claude sobre esta audiencia')
                    q_key = f'q_{key}'
                    qa_key = f'qa_{key}'
                    question = st.text_area(
                        'Escribe tu pregunta',
                        key=q_key,
                        placeholder='Ej: ¿Cuál es la mejor estrategia para reactivar este segmento?',
                        height=80,
                        label_visibility='collapsed',
                    )
                    if st.button('Preguntar a Claude', key=f'btn_q_{key}'):
                        with st.spinner('Consultando IA...'):
                            st.session_state[qa_key] = ask_audience(label, seg, question)
                    if st.session_state.get(qa_key):
                        st.markdown(
                            f'<div style="background:#F8F9FF;border-left:3px solid #4F8EF7;'
                            f'padding:12px 16px;border-radius:0 8px 8px 0;font-size:14px;'
                            f'white-space:pre-wrap;color:#1A1D2E">{st.session_state[qa_key]}</div>',
                            unsafe_allow_html=True,
                        )

                    st.markdown('---')

                    # ── CREACIÓN DE CONTENIDO ──
                    st.markdown('#### ✉️ Crear contenido para esta audiencia')
                    offer_key = f'offer_{key}'
                    email_key = f'email_{key}'
                    push_key = f'push_{key}'
                    offer = st.text_input(
                        'Describe la oferta que le darás a esta audiencia',
                        key=offer_key,
                        placeholder='Ej: 70% de descuento en cámaras Sosafe Home',
                        label_visibility='visible',
                    )
                    col_email, col_push = st.columns(2)
                    with col_email:
                        if st.button('📧 Crear email', key=f'btn_email_{key}', use_container_width=True):
                            with st.spinner('Generando email...'):
                                st.session_state[email_key] = create_email(label, seg, offer)
                    with col_push:
                        if st.button('📲 Crear push notification', key=f'btn_push_{key}', use_container_width=True):
                            with st.spinner('Generando push...'):
                                st.session_state[push_key] = create_push(label, seg, offer)

                    if st.session_state.get(email_key):
                        st.markdown('**Email generado:**')
                        st.markdown(
                            f'<div style="background:#F0FAF4;border-left:3px solid #10B97E;'
                            f'padding:12px 16px;border-radius:0 8px 8px 0;font-size:13px;'
                            f'white-space:pre-wrap;color:#1A1D2E">{st.session_state[email_key]}</div>',
                            unsafe_allow_html=True,
                        )
                    if st.session_state.get(push_key):
                        st.markdown('**Push notifications generadas:**')
                        st.markdown(
                            f'<div style="background:#FFF8F0;border-left:3px solid #F59E0B;'
                            f'padding:12px 16px;border-radius:0 8px 8px 0;font-size:13px;'
                            f'white-space:pre-wrap;color:#1A1D2E">{st.session_state[push_key]}</div>',
                            unsafe_allow_html=True,
                        )

        st.markdown('---')

        zip_buf = _io.BytesIO()
        with zipfile.ZipFile(zip_buf, 'w', zipfile.ZIP_DEFLATED) as zf:
            for key, label, *_ in seg_config:
                seg = audiences.get(key, pd.DataFrame())
                if not seg.empty:
                    zf.writestr(f'sosafe_{key}.csv', seg.to_csv(index=False))
        zip_buf.seek(0)
        st.download_button(
            'Descargar todos los segmentos (ZIP)',
            zip_buf,
            'sosafe_audiencias_completo.zip',
            'application/zip',
        )

        ai_box(format_audiences_prompt, audiences, mrr_recovery_potential)
