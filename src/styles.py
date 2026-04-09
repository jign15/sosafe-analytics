"""
Sosafe Analytics Engine — Visual Design System
================================================
Inject via:
    from src.styles import apply_styles, kpi_card
    st.markdown(apply_styles(), unsafe_allow_html=True)

Design language: light-mode enterprise analytics.
Primary accent:  #E8431A  (Sosafe orange-red)
Background:      #F8F9FC  (light grey-white)
Surface:         #FFFFFF  (white card)
Border:          #E2E5EF  (soft grey)
Text primary:    #1A1D2E
Text secondary:  #5C6280
Positive:        #10B97E  (emerald green)
Negative:        #EF4444  (red)
Warning:         #F59E0B  (amber)
"""

from __future__ import annotations


# ── PALETTE (single source of truth) ─────────────────────────────────────────

_COLORS = {
    "bg_page":        "#F8F9FC",
    "bg_sidebar":     "#F0F2F7",
    "bg_surface":     "#FFFFFF",
    "bg_surface_alt": "#F4F6FA",
    "bg_hover":       "#EEF0F6",
    "border":         "#E2E5EF",
    "border_light":   "#CBD0DF",

    "accent":         "#E8431A",   # Sosafe orange-red
    "accent_hover":   "#FF5528",
    "accent_dim":     "rgba(232,67,26,0.10)",
    "accent_glow":    "rgba(232,67,26,0.20)",

    "blue":           "#4F8EF7",   # secondary data accent
    "blue_dim":       "rgba(79,142,247,0.10)",

    "positive":       "#10B97E",
    "positive_dim":   "rgba(16,185,126,0.10)",
    "negative":       "#EF4444",
    "negative_dim":   "rgba(239,68,68,0.10)",
    "warning":        "#F59E0B",
    "warning_dim":    "rgba(245,158,11,0.10)",
    "info":           "#4F8EF7",
    "info_dim":       "rgba(79,142,247,0.10)",

    "text_primary":   "#1A1D2E",
    "text_secondary": "#5C6280",
    "text_muted":     "#9099B5",
    "text_inverse":   "#F8F9FC",
}


# ── MAIN CSS BLOCK ────────────────────────────────────────────────────────────

def apply_styles() -> str:
    """
    Return the full CSS string to inject into Streamlit.
    Usage:
        st.markdown(apply_styles(), unsafe_allow_html=True)
    """
    c = _COLORS
    css = f"""
<style>
/* ============================================================
   GOOGLE FONTS
   ============================================================ */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

/* ============================================================
   CSS TOKENS
   ============================================================ */
:root {{
    --color-bg:            {c['bg_page']};
    --color-sidebar:       {c['bg_sidebar']};
    --color-surface:       {c['bg_surface']};
    --color-surface-alt:   {c['bg_surface_alt']};
    --color-hover:         {c['bg_hover']};
    --color-border:        {c['border']};
    --color-border-light:  {c['border_light']};

    --color-accent:        {c['accent']};
    --color-accent-hover:  {c['accent_hover']};
    --color-accent-dim:    {c['accent_dim']};
    --color-accent-glow:   {c['accent_glow']};

    --color-positive:      {c['positive']};
    --color-positive-dim:  {c['positive_dim']};
    --color-negative:      {c['negative']};
    --color-negative-dim:  {c['negative_dim']};
    --color-warning:       {c['warning']};
    --color-info:          {c['blue']};

    --color-text:          {c['text_primary']};
    --color-text-secondary:{c['text_secondary']};
    --color-text-muted:    {c['text_muted']};

    --font-ui:    'Inter', system-ui, -apple-system, sans-serif;
    --font-mono:  'JetBrains Mono', 'Fira Code', monospace;

    --radius-sm:  6px;
    --radius-md:  10px;
    --radius-lg:  14px;
    --radius-xl:  20px;

    --shadow-sm:  0 1px 3px rgba(0,0,0,0.08);
    --shadow-md:  0 4px 16px rgba(0,0,0,0.12);
    --shadow-lg:  0 8px 32px rgba(0,0,0,0.15);
    --shadow-accent: 0 0 20px {c['accent_glow']};

    --transition: 180ms cubic-bezier(0.4, 0, 0.2, 1);

    --space-1: 4px;
    --space-2: 8px;
    --space-3: 12px;
    --space-4: 16px;
    --space-6: 24px;
    --space-8: 32px;
    --space-12: 48px;
}}

/* ============================================================
   GLOBAL RESET & BASE
   ============================================================ */
html, body, [class*="css"] {{
    font-family: var(--font-ui) !important;
    color: var(--color-text) !important;
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
}}

/* Page background */
.stApp {{
    background-color: var(--color-bg) !important;
}}

/* Main content area */
.main .block-container {{
    padding-top: var(--space-6) !important;
    padding-bottom: var(--space-12) !important;
    max-width: 1400px !important;
}}

/* Remove default Streamlit red focus ring junk */
*:focus {{
    outline-color: var(--color-accent) !important;
}}

/* ============================================================
   TYPOGRAPHY
   ============================================================ */
h1, h2, h3, h4, h5, h6 {{
    font-family: var(--font-ui) !important;
    font-weight: 600 !important;
    color: var(--color-text) !important;
    letter-spacing: -0.02em;
    line-height: 1.25;
}}

h1 {{ font-size: 1.875rem !important; }}   /* 30px */
h2 {{ font-size: 1.5rem   !important; }}   /* 24px */
h3 {{ font-size: 1.25rem  !important; }}   /* 20px */
h4 {{ font-size: 1.125rem !important; }}   /* 18px */

/* Markdown paragraph */
.stMarkdown p {{
    font-size: 0.9375rem !important;   /* 15px */
    line-height: 1.65 !important;
    color: var(--color-text-secondary) !important;
}}

/* Section dividers */
hr {{
    border: none !important;
    border-top: 1px solid var(--color-border) !important;
    margin: var(--space-8) 0 !important;
}}

/* Code / monospace */
code, pre, .stCode {{
    font-family: var(--font-mono) !important;
    font-size: 0.8125rem !important;
    background: var(--color-surface-alt) !important;
    color: var(--color-accent) !important;
    border-radius: var(--radius-sm) !important;
}}

/* ============================================================
   SIDEBAR
   ============================================================ */
[data-testid="stSidebar"] {{
    background-color: var(--color-sidebar) !important;
    border-right: 1px solid var(--color-border) !important;
}}

[data-testid="stSidebar"] .stMarkdown h1,
[data-testid="stSidebar"] .stMarkdown h2,
[data-testid="stSidebar"] .stMarkdown h3 {{
    color: var(--color-text) !important;
    font-size: 1rem !important;
    font-weight: 600 !important;
}}

[data-testid="stSidebar"] .stMarkdown p,
[data-testid="stSidebar"] label {{
    color: var(--color-text-secondary) !important;
    font-size: 0.875rem !important;
}}

/* Sidebar radio buttons */
[data-testid="stSidebar"] .stRadio label {{
    color: var(--color-text-secondary) !important;
    font-size: 0.9rem !important;
    padding: var(--space-2) var(--space-3) !important;
    border-radius: var(--radius-sm) !important;
    transition: color var(--transition) !important;
}}

[data-testid="stSidebar"] .stRadio label:hover {{
    color: var(--color-text) !important;
}}

/* File uploader */
[data-testid="stFileUploader"] {{
    background: var(--color-surface) !important;
    border: 1.5px dashed var(--color-border-light) !important;
    border-radius: var(--radius-md) !important;
    padding: var(--space-4) !important;
    transition: border-color var(--transition) !important;
}}

[data-testid="stFileUploader"]:hover {{
    border-color: var(--color-accent) !important;
}}

/* ============================================================
   METRIC CARDS  (.stMetric)
   ============================================================ */
[data-testid="stMetric"] {{
    background: var(--color-surface) !important;
    border: 1px solid var(--color-border) !important;
    border-radius: var(--radius-md) !important;
    padding: var(--space-6) var(--space-6) var(--space-4) !important;
    box-shadow: var(--shadow-sm) !important;
    position: relative !important;
    overflow: visible !important;
    transition: border-color var(--transition), box-shadow var(--transition) !important;
    min-width: 0 !important;
    height: auto !important;
}}

[data-testid="stMetric"]::before {{
    content: '';
    position: absolute;
    top: 0; left: 0;
    width: 3px; height: 100%;
    background: var(--color-accent);
    border-radius: var(--radius-sm) 0 0 var(--radius-sm);
}}

[data-testid="stMetric"]:hover {{
    border-color: var(--color-border-light) !important;
    box-shadow: var(--shadow-md) !important;
}}

/* Metric label — wrap, never truncate */
[data-testid="stMetric"] label,
[data-testid="stMetricLabel"],
[data-testid="stMetricLabel"] > div,
[data-testid="stMetricLabel"] p {{
    font-size: 0.68rem !important;
    font-weight: 500 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.05em !important;
    color: var(--color-text-secondary) !important;
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: clip !important;
    word-break: break-word !important;
    line-height: 1.35 !important;
    max-width: 100% !important;
}}

/* Metric value — wrap, never truncate */
[data-testid="stMetricValue"],
[data-testid="stMetricValue"] > div {{
    font-size: 1.625rem !important;
    font-weight: 700 !important;
    color: var(--color-text) !important;
    letter-spacing: -0.03em !important;
    line-height: 1.15 !important;
    font-feature-settings: 'tnum' !important;
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: clip !important;
    word-break: break-word !important;
    max-width: 100% !important;
}}

/* Metric delta — wrap */
[data-testid="stMetricDelta"],
[data-testid="stMetricDelta"] > div {{
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: clip !important;
    max-width: 100% !important;
}}

[data-testid="stMetricDelta"] svg + div,
[data-testid="stMetricDelta"][data-direction="up"] {{
    color: var(--color-positive) !important;
    font-size: 0.75rem !important;
    font-weight: 500 !important;
}}

/* Metric delta — negative */
[data-testid="stMetricDelta"][data-direction="down"] {{
    color: var(--color-negative) !important;
    font-size: 0.75rem !important;
    font-weight: 500 !important;
}}

/* ============================================================
   TABS
   ============================================================ */
.stTabs [data-baseweb="tab-list"] {{
    background: transparent !important;
    border-bottom: 1px solid var(--color-border) !important;
    gap: var(--space-1) !important;
    padding-bottom: 0 !important;
}}

.stTabs [data-baseweb="tab"] {{
    background: transparent !important;
    color: var(--color-text-secondary) !important;
    font-size: 0.875rem !important;
    font-weight: 500 !important;
    padding: var(--space-3) var(--space-4) !important;
    border-radius: var(--radius-sm) var(--radius-sm) 0 0 !important;
    border: none !important;
    border-bottom: 2px solid transparent !important;
    transition: color var(--transition), border-color var(--transition) !important;
    margin-bottom: -1px !important;
}}

.stTabs [data-baseweb="tab"]:hover {{
    color: var(--color-text) !important;
    background: var(--color-hover) !important;
}}

.stTabs [aria-selected="true"] {{
    color: var(--color-accent) !important;
    border-bottom-color: var(--color-accent) !important;
    background: transparent !important;
    font-weight: 600 !important;
}}

/* Tab content panel */
.stTabs [data-baseweb="tab-panel"] {{
    padding-top: var(--space-6) !important;
}}

/* ============================================================
   EXPANDER / ACCORDION
   ============================================================ */
[data-testid="stExpander"] {{
    background: var(--color-surface) !important;
    border: 1px solid var(--color-border) !important;
    border-radius: var(--radius-md) !important;
    margin-bottom: var(--space-3) !important;
    overflow: hidden !important;
    box-shadow: var(--shadow-sm) !important;
    transition: border-color var(--transition) !important;
}}

[data-testid="stExpander"]:hover {{
    border-color: var(--color-border-light) !important;
}}

[data-testid="stExpander"] summary {{
    padding: var(--space-4) var(--space-6) !important;
    font-weight: 600 !important;
    font-size: 0.9375rem !important;
    color: var(--color-text) !important;
    cursor: pointer !important;
    list-style: none !important;
    display: flex !important;
    align-items: center !important;
    gap: var(--space-2) !important;
}}

[data-testid="stExpander"] summary:hover {{
    background: var(--color-hover) !important;
}}

[data-testid="stExpander"] [data-testid="stExpanderDetails"] {{
    padding: 0 var(--space-6) var(--space-6) !important;
    border-top: 1px solid var(--color-border) !important;
}}

/* ============================================================
   DATA TABLE / DATAFRAME
   ============================================================ */
[data-testid="stDataFrame"] {{
    border: 1px solid var(--color-border) !important;
    border-radius: var(--radius-md) !important;
    overflow: hidden !important;
    box-shadow: var(--shadow-sm) !important;
}}

/* ============================================================
   BUTTONS
   ============================================================ */
/* Primary / default button */
.stButton > button,
button[kind="primary"] {{
    background: var(--color-accent) !important;
    color: white !important;
    border: none !important;
    border-radius: var(--radius-sm) !important;
    padding: var(--space-2) var(--space-6) !important;
    font-family: var(--font-ui) !important;
    font-weight: 600 !important;
    font-size: 0.875rem !important;
    letter-spacing: 0.01em !important;
    transition: background var(--transition), box-shadow var(--transition), transform var(--transition) !important;
    cursor: pointer !important;
}}

.stButton > button:hover {{
    background: var(--color-accent-hover) !important;
    box-shadow: var(--shadow-accent) !important;
    transform: translateY(-1px) !important;
}}

.stButton > button:active {{
    transform: translateY(0) !important;
}}

/* Download button */
.stDownloadButton > button {{
    background: var(--color-surface-alt) !important;
    color: var(--color-accent) !important;
    border: 1px solid var(--color-accent) !important;
    border-radius: var(--radius-sm) !important;
    padding: var(--space-2) var(--space-4) !important;
    font-family: var(--font-ui) !important;
    font-weight: 600 !important;
    font-size: 0.8125rem !important;
    letter-spacing: 0.02em !important;
    transition: all var(--transition) !important;
    cursor: pointer !important;
}}

.stDownloadButton > button:hover {{
    background: var(--color-accent) !important;
    color: white !important;
    box-shadow: var(--shadow-accent) !important;
    transform: translateY(-1px) !important;
}}

/* ============================================================
   INPUTS & SELECTS
   ============================================================ */
.stTextInput input,
.stNumberInput input,
.stSelectbox select,
.stTextArea textarea,
[data-baseweb="input"] input,
[data-baseweb="select"] div[class*="ValueContainer"] {{
    background: var(--color-surface-alt) !important;
    border: 1px solid var(--color-border-light) !important;
    border-radius: var(--radius-sm) !important;
    color: var(--color-text) !important;
    font-family: var(--font-ui) !important;
    font-size: 0.9rem !important;
    transition: border-color var(--transition), box-shadow var(--transition) !important;
}}

.stTextInput input:focus,
.stNumberInput input:focus,
.stTextArea textarea:focus {{
    border-color: var(--color-accent) !important;
    box-shadow: 0 0 0 3px var(--color-accent-dim) !important;
    outline: none !important;
}}

/* Chat input */
[data-testid="stChatInput"] textarea {{
    background: var(--color-surface-alt) !important;
    border: 1px solid var(--color-border-light) !important;
    border-radius: var(--radius-md) !important;
    color: var(--color-text) !important;
    font-family: var(--font-ui) !important;
}}

[data-testid="stChatInput"] textarea:focus {{
    border-color: var(--color-accent) !important;
    box-shadow: 0 0 0 3px var(--color-accent-dim) !important;
}}

/* ============================================================
   CHAT MESSAGES
   ============================================================ */
[data-testid="stChatMessage"] {{
    background: var(--color-surface) !important;
    border: 1px solid var(--color-border) !important;
    border-radius: var(--radius-md) !important;
    padding: var(--space-4) var(--space-6) !important;
    margin-bottom: var(--space-3) !important;
}}

/* ============================================================
   SPINNER & PROGRESS
   ============================================================ */
[data-testid="stSpinner"] {{
    color: var(--color-accent) !important;
}}

.stProgress > div > div > div {{
    background: var(--color-accent) !important;
}}

/* ============================================================
   INFO / WARNING / ERROR / SUCCESS ALERTS
   ============================================================ */
[data-testid="stAlert"] {{
    border-radius: var(--radius-md) !important;
    border: 1px solid var(--color-border) !important;
    font-size: 0.875rem !important;
}}

/* ============================================================
   PLOTLY CHART CONTAINER
   ============================================================ */
[data-testid="stPlotlyChart"] {{
    background: var(--color-surface) !important;
    border: 1px solid var(--color-border) !important;
    border-radius: var(--radius-md) !important;
    padding: var(--space-4) !important;
    box-shadow: var(--shadow-sm) !important;
}}

/* ============================================================
   SCROLLBAR STYLING
   ============================================================ */
::-webkit-scrollbar {{
    width: 6px;
    height: 6px;
}}

::-webkit-scrollbar-track {{
    background: var(--color-bg);
}}

::-webkit-scrollbar-thumb {{
    background: var(--color-border-light);
    border-radius: 10px;
}}

::-webkit-scrollbar-thumb:hover {{
    background: var(--color-text-muted);
}}

/* ============================================================
   CUSTOM KPI CARD COMPONENT (used with kpi_card() function)
   ============================================================ */
.sae-kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 16px;
    margin-bottom: 24px;
}}

.sae-kpi {{
    background: {c['bg_surface']};
    border: 1px solid {c['border']};
    border-radius: 10px;
    padding: 20px 24px 16px;
    position: relative;
    overflow: hidden;
    transition: border-color 180ms ease, box-shadow 180ms ease;
    font-family: 'Inter', system-ui, sans-serif;
}}

.sae-kpi::before {{
    content: '';
    position: absolute;
    top: 0; left: 0;
    width: 100%; height: 2px;
    background: linear-gradient(90deg, {c['accent']}, {c['blue']});
}}

.sae-kpi:hover {{
    border-color: {c['border_light']};
    box-shadow: 0 4px 16px rgba(0,0,0,0.10);
}}

.sae-kpi__label {{
    font-size: 11px;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: {c['text_secondary']};
    margin-bottom: 8px;
}}

.sae-kpi__value {{
    font-size: 28px;
    font-weight: 700;
    color: {c['text_primary']};
    letter-spacing: -0.03em;
    line-height: 1.1;
    font-feature-settings: 'tnum';
    margin-bottom: 8px;
}}

.sae-kpi__delta {{
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-size: 12px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 20px;
}}

.sae-kpi__delta--up {{
    color: {c['positive']};
    background: {c['positive_dim']};
}}

.sae-kpi__delta--down {{
    color: {c['negative']};
    background: {c['negative_dim']};
}}

.sae-kpi__delta--neutral {{
    color: {c['text_secondary']};
    background: rgba(139,146,168,0.12);
}}

/* ============================================================
   CUSTOM HEADER BAR  (used with render_header() function)
   ============================================================ */
.sae-header {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 12px 0 20px;
    border-bottom: 1px solid {c['border']};
    margin-bottom: 28px;
    font-family: 'Inter', system-ui, sans-serif;
}}

.sae-header__brand {{
    display: flex;
    align-items: center;
    gap: 10px;
}}

.sae-header__logo-mark {{
    width: 34px;
    height: 34px;
    background: {c['accent']};
    border-radius: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 16px;
    font-weight: 800;
    color: white;
    letter-spacing: -0.05em;
    line-height: 1;
}}

.sae-header__title {{
    font-size: 1.125rem;
    font-weight: 700;
    color: {c['text_primary']};
    letter-spacing: -0.02em;
}}

.sae-header__subtitle {{
    font-size: 0.75rem;
    color: {c['text_secondary']};
    margin-top: 1px;
    font-weight: 400;
}}

.sae-header__meta {{
    display: flex;
    align-items: center;
    gap: 12px;
}}

.sae-header__badge {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: {c['bg_surface']};
    border: 1px solid {c['border_light']};
    border-radius: 20px;
    padding: 5px 12px;
    font-size: 12px;
    font-weight: 500;
    color: {c['text_secondary']};
}}

.sae-header__badge-dot {{
    width: 7px; height: 7px;
    border-radius: 50%;
    background: {c['positive']};
    animation: pulse 2s infinite;
}}

@keyframes pulse {{
    0%, 100% {{ opacity: 1; transform: scale(1); }}
    50%       {{ opacity: 0.5; transform: scale(0.85); }}
}}

/* Section heading style */
.sae-section-title {{
    font-family: 'Inter', system-ui, sans-serif;
    font-size: 0.6875rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: {c['text_muted']};
    padding: 8px 0 12px;
    border-bottom: 1px solid {c['border']};
    margin-bottom: 20px;
}}

</style>
"""
    return css


# ── KPI CARD COMPONENT ────────────────────────────────────────────────────────

def kpi_card(
    title: str,
    value: str | int | float,
    delta: str | None = None,
    delta_direction: str = "neutral",   # "up" | "down" | "neutral"
    prefix: str = "",
    suffix: str = "",
    icon: str = "",
) -> str:
    """
    Return an HTML string for a single KPI card.

    Parameters
    ----------
    title           : str   — Label shown above the value (e.g. 'MRR Total')
    value           : str | int | float — The main metric value
    delta           : str | None — Optional delta text (e.g. '+12%' or '-3 usuarios')
    delta_direction : 'up' | 'down' | 'neutral'
    prefix          : str   — Prepended to value (e.g. '$' or 'CLP ')
    suffix          : str   — Appended to value  (e.g. '%' or ' días')
    icon            : str   — Optional emoji / symbol shown in the label row

    Usage
    -----
        st.markdown(
            kpi_card('MRR Total', 18_450_000, '+8%', 'up', prefix='$'),
            unsafe_allow_html=True
        )

    Or build a 4-column row with st.columns and one card per column.
    """
    # Format numeric values with thousands separator
    if isinstance(value, (int, float)):
        formatted = f"{value:,.0f}"
    else:
        formatted = str(value)

    icon_html = f'<span style="margin-right:4px">{icon}</span>' if icon else ""

    delta_html = ""
    if delta is not None:
        direction_class = {
            "up":      "sae-kpi__delta--up",
            "down":    "sae-kpi__delta--down",
            "neutral": "sae-kpi__delta--neutral",
        }.get(delta_direction, "sae-kpi__delta--neutral")

        arrow = {"up": "▲", "down": "▼", "neutral": "–"}.get(delta_direction, "–")

        delta_html = f"""
        <div class="sae-kpi__delta {direction_class}">
            {arrow} {delta}
        </div>"""

    return f"""
<div class="sae-kpi">
    <div class="sae-kpi__label">{icon_html}{title}</div>
    <div class="sae-kpi__value">{prefix}{formatted}{suffix}</div>
    {delta_html}
</div>"""


# ── HEADER COMPONENT ──────────────────────────────────────────────────────────

def render_header(
    subtitle: str = "Sosafe Analytics Engine",
    record_count: str | None = None,
    last_updated: str | None = None,
) -> str:
    """
    Return HTML for the top header bar.

    Parameters
    ----------
    subtitle        : str   — Short descriptor shown below the brand name
    record_count    : str | None — e.g. '18,432 registros'
    last_updated    : str | None — e.g. 'Actualizado hoy'

    Usage
    -----
        st.markdown(render_header(record_count='18,432 registros'), unsafe_allow_html=True)
    """
    badges_html = ""
    if record_count:
        badges_html += f"""
        <span class="sae-header__badge">
            <span class="sae-header__badge-dot"></span>
            {record_count}
        </span>"""
    if last_updated:
        badges_html += f"""
        <span class="sae-header__badge">{last_updated}</span>"""

    return f"""
<div class="sae-header">
    <div class="sae-header__brand">
        <div class="sae-header__logo-mark">S</div>
        <div>
            <div class="sae-header__title">Sosafe Analytics</div>
            <div class="sae-header__subtitle">{subtitle}</div>
        </div>
    </div>
    <div class="sae-header__meta">
        {badges_html}
    </div>
</div>"""


# ── SECTION TITLE HELPER ──────────────────────────────────────────────────────

def section_title(text: str) -> str:
    """
    Return HTML for a muted uppercase section separator label.

    Usage
    -----
        st.markdown(section_title('Métricas clave'), unsafe_allow_html=True)
    """
    return f'<div class="sae-section-title">{text}</div>'
