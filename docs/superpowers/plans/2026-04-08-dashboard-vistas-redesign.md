# Dashboard Vistas Redesign — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rediseñar las 10 vistas del dashboard Sosafe Analytics con nuevas métricas, gráficos y segmentos accionables.

**Architecture:** Cambios en capas: primero backend (cleaner → metrics → audiences → charts), luego frontend (app.py tab por tab). Python 3.9 — siempre usar `from typing import Optional` en vez de `X | None`.

**Tech Stack:** Python 3.9, Streamlit, Pandas, Plotly, pytest en `/Users/julian/Library/Python/3.9/bin/pytest`

---

## Files tocados

| Archivo | Qué cambia |
|---------|-----------|
| `src/cleaner.py` | +`has_smartlab_camera`, +`has_tuya_camera` |
| `src/metrics.py` | +`calc_cmrr_chart()`, +`calc_retention_by_era()`, +`calc_health_score()`, modificar `calc_cohort_retention()` |
| `src/audiences.py` | +`canceled_in_window`, renombrar `paywall_blocked`→`paywall_churned` con criterio nuevo |
| `src/charts.py` | +`cmrr_chart()`, +`retention_by_era_line()`, +`churn_by_plan_bar()`, +`churn_by_era_bar()` |
| `app.py` | Actualizar los 10 tabs + `compute_all()` |
| `tests/test_cleaner.py` | +tests nuevos campos |
| `tests/test_metrics.py` | +tests nuevas funciones |
| `tests/test_audiences.py` | Actualizar test `paywall_blocked` → `paywall_churned`, +test `canceled_in_window` |

---

## Task 1: Cleaner — has_smartlab_camera + has_tuya_camera

**Files:**
- Modify: `src/cleaner.py:117-120`
- Test: `tests/test_cleaner.py`

- [ ] **Step 1: Agregar test para has_smartlab_camera y has_tuya_camera**

Abrir `tests/test_cleaner.py` y agregar al final:

```python
class TestCameraFields:
    def _make_row(self, smartlab='0', tuya='0'):
        return {
            'Phone': "'+56912345678", 'Email': 'a@b.com',
            'SOSAFE Status': 'Active', 'Store Status': 'Active',
            'Description': 'Lite mensual en iOS', 'Price clp': '2990',
            'Platform billing': 'App Store',
            'Start date Suscription': '2025-01-01T00:00:00.000Z',
            'Next Billing Date': '2026-01-01T00:00:00.000Z',
            'Sosafe Home': '0', 'Smartlab cameras': smartlab,
            'Tuya External cameras': tuya, 'Home address': 'Santiago',
        }

    def test_has_smartlab_camera_true(self):
        df = pd.DataFrame([self._make_row(smartlab='1')])
        result = clean_data(df)
        assert result['has_smartlab_camera'].iloc[0] is True

    def test_has_smartlab_camera_false_when_zero(self):
        df = pd.DataFrame([self._make_row(smartlab='0')])
        result = clean_data(df)
        assert result['has_smartlab_camera'].iloc[0] is False

    def test_has_tuya_camera_true(self):
        df = pd.DataFrame([self._make_row(tuya='2')])
        result = clean_data(df)
        assert result['has_tuya_camera'].iloc[0] is True

    def test_has_tuya_camera_false_when_empty(self):
        df = pd.DataFrame([self._make_row(tuya='')])
        result = clean_data(df)
        assert result['has_tuya_camera'].iloc[0] is False
```

- [ ] **Step 2: Correr tests — deben fallar**

```bash
cd /Users/julian/sosafe/analytics && /Users/julian/Library/Python/3.9/bin/pytest tests/test_cleaner.py::TestCameraFields -v
```
Esperado: FAILED (KeyError o AssertionError)

- [ ] **Step 3: Agregar campos en cleaner.py**

En `src/cleaner.py`, después de la línea `df['has_sosafe_camera'] = ...` (línea ~117), agregar:

```python
    df['has_smartlab_camera'] = (
        df['Smartlab cameras'].astype(str).str.strip()
        .replace('', '0').astype(float).astype(int) > 0
    )
    df['has_tuya_camera'] = (
        df['Tuya External cameras'].astype(str).str.strip()
        .replace('', '0').astype(float).astype(int) > 0
    )
```

- [ ] **Step 4: Correr tests — deben pasar**

```bash
cd /Users/julian/sosafe/analytics && /Users/julian/Library/Python/3.9/bin/pytest tests/test_cleaner.py -v
```
Esperado: PASSED

- [ ] **Step 5: Commit**

```bash
cd /Users/julian/sosafe/analytics && git add src/cleaner.py tests/test_cleaner.py && git commit -m "feat: add has_smartlab_camera and has_tuya_camera fields to cleaner"
```

---

## Task 2: Metrics — calc_cmrr_chart + calc_retention_by_era + calc_health_score + cohort granular

**Files:**
- Modify: `src/metrics.py`
- Test: `tests/test_metrics.py`

- [ ] **Step 1: Agregar tests para nuevas funciones**

Abrir `tests/test_metrics.py` e importar las nuevas funciones al inicio:

```python
from src.metrics import (
    calc_mrr, calc_churn_rate, calc_cltv,
    calc_cohort_retention, calc_platform_comparison,
    calc_camera_impact, calc_nmrr_trend,
    calc_cmrr_chart, calc_retention_by_era, calc_health_score,
)
```

Luego agregar al final del archivo:

```python
class TestCmrrChart:
    def test_cmrr_returns_dataframe_with_required_cols(self):
        rows = [
            active_row(cohort='2025-11'),
            inactive_row(cohort='2025-11'),
            active_row(cohort='2025-12'),
        ]
        df = pd.DataFrame(rows)
        result = calc_cmrr_chart(df)
        assert isinstance(result, pd.DataFrame)
        for col in ['month', 'new_mrr', 'churned_mrr', 'nmrr', 'mrr_base', 'total_mrr']:
            assert col in result.columns, f"Missing column: {col}"

    def test_cmrr_total_mrr_formula(self):
        rows = [
            active_row(mrr=5000, cohort='2025-11'),
            inactive_row(mrr=2000, cohort='2025-11'),
            active_row(mrr=3000, cohort='2025-12'),
        ]
        df = pd.DataFrame(rows)
        result = calc_cmrr_chart(df)
        # For each row: total_mrr = mrr_base + new_mrr - churned_mrr
        for _, row in result.iterrows():
            assert row['total_mrr'] == row['mrr_base'] + row['new_mrr'] - row['churned_mrr']

    def test_cmrr_empty_returns_empty(self):
        result = calc_cmrr_chart(pd.DataFrame())
        assert result.empty


class TestRetentionByEra:
    def test_returns_both_eras(self):
        rows = [
            active_row(era='pre_nov_2025', days=100),
            inactive_row(era='pre_nov_2025', days=20),
            active_row(era='post_nov_2025', days=90),
        ]
        df = pd.DataFrame(rows)
        result = calc_retention_by_era(df)
        assert 'pre_nov_2025' in result['era'].values
        assert 'post_nov_2025' in result['era'].values

    def test_returns_required_cols(self):
        df = pd.DataFrame([active_row(days=60)])
        result = calc_retention_by_era(df)
        for col in ['era', 'month', 'retention_pct']:
            assert col in result.columns


class TestHealthScore:
    def test_perfect_score_no_issues(self):
        diag = {
            'total_chile': 100,
            'inconsistency_store_active_sosafe_inactive': 0,
            'inconsistency_expired_but_active': 0,
            'no_price_mapped': 0,
            'duplicate_emails': 0,
            'no_address': 0,
            'no_start_date': 0,
        }
        assert calc_health_score(diag) == 100

    def test_score_decreases_with_issues(self):
        diag = {
            'total_chile': 100,
            'inconsistency_store_active_sosafe_inactive': 10,
            'inconsistency_expired_but_active': 5,
            'no_price_mapped': 0,
            'duplicate_emails': 0,
            'no_address': 0,
            'no_start_date': 0,
        }
        assert calc_health_score(diag) < 100

    def test_score_zero_when_empty(self):
        assert calc_health_score({'total_chile': 0}) == 0


class TestCohortRetentionGranular:
    def test_cohort_has_monthly_columns(self):
        rows = [active_row(days=95, cohort='2025-01')]  # ~3 months
        df = pd.DataFrame(rows)
        result = calc_cohort_retention(df)
        assert not result.empty
        # Should have columns like '1m', '2m', '3m' instead of only [1,3,6,12,18,24]
        assert '2m' in result.columns
```

- [ ] **Step 2: Correr tests — deben fallar**

```bash
cd /Users/julian/sosafe/analytics && /Users/julian/Library/Python/3.9/bin/pytest tests/test_metrics.py::TestCmrrChart tests/test_metrics.py::TestRetentionByEra tests/test_metrics.py::TestHealthScore tests/test_metrics.py::TestCohortRetentionGranular -v
```
Esperado: FAILED (ImportError o AttributeError)

- [ ] **Step 3: Implementar las nuevas funciones en metrics.py**

Abrir `src/metrics.py` y agregar al final:

```python
def calc_cmrr_chart(df: pd.DataFrame) -> pd.DataFrame:
    """CMRR simplificado: MRR base + new_mrr - churned_mrr por mes.
    
    Fórmula: total_mrr[i] = mrr_base[i] + new_mrr[i] - churned_mrr[i]
    donde mrr_base[i] = total_mrr[i-1] (MRR acumulado del mes anterior).
    """
    if df.empty:
        return pd.DataFrame()
    nmrr = calc_nmrr_trend(df)
    if nmrr.empty:
        return pd.DataFrame()
    nmrr = nmrr.copy()
    # mrr_base = cumsum desplazado: el MRR total del mes anterior
    cumulative = nmrr['nmrr'].cumsum()
    nmrr['mrr_base'] = cumulative.shift(1).fillna(0).astype(int)
    nmrr['total_mrr'] = (nmrr['mrr_base'] + nmrr['new_mrr'] - nmrr['churned_mrr']).astype(int)
    return nmrr


def calc_retention_by_era(df: pd.DataFrame) -> pd.DataFrame:
    """Retención promedio por mes de antigüedad, separada por era pre/post Nov 2025."""
    if df.empty:
        return pd.DataFrame()
    df = df.copy()
    df['months_active'] = (df['days_active'] / 30).astype(int)
    max_months = min(int(df['months_active'].max()), 24) if len(df) > 0 else 0
    if max_months == 0:
        return pd.DataFrame()

    rows = []
    for era in ['pre_nov_2025', 'post_nov_2025']:
        group = df[df['churn_era'] == era]
        if len(group) == 0:
            continue
        total = len(group)
        for m in range(1, max_months + 1):
            still_active = len(group[group['months_active'] >= m])
            rows.append({
                'era': era,
                'month': m,
                'retention_pct': round(still_active / total * 100, 1),
            })
    return pd.DataFrame(rows)


def calc_health_score(diagnostics: dict) -> int:
    """Score de calidad de datos 0-100. 100 = sin inconsistencias."""
    total = diagnostics.get('total_chile', 0)
    if total == 0:
        return 0
    penalties = 0.0
    checks = [
        ('inconsistency_store_active_sosafe_inactive', 20),
        ('inconsistency_expired_but_active', 20),
        ('no_price_mapped', 15),
        ('duplicate_emails', 10),
        ('no_address', 10),
        ('no_start_date', 10),
    ]
    for key, max_penalty in checks:
        count = diagnostics.get(key, 0)
        penalties += min(max_penalty, count / total * 100)
    return max(0, round(100 - penalties))
```

- [ ] **Step 4: Modificar calc_cohort_retention para columnas mes a mes**

En `src/metrics.py`, reemplazar el bloque en `calc_cohort_retention`:

```python
        for m in [1, 3, 6, 12, 18, 24]:
```

Por:

```python
        max_m = min(int(df['months_active'].max()), 36) if len(df) > 0 else 24
        for m in range(1, max_m + 1):
```

El bloque completo de la función queda:

```python
def calc_cohort_retention(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df['months_active'] = (df['days_active'] / 30).astype(int)
    max_m = min(int(df['months_active'].max()), 36) if len(df) > 0 else 24

    table = {}
    for cohort, group in df.groupby('cohort_month'):
        total = len(group)
        if total < 1:
            continue
        row = {}
        for m in range(1, max_m + 1):
            still_active = len(group[group['months_active'] >= m])
            row[f'{m}m'] = round(still_active / total * 100, 1)
        table[cohort] = row

    if not table:
        return pd.DataFrame()
    return pd.DataFrame(table).T.sort_index()
```

- [ ] **Step 5: Correr todos los tests de metrics**

```bash
cd /Users/julian/sosafe/analytics && /Users/julian/Library/Python/3.9/bin/pytest tests/test_metrics.py -v
```
Esperado: PASSED (todos)

- [ ] **Step 6: Commit**

```bash
cd /Users/julian/sosafe/analytics && git add src/metrics.py tests/test_metrics.py && git commit -m "feat: add calc_cmrr_chart, calc_retention_by_era, calc_health_score; granular cohort columns"
```

---

## Task 3: Audiences — canceled_in_window + paywall_churned

**Files:**
- Modify: `src/audiences.py`
- Modify: `tests/test_audiences.py`

- [ ] **Step 1: Actualizar tests de audiences**

En `tests/test_audiences.py`, hacer estos cambios:

**a) Actualizar import de EXPORT_COLS y el BASE dict** para incluir `Store Status`:

```python
BASE = {
    'ID': '1', 'First name': 'Test', 'Email': 'a@b.com',
    'Phone': "'+56912345678", 'Home address': 'Santiago',
    'Description': 'Lite mensual en iOS', 'mrr_contribution': 2990,
    'days_active': 100, 'is_active': False,
    'SOSAFE Status': 'Inactive', 'Store Status': 'Active',
    'has_sosafe_camera': False, 'has_smartlab_camera': False,
    'has_tuya_camera': False,
    'Sosafe Home': '0', 'Smartlab cameras': '0',
    'Tuya External cameras': '0',
    'churn_era': 'pre_nov_2025', 'platform': 'iOS',
    'Start date Suscription': '2024-01-01T00:00:00.000Z',
    'Next Billing Date': '2027-01-01T00:00:00.000Z',
    'Price clp': 2990,
}
```

**b) Renombrar test `test_paywall_blocked` a `test_paywall_churned`** y actualizar criterio:

```python
    def test_paywall_churned(self):
        df = pd.DataFrame([row({'is_active': False, 'churn_era': 'post_nov_2025'})])
        result = build_audiences(df)
        assert len(result['paywall_churned']) == 1

    def test_paywall_churned_excludes_active(self):
        df = pd.DataFrame([row({'is_active': True, 'churn_era': 'post_nov_2025',
                                'SOSAFE Status': 'Active'})])
        result = build_audiences(df)
        assert len(result['paywall_churned']) == 0
```

**c) Agregar test `canceled_in_window`** al final de `TestAudiences`:

```python
    def test_canceled_in_window(self):
        df = pd.DataFrame([row({
            'is_active': True,
            'SOSAFE Status': 'Active',
            'Store Status': 'Canceled',
            'Next Billing Date': '2027-06-01T00:00:00.000Z',
        })])
        result = build_audiences(df)
        assert len(result['canceled_in_window']) == 1
        assert 'days_until_expiry' in result['canceled_in_window'].columns

    def test_canceled_in_window_excludes_active_store(self):
        df = pd.DataFrame([row({
            'is_active': True,
            'SOSAFE Status': 'Active',
            'Store Status': 'Active',
        })])
        result = build_audiences(df)
        assert len(result['canceled_in_window']) == 0
```

- [ ] **Step 2: Correr tests — deben fallar**

```bash
cd /Users/julian/sosafe/analytics && /Users/julian/Library/Python/3.9/bin/pytest tests/test_audiences.py -v
```
Esperado: FAILED

- [ ] **Step 3: Actualizar audiences.py**

Reemplazar el contenido completo de `src/audiences.py`:

```python
import pandas as pd
from typing import Dict

HIGH_VALUE_PLANS = {
    'Basic mensual en iOS',
    'Basic y Basic Legacy mensual Android',
    'Basic anual en iOS', 'Basic anual en Android',
    'Standard mensual en iOS', 'Standard mensual en Android',
    'Standard anual en iOS', 'Standard anual en Android',
    'Pro mensual en iOS', 'Pro mensual en Android',
    'Pro anual en iOS', 'Pro anual en Android',
    'sosafe-chubb-100-uf-ios-monthly',
    'sosafe-chubb-100-uf-android-monthly',
}

EXPORT_COLS = [
    'ID', 'First name', 'Email', 'Phone', 'Home address',
    'Description', 'days_active', 'Start date Suscription',
    'Next Billing Date', 'has_sosafe_camera', 'mrr_contribution', 'platform',
    'Store Status',
]


def build_audiences(df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    churned = df[~df['is_active']].copy()
    active = df[df['is_active']].copy()

    def export(seg: pd.DataFrame, extra_cols: list = None) -> pd.DataFrame:
        cols = [c for c in EXPORT_COLS if c in seg.columns]
        if extra_cols:
            cols += [c for c in extra_cols if c in seg.columns and c not in cols]
        return seg[cols].copy().reset_index(drop=True)

    # 1. Cancelados en Ventana: SOSAFE Active + Store Canceled
    canceled = df[
        (df['SOSAFE Status'] == 'Active') &
        (df['Store Status'] == 'Canceled')
    ].copy()
    canceled['days_until_expiry'] = (
        pd.to_datetime(canceled['Next Billing Date'], utc=True, errors='coerce') -
        pd.Timestamp.now(tz='UTC')
    ).dt.days.fillna(0).astype(int)
    canceled_in_window = export(canceled, extra_cols=['days_until_expiry'])

    # 2. Activados por Paywall Churneados: se suscribieron post-Nov 2025 y churnearon
    paywall_churned = export(churned[churned['churn_era'] == 'post_nov_2025'])

    # 3. Smartlab a migrar: tienen smartlab > 0, churnearon post-nov-2025
    smartlab_col = 'Smartlab cameras'
    def smartlab_count(sub_df):
        return sub_df[smartlab_col].astype(str).replace('', '0').astype(float).astype(int)

    smartlab = export(churned[
        (churned['churn_era'] == 'post_nov_2025') &
        (smartlab_count(churned) > 0)
    ])

    # 4. High value perdidos: plan premium, inactivos
    high_value = export(churned[churned['Description'].isin(HIGH_VALUE_PLANS)])

    # 5. Sin valor pre-2025: inactivos pre-nov-2025, NO high value
    pre2025 = export(churned[
        (churned['churn_era'] == 'pre_nov_2025') &
        (~churned['Description'].isin(HIGH_VALUE_PLANS))
    ])

    # 6. Activos en riesgo: activos sin cámara sosafe con menos de 60 días
    at_risk = export(active[
        (~active['has_sosafe_camera']) &
        (active['days_active'] < 60)
    ])

    return {
        'canceled_in_window': canceled_in_window,
        'paywall_churned': paywall_churned,
        'smartlab_migration': smartlab,
        'high_value_lost': high_value,
        'no_value_pre2025': pre2025,
        'at_risk_active': at_risk,
    }


def mrr_recovery_potential(audience: pd.DataFrame) -> int:
    if audience is None or audience.empty or 'mrr_contribution' not in audience.columns:
        return 0
    return int(audience['mrr_contribution'].sum())
```

- [ ] **Step 4: Correr tests**

```bash
cd /Users/julian/sosafe/analytics && /Users/julian/Library/Python/3.9/bin/pytest tests/test_audiences.py -v
```
Esperado: PASSED

- [ ] **Step 5: Commit**

```bash
cd /Users/julian/sosafe/analytics && git add src/audiences.py tests/test_audiences.py && git commit -m "feat: add canceled_in_window segment, rename paywall_blocked to paywall_churned with updated criteria"
```

---

## Task 4: Charts — cmrr_chart + retention_by_era_line + churn_by_plan_bar + churn_by_era_bar

**Files:**
- Modify: `src/charts.py`

No hay tests para charts (son funciones de visualización — se verifican visualmente).

- [ ] **Step 1: Agregar cmrr_chart al final de charts.py**

```python
def cmrr_chart(cmrr_df: pd.DataFrame) -> go.Figure:
    """CMRR: barras apiladas (MRR base azul + New MRR verde + Churn rojo) + línea CMRR total."""
    if cmrr_df is None or cmrr_df.empty:
        return go.Figure()
    df = cmrr_df.copy()
    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=df['month'], y=df['mrr_base'],
        name='MRR anterior', marker_color='#4F8EF7',
        hovertemplate='%{x}<br>MRR base: $%{y:,.0f}<extra></extra>',
    ))
    fig.add_trace(go.Bar(
        x=df['month'], y=df['new_mrr'],
        name='+ New MRR', marker_color='#10B97E',
        hovertemplate='%{x}<br>New MRR: $%{y:,.0f}<extra></extra>',
    ))
    fig.add_trace(go.Bar(
        x=df['month'], y=[-v for v in df['churned_mrr']],
        name='− Churn', marker_color='#EF4444',
        hovertemplate='%{x}<br>Churn: $%{customdata:,.0f}<extra></extra>',
        customdata=df['churned_mrr'],
    ))
    fig.add_trace(go.Scatter(
        x=df['month'], y=df['total_mrr'],
        name='CMRR Total', mode='lines+markers+text',
        line=dict(color='#10B97E', width=3),
        marker=dict(size=6),
        text=[f'${v:,.0f}'.replace(',', '.') for v in df['total_mrr']],
        textposition='top center',
        textfont=dict(size=9),
    ))
    fig.update_layout(
        title='CMRR — Committed Monthly Recurring Revenue (CLP)',
        barmode='relative',
        xaxis_title='Mes',
        yaxis=dict(title='CLP', tickformat=',.0f', tickprefix='$'),
        height=460,
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1),
        hovermode='x unified',
    )
    return fig
```

- [ ] **Step 2: Agregar retention_by_era_line**

```python
def retention_by_era_line(era_df: pd.DataFrame) -> go.Figure:
    """Línea de retención comparando pre vs post Nov 2025."""
    if era_df is None or era_df.empty:
        return go.Figure()
    fig = go.Figure()
    era_labels = {
        'pre_nov_2025': ('Pre-Nov 2025', '#9099B5'),
        'post_nov_2025': ('Post-Nov 2025 (paywall)', '#E8431A'),
    }
    for era, (label, color) in era_labels.items():
        subset = era_df[era_df['era'] == era].sort_values('month')
        if subset.empty:
            continue
        fig.add_trace(go.Scatter(
            x=subset['month'], y=subset['retention_pct'],
            name=label, mode='lines+markers',
            line=dict(color=color, width=2),
            marker=dict(size=5),
        ))
    fig.update_layout(
        title='Retención por era — Pre vs Post Nov 2025 (%)',
        xaxis_title='Mes de antigüedad',
        yaxis=dict(title='% Activos', range=[0, 105]),
        height=360,
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1),
    )
    return fig
```

- [ ] **Step 3: Agregar churn_by_plan_bar y churn_by_era_bar**

```python
def churn_by_plan_bar(churn_by_plan: dict) -> go.Figure:
    if not churn_by_plan:
        return go.Figure()
    items = sorted(churn_by_plan.items(), key=lambda x: x[1], reverse=True)
    plans = [i[0] for i in items]
    rates = [i[1] * 100 for i in items]
    fig = px.bar(x=rates, y=plans, orientation='h',
                 labels={'x': 'Churn Rate (%)', 'y': 'Plan'},
                 title='Churn Rate por Plan',
                 color=rates, color_continuous_scale='Reds')
    fig.update_layout(showlegend=False, height=max(300, len(plans) * 30))
    return fig


def churn_by_era_bar(churn_by_era: dict) -> go.Figure:
    if not churn_by_era:
        return go.Figure()
    label_map = {
        'pre_nov_2025': 'Pre-Nov 2025',
        'post_nov_2025': 'Post-Nov 2025',
    }
    eras = [label_map.get(k, k) for k in churn_by_era.keys()]
    rates = [v * 100 for v in churn_by_era.values()]
    fig = px.bar(x=eras, y=rates,
                 labels={'x': 'Era', 'y': 'Churn Rate (%)'},
                 title='Churn Rate por Era',
                 color=rates, color_continuous_scale='Reds')
    fig.update_layout(showlegend=False, height=300)
    return fig
```

- [ ] **Step 4: Verificar que charts.py importa correctamente**

```bash
cd /Users/julian/sosafe/analytics && python3 -c "from src.charts import cmrr_chart, retention_by_era_line, churn_by_plan_bar, churn_by_era_bar; print('OK')"
```
Esperado: `OK`

- [ ] **Step 5: Commit**

```bash
cd /Users/julian/sosafe/analytics && git add src/charts.py && git commit -m "feat: add cmrr_chart, retention_by_era_line, churn_by_plan_bar, churn_by_era_bar"
```

---

## Task 5: app.py — Actualizar compute_all + Tab 1 Diagnóstico

**Files:**
- Modify: `app.py`

- [ ] **Step 1: Actualizar imports y compute_all**

En `app.py`, actualizar el bloque de imports de metrics:

```python
from src.metrics import (
    calc_mrr, calc_churn_rate, calc_cltv,
    calc_cohort_retention, calc_platform_comparison,
    calc_camera_impact, calc_nmrr_trend, calc_diagnostics,
    calc_cmrr_chart, calc_retention_by_era, calc_health_score,
)
```

Actualizar el import de charts:

```python
from src import charts
```
(ya está así, pero asegurarse de que los nuevos charts se usen como `charts.cmrr_chart(...)`)

Actualizar `compute_all()`:

```python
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
```

Actualizar el destructuring de `compute_all`:

```python
mrr, churn, cltv, cohorts, platform_data, camera, nmrr, audiences, diagnostics, cmrr_df, era_retention = compute_all(len(df_full), period_key)
```

- [ ] **Step 2: Reemplazar Tab Diagnóstico**

Reemplazar el bloque `with tabs[0]:` completo:

```python
    with tabs[0]:
        score = calc_health_score(diagnostics)
        score_color = '#10B97E' if score >= 80 else ('#F59E0B' if score >= 60 else '#EF4444')
        score_label = 'Buena calidad' if score >= 80 else ('Calidad media' if score >= 60 else 'Requiere atención')

        # Health Score
        st.markdown(f"""
        <div style="text-align:center;padding:20px;background:#F4F6FA;border-radius:12px;margin-bottom:24px;font-family:Inter,sans-serif">
            <div style="font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:#9099B5;margin-bottom:4px">DATA QUALITY SCORE</div>
            <div style="font-size:56px;font-weight:800;color:{score_color};line-height:1">{score}</div>
            <div style="font-size:13px;color:#5C6280">/100 — {score_label}</div>
        </div>
        """, unsafe_allow_html=True)

        # 4 KPIs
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
            with cols_issues[i % 2]:
                if count > 0:
                    st.markdown(f"""
                    <div style="background:#FEF2F2;border:1px solid #FECACA;border-radius:8px;padding:12px;margin-bottom:10px;font-family:Inter,sans-serif">
                        <div style="font-weight:700;color:#EF4444;margin-bottom:2px">⚠️ {label}: {count:,}".replace(',','.')" registros</div>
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
```

**Nota:** en el HTML del bloque de inconsistencias hay un error en el f-string (`.replace(',','.')`). El código correcto para el count en HTML es:

```python
f"⚠️ {label}: {str(count).replace(',', '.')} registros"
```

Usar esta versión simple para evitar problemas con f-strings anidados:

```python
count_str = f"{count:,}".replace(',', '.')
# y en el HTML: {count_str}
```

- [ ] **Step 3: Verificar que el app arranca sin errores**

```bash
cd /Users/julian/sosafe/analytics && python3 -c "import ast, sys; ast.parse(open('app.py').read()); print('syntax OK')"
```
Esperado: `syntax OK`

- [ ] **Step 4: Commit**

```bash
cd /Users/julian/sosafe/analytics && git add app.py && git commit -m "feat: update compute_all, redesign Tab 1 Diagnóstico with health score"
```

---

## Task 6: app.py — Tab 2 Resumen (CMRR + insights)

**Files:**
- Modify: `app.py`

- [ ] **Step 1: Reemplazar el bloque with tabs[1]:**

```python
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

        st.markdown(f"""
        <div style="background:#F0FDF4;border:1px solid #BBF7D0;border-radius:10px;padding:16px;font-family:Inter,sans-serif">
            <div style="font-size:11px;font-weight:700;color:#10B97E;margin-bottom:8px">💡 3 INSIGHTS CLAVE</div>
            <div style="font-size:13px;color:#1A1D2E;line-height:1.8">
                • Usuarios con cámara Sosafe tienen <b>{cam_diff_pct}% menos churn</b> que sin cámara<br>
                • iOS genera el <b>{ios_pct}% del MRR</b> total<br>
                • <b>{canceled_n} usuarios cancelaron</b> pero siguen activos — representan <b>{clp(canceled_mrr)}/mes</b> en riesgo inmediato
            </div>
        </div>
        """, unsafe_allow_html=True)
```

- [ ] **Step 2: Verificar sintaxis**

```bash
cd /Users/julian/sosafe/analytics && python3 -c "import ast; ast.parse(open('app.py').read()); print('OK')"
```

- [ ] **Step 3: Commit**

```bash
cd /Users/julian/sosafe/analytics && git add app.py && git commit -m "feat: Tab 2 Resumen with CMRR chart and insights"
```

---

## Task 7: app.py — Tab 3 MRR

**Files:**
- Modify: `app.py`

- [ ] **Step 1: Reemplazar bloque with tabs[2]:**

```python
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
            st.plotly_chart(charts.mrr_by_plan_bar(mrr['by_plan']), use_container_width=True)
        with col_donut:
            import plotly.graph_objects as go as _go
            by_plat = mrr.get('by_platform', {})
            if by_plat:
                donut = _go.Figure(_go.Pie(
                    labels=list(by_plat.keys()),
                    values=list(by_plat.values()),
                    hole=0.55,
                    marker_colors=['#4F8EF7', '#10B97E'],
                ))
                donut.update_layout(title='MRR por Plataforma', height=340,
                                    legend=dict(orientation='h', y=-0.1))
                st.plotly_chart(donut, use_container_width=True)

        st.markdown('### Detalle por plan')
        plan_rows = []
        activos_por_plan = df[df['is_active']].groupby('Description').agg(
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

        csv_mrr = df[df['is_active']].to_csv(index=False).encode('utf-8')
        st.download_button('⬇️ Descargar tabla MRR CSV', csv_mrr, 'sosafe_mrr_planes.csv', 'text/csv')

        ai_box(format_mrr_prompt, mrr)
```

**Nota:** el import `import plotly.graph_objects as go as _go` es incorrecto — usar un alias:

```python
import plotly.graph_objects as _go
```

O mejor, como `plotly.graph_objects` ya está importado en charts.py y no en app.py, agregar al inicio del archivo:

```python
import plotly.graph_objects as go
```

Y usar `go.Figure(go.Pie(...))` directamente.

- [ ] **Step 2: Verificar sintaxis**

```bash
cd /Users/julian/sosafe/analytics && python3 -c "import ast; ast.parse(open('app.py').read()); print('OK')"
```

- [ ] **Step 3: Commit**

```bash
cd /Users/julian/sosafe/analytics && git add app.py && git commit -m "feat: Tab 3 MRR with 4 KPIs, donut chart, full plan table with download"
```

---

## Task 8: app.py — Tab 4 MoM

**Files:**
- Modify: `app.py`

- [ ] **Step 1: Reemplazar bloque with tabs[3]:**

```python
    with tabs[3]:
        st.markdown('## 📈 Crecimiento MoM — Month over Month (CLP)')

        if not nmrr.empty and len(nmrr) >= 1:
            last = nmrr.iloc[-1]
            best_row = nmrr.loc[nmrr['nmrr'].idxmax()]
            churn_last = int(last['churned_mrr'])

            c1, c2, c3, c4 = st.columns(4)
            c1.metric('MRR último mes', clp(last['total_mrr'] if 'total_mrr' in nmrr.columns else last['new_mrr']),
                      delta=last['month'])
            nmrr_val = int(last['nmrr'])
            c2.metric('NMRR neto', clp(nmrr_val),
                      delta='positivo' if nmrr_val >= 0 else 'negativo',
                      delta_color='normal' if nmrr_val >= 0 else 'inverse')
            c3.metric('Churn del mes', clp(churn_last))
            c4.metric('Mejor mes histórico', best_row['month'],
                      delta=clp(best_row['nmrr']))

            # Indicador aceleración
            if len(nmrr) >= 3:
                last3 = nmrr.tail(3)['nmrr'].tolist()
                if last3[2] > last3[1] > last3[0]:
                    st.success('📈 Tu crecimiento lleva 3 meses consecutivos acelerando.')
                elif last3[2] < last3[1] < last3[0]:
                    st.warning('📉 Tu crecimiento lleva 3 meses consecutivos desacelerando — revisa retención.')
                elif last3[2] > last3[1]:
                    st.info('↗️ El último mes recuperó crecimiento respecto al anterior.')
                else:
                    st.info('↘️ El crecimiento del último mes bajó respecto al anterior.')

        st.plotly_chart(charts.mom_growth_chart(nmrr), use_container_width=True)

        if not nmrr.empty and len(nmrr) >= 2:
            st.markdown('### Tabla detalle MoM')
            display_nmrr = nmrr.copy()
            display_nmrr['growth_pct'] = display_nmrr['nmrr'].pct_change() * 100
            display_nmrr['mrr_acumulado'] = display_nmrr['nmrr'].cumsum()
            display_nmrr['new_mrr'] = display_nmrr['new_mrr'].apply(clp)
            display_nmrr['churned_mrr'] = display_nmrr['churned_mrr'].apply(clp)
            display_nmrr['nmrr'] = display_nmrr['nmrr'].apply(clp)
            display_nmrr['mrr_acumulado'] = display_nmrr['mrr_acumulado'].apply(clp)
            display_nmrr['growth_pct'] = display_nmrr['growth_pct'].apply(
                lambda x: f"{x:+.1f}%" if pd.notna(x) else '-'
            )
            display_cols = ['month', 'new_mrr', 'churned_mrr', 'nmrr', 'growth_pct', 'mrr_acumulado']
            display_nmrr = display_nmrr[[c for c in display_cols if c in display_nmrr.columns]]
            display_nmrr.columns = ['Mes', 'MRR Nuevo', 'MRR Churneado', 'NMRR Neto', '% Growth', 'MRR Acumulado'][:len(display_nmrr.columns)]
            st.dataframe(display_nmrr, use_container_width=True, hide_index=True)
```

- [ ] **Step 2: Verificar sintaxis + commit**

```bash
cd /Users/julian/sosafe/analytics && python3 -c "import ast; ast.parse(open('app.py').read()); print('OK')" && git add app.py && git commit -m "feat: Tab 4 MoM with 4 KPIs and acceleration indicator"
```

---

## Task 9: app.py — Tab 5 Churn

**Files:**
- Modify: `app.py`

- [ ] **Step 1: Reemplazar bloque with tabs[4]:**

```python
    with tabs[4]:
        st.markdown('## 📉 Churn')

        churn_post = churn.get('by_era', {}).get('post_nov_2025', 0)
        churn_pre = churn.get('by_era', {}).get('pre_nov_2025', 0)
        # MRR perdido acumulado (histórico): suma mrr de todos los churneados
        churned_df = df_full[~df_full['is_active']]
        mrr_perdido = int(churned_df['mrr_contribution'].sum())

        c1, c2, c3, c4 = st.columns(4)
        c1.metric('Churn Rate Global', pct(churn['overall']))
        c2.metric('Churn Pre-Nov 2025', pct(churn_pre))
        c3.metric('Churn Post-Nov 2025', pct(churn_post))
        c4.metric('MRR Perdido Histórico', clp(mrr_perdido))

        col1, col2, col3 = st.columns(3)
        with col1:
            st.plotly_chart(charts.churn_by_platform_bar(churn['by_platform']), use_container_width=True)
        with col2:
            st.plotly_chart(charts.churn_by_plan_bar(churn['by_plan']), use_container_width=True)
        with col3:
            st.plotly_chart(charts.churn_by_era_bar(churn.get('by_era', {})), use_container_width=True)

        st.markdown("""
        <div style="background:#FEF2F2;border:1px solid #FECACA;border-radius:10px;padding:16px;font-family:Inter,sans-serif;margin:16px 0">
            <b style="color:#EF4444">¿Por qué el churn global se ve tan alto?</b><br>
            <span style="font-size:13px;color:#1A1D2E">
            El grueso de los churneados se fueron <i>antes de noviembre 2025</i>, cuando Sosafe no tenía paywall 
            ni el producto completo. Ese churn histórico no es recuperable con campañas de reactivación normales. 
            El churn real post-producto (post-Nov 2025) es significativamente menor y más manejable.
            </span>
        </div>
        """, unsafe_allow_html=True)

        st.markdown('### 🎯 Churneados últimos 90 días — Lista para win-back')
        cutoff_90 = (pd.Timestamp.now(tz='UTC') - pd.Timedelta(days=90)).strftime('%Y-%m-%d')
        recent_churn = df_full[
            (~df_full['is_active']) &
            (pd.to_datetime(df_full['Next Billing Date'], utc=True, errors='coerce') >= pd.Timestamp(cutoff_90, tz='UTC'))
        ][['Email', 'First name', 'Description', 'mrr_contribution', 'has_sosafe_camera', 'Next Billing Date', 'platform']].copy()
        recent_churn.columns = ['Email', 'Nombre', 'Plan', 'MRR (CLP)', 'Tiene cámara', 'Fecha churn', 'Plataforma']
        st.dataframe(recent_churn, use_container_width=True, hide_index=True, height=300)
        st.download_button(
            '⬇️ Descargar lista win-back CSV',
            recent_churn.to_csv(index=False).encode('utf-8'),
            'sosafe_winback_90dias.csv', 'text/csv'
        )

        ai_box(format_churn_prompt, churn)
```

- [ ] **Step 2: Verificar sintaxis + commit**

```bash
cd /Users/julian/sosafe/analytics && python3 -c "import ast; ast.parse(open('app.py').read()); print('OK')" && git add app.py && git commit -m "feat: Tab 5 Churn with era KPIs, 3 charts, explanatory block, 90-day winback table"
```

---

## Task 10: app.py — Tab 6 Cohortes

**Files:**
- Modify: `app.py`

- [ ] **Step 1: Reemplazar bloque with tabs[5]:**

```python
    with tabs[5]:
        st.markdown('## 📅 Análisis de Cohortes')

        if not cohorts.empty:
            # KPIs retención promedio
            avg_1m = cohorts['1m'].mean() if '1m' in cohorts.columns else 0
            avg_3m = cohorts['3m'].mean() if '3m' in cohorts.columns else 0
            avg_6m = cohorts['6m'].mean() if '6m' in cohorts.columns else 0
            c1, c2, c3 = st.columns(3)
            c1.metric('Retención 1 mes (prom.)', f"{avg_1m:.1f}%")
            c2.metric('Retención 3 meses (prom.)', f"{avg_3m:.1f}%")
            c3.metric('Retención 6 meses (prom.)', f"{avg_6m:.1f}%")

            # Heatmap granular con scroll horizontal
            st.markdown('### Retención mes a mes por cohorte (%)')
            st.markdown('*Scroll horizontal para ver todos los meses.*')
            st.plotly_chart(charts.cohort_heatmap(cohorts), use_container_width=True)

            # Mejor y peor cohorte a 3 meses
            if '3m' in cohorts.columns:
                best_cohort = cohorts['3m'].idxmax()
                worst_cohort = cohorts['3m'].idxmin()
                st.markdown(f"""
                <div style="background:#F4F6FA;border-radius:8px;padding:12px;font-family:Inter,sans-serif;margin-top:8px">
                    <span style="color:#10B97E;font-weight:700">✦ Mejor cohorte a 3m:</span> {best_cohort} — {cohorts.loc[best_cohort,'3m']:.1f}% retención<br>
                    <span style="color:#EF4444;font-weight:700">✦ Peor cohorte a 3m:</span> {worst_cohort} — {cohorts.loc[worst_cohort,'3m']:.1f}% retención
                </div>
                """, unsafe_allow_html=True)

            # Línea comparativa pre/post Nov 2025
            if not era_retention.empty:
                st.markdown('### Retención pre vs post Nov 2025')
                st.plotly_chart(charts.retention_by_era_line(era_retention), use_container_width=True)
        else:
            st.info('No hay suficientes datos para generar el análisis de cohortes.')
```

- [ ] **Step 2: Verificar sintaxis + commit**

```bash
cd /Users/julian/sosafe/analytics && python3 -c "import ast; ast.parse(open('app.py').read()); print('OK')" && git add app.py && git commit -m "feat: Tab 6 Cohortes with granular heatmap, era comparison line"
```

---

## Task 11: app.py — Tabs 7 + 8 CLTV y Plataformas (solo estilo)

**Files:**
- Modify: `app.py`

- [ ] **Step 1: Actualizar Tab CLTV (tabs[6]) — agregar métricas de cámara faltantes**

```python
    with tabs[6]:
        st.markdown('## 💎 CLTV — Customer Lifetime Value (CLP)')

        cam_cltv = cltv.get('by_camera', {})
        cltv_cam = cam_cltv.get(True, {}).get('avg_pesos', 0)
        cltv_no_cam = cam_cltv.get(False, {}).get('avg_pesos', 0)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric('CLTV Promedio', clp(cltv['avg_clv_pesos']))
        c2.metric('Días activo promedio', f"{cltv['avg_days_active']:.0f} días")
        c3.metric('CLTV con cámara Sosafe', clp(cltv_cam))
        c4.metric('CLTV sin cámara', clp(cltv_no_cam))

        st.plotly_chart(charts.cltv_by_plan_bar(cltv['by_plan']), use_container_width=True)
        ai_box(format_cltv_prompt, cltv)
```

- [ ] **Step 2: Actualizar Tab Plataformas (tabs[7]) — solo KPI cards mejoradas**

```python
    with tabs[7]:
        st.markdown('## 📱 iOS vs Android')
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
```

- [ ] **Step 3: Verificar sintaxis + commit**

```bash
cd /Users/julian/sosafe/analytics && python3 -c "import ast; ast.parse(open('app.py').read()); print('OK')" && git add app.py && git commit -m "feat: Tabs 7-8 CLTV + Plataformas with full KPI cards"
```

---

## Task 12: app.py — Tab 9 Cámaras

**Files:**
- Modify: `app.py`

- [ ] **Step 1: Reemplazar bloque with tabs[8]:**

```python
    with tabs[8]:
        st.markdown('## 📷 Cámaras — Impacto en Retención')

        # ── SECCIÓN 1: SOSAFE HOME ──
        st.markdown('### Sosafe Home')
        cam_with = camera.get('with_camera', {})
        cam_without = camera.get('without_camera', {})
        churn_diff = round((cam_without.get('churn_rate', 0) - cam_with.get('churn_rate', 0)) * 100, 1)
        days_diff = round(cam_with.get('avg_days_active', 0) - cam_without.get('avg_days_active', 0), 0)

        if churn_diff > 0:
            st.markdown(f"""
            <div style="background:#F0FDF4;border:1px solid #BBF7D0;border-radius:10px;padding:14px;margin-bottom:16px;font-family:Inter,sans-serif;text-align:center">
                <b style="color:#10B97E">📷 La cámara Sosafe hace la diferencia</b><br>
                <span style="font-size:13px;color:#1A1D2E">Con cámara: <b>{churn_diff}% menos churn</b> · <b>{int(days_diff)} días más activos en promedio</b></span>
            </div>
            """, unsafe_allow_html=True)

        col1, col2 = st.columns(2)
        for i, (key, label) in enumerate([('with_camera', '📷 Con cámara Sosafe'), ('without_camera', '❌ Sin cámara')]):
            data = camera.get(key, {})
            with [col1, col2][i]:
                st.markdown(f'#### {label}')
                st.metric('Usuarios', f"{data.get('total_users', 0):,}".replace(',', '.'))
                st.metric('Churn rate', pct(data.get('churn_rate', 0)))
                st.metric('Días activo promedio', f"{data.get('avg_days_active', 0):.0f}")
                st.metric('MRR', clp(data.get('mrr', 0)))

        st.plotly_chart(charts.camera_impact_bar(camera), use_container_width=True)
        ai_box(format_camera_prompt, camera)

        st.markdown('---')

        # ── SECCIÓN 2: HISTORIA SMARTLAB ──
        st.markdown('### 📼 Historia Smartlab — Predicción para Tuya')
        smartlab_users = df_full[df_full.get('has_smartlab_camera', pd.Series(False, index=df_full.index)) == True] if 'has_smartlab_camera' in df_full.columns else pd.DataFrame()

        if not smartlab_users.empty:
            sl_total = len(smartlab_users)
            sl_churned = len(smartlab_users[~smartlab_users['is_active']])
            sl_churn_rate = sl_churned / sl_total if sl_total > 0 else 0
            sl_avg_days = smartlab_users['days_active'].mean()

            c1, c2, c3 = st.columns(3)
            c1.metric('Usuarios Smartlab', f"{sl_total:,}".replace(',', '.'))
            c2.metric('Churn Smartlab', pct(sl_churn_rate))
            c3.metric('Días activo prom. Smartlab', f"{sl_avg_days:.0f}")

            st.markdown(f"""
            <div style="background:#F4F6FA;border-radius:8px;padding:12px;font-family:Inter,sans-serif;font-size:13px;color:#1A1D2E;line-height:1.7;margin-top:8px">
                <b>¿Qué predice esto para Tuya?</b><br>
                Los usuarios con cámara Smartlab tuvieron {pct(sl_churn_rate)} de churn vs {pct(camera.get('without_camera',{{}}).get('churn_rate',0))} sin cámara.
                Esto sugiere que cualquier cámara integrada al producto mejora la retención. 
                Con Tuya esperamos un comportamiento similar o mejor dado que la integración es más fluida.
            </div>
            """, unsafe_allow_html=True)
        else:
            st.info('No se encontraron usuarios con cámara Smartlab en los datos.')

        st.markdown('---')

        # ── SECCIÓN 3: OPORTUNIDAD UPSELL ──
        st.markdown('### 🎯 Oportunidad — Activos sin cámara')
        no_cam_active = df_full[
            df_full['is_active'] &
            (~df_full['has_sosafe_camera'])
        ][['Email', 'First name', 'Description', 'mrr_contribution', 'platform', 'days_active']].copy()
        no_cam_active.columns = ['Email', 'Nombre', 'Plan', 'MRR actual', 'Plataforma', 'Días activo']

        st.metric('Activos sin cámara Sosafe Home', f"{len(no_cam_active):,}".replace(',', '.'),
                  help='Usuarios activos que aún no tienen cámara — oportunidad de upsell.')
        st.dataframe(no_cam_active, use_container_width=True, hide_index=True, height=250)
        st.download_button('⬇️ Descargar activos sin cámara CSV',
                           no_cam_active.to_csv(index=False).encode('utf-8'),
                           'sosafe_upsell_sin_camara.csv', 'text/csv')

        # CSV churneados con cámara Tuya
        if 'has_tuya_camera' in df_full.columns:
            tuya_churned = df_full[
                (~df_full['is_active']) &
                (df_full['has_tuya_camera'])
            ][['Email', 'First name', 'Description', 'mrr_contribution', 'platform', 'Next Billing Date']].copy()
            tuya_churned.columns = ['Email', 'Nombre', 'Plan', 'MRR perdido', 'Plataforma', 'Fecha churn']
            if not tuya_churned.empty:
                st.markdown(f'**Churneados con cámara Tuya: {len(tuya_churned)} usuarios** — lista para win-back específico.')
                st.download_button('⬇️ Descargar churneados Tuya CSV',
                                   tuya_churned.to_csv(index=False).encode('utf-8'),
                                   'sosafe_winback_tuya.csv', 'text/csv')
```

**Nota importante:** el f-string de la sección Smartlab tiene `{{}}` que deben ser llaves literales. Usar variables en vez de f-string anidado:

```python
churn_no_cam_pct = pct(camera.get('without_camera', {}).get('churn_rate', 0))
# y en el markdown: {churn_no_cam_pct}
```

- [ ] **Step 2: Verificar sintaxis + commit**

```bash
cd /Users/julian/sosafe/analytics && python3 -c "import ast; ast.parse(open('app.py').read()); print('OK')" && git add app.py && git commit -m "feat: Tab 9 Cámaras with Sosafe Home, Smartlab history, upsell and Tuya winback"
```

---

## Task 13: app.py — Tab 10 Audiencias (tarjetas + ZIP)

**Files:**
- Modify: `app.py`

- [ ] **Step 1: Agregar import zipfile al inicio de app.py**

Al inicio del archivo junto a los otros imports:

```python
import zipfile
import io as _io
```

- [ ] **Step 2: Reemplazar bloque with tabs[9]:**

```python
    with tabs[9]:
        st.markdown('## 🎯 Audiencias Accionables')

        seg_config = [
            ('canceled_in_window',  '🚨 Cancelados en Ventana',
             'SOSAFE activo pero Store cancelado — siguen activos hasta su próxima fecha de facturación.',
             '#EF4444'),
            ('paywall_churned',     '📅 Activados por Paywall Churneados',
             'Se suscribieron desde Nov 2025 y luego churnearon. Ya conocen el producto real.',
             '#F59E0B'),
            ('smartlab_migration',  '📷 Smartlab a Migrar',
             'Tenían cámara deprecated. Ya saben el valor — solo necesitan la nueva.',
             '#4F8EF7'),
            ('high_value_lost',     '⭐ High Value Perdidos',
             'Planes Basic/Standard/Pro/Chubb. Pocos pero muy valiosos de recuperar.',
             '#10B97E'),
            ('no_value_pre2025',    '💀 Sin Valor Pre-2025',
             'Nunca vivieron el producto bueno. Necesitan reintroducción total.',
             '#9099B5'),
            ('at_risk_active',      '🎯 Activos en Riesgo',
             'Activos con <60 días y sin cámara Sosafe Home. Prevenir churn antes que ocurra.',
             '#E8431A'),
        ]

        # Banner oportunidad total
        total_mrr_pot = sum(mrr_recovery_potential(audiences.get(k, pd.DataFrame())) for k, *_ in seg_config)
        total_personas = sum(len(audiences.get(k, pd.DataFrame())) for k, *_ in seg_config)
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,#E8431A15,#F59E0B15);border:1px solid #E8431A40;border-radius:12px;padding:20px;margin-bottom:24px;font-family:Inter,sans-serif;text-align:center">
            <div style="font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:#E8431A;font-weight:700">MRR POTENCIAL RECUPERABLE</div>
            <div style="font-size:40px;font-weight:800;color:#1A1D2E;line-height:1.1">{clp(total_mrr_pot)}<span style="font-size:16px;font-weight:400;color:#5C6280">/mes</span></div>
            <div style="font-size:13px;color:#5C6280;margin-top:4px">{total_personas:,} personas en segmentos activos".replace(',','.')"</div>
        </div>
        """, unsafe_allow_html=True)

        # Tarjetas + expanders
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
                        st.caption('Ordenado por urgencia (menos días restantes primero).')
                        seg = seg.sort_values('days_until_expiry')
                    st.dataframe(seg, use_container_width=True, height=280)
                    st.download_button(
                        label=f'⬇️ Descargar {label} CSV',
                        data=seg.to_csv(index=False).encode('utf-8'),
                        file_name=f'sosafe_{key}.csv',
                        mime='text/csv',
                        key=f'dl_{key}',
                    )
                else:
                    st.info('No hay usuarios en este segmento.')

        st.markdown('---')

        # Botón descargar todos como ZIP
        zip_buf = _io.BytesIO()
        with zipfile.ZipFile(zip_buf, 'w', zipfile.ZIP_DEFLATED) as zf:
            for key, label, *_ in seg_config:
                seg = audiences.get(key, pd.DataFrame())
                if not seg.empty:
                    zf.writestr(f'sosafe_{key}.csv', seg.to_csv(index=False))
        zip_buf.seek(0)
        st.download_button(
            '⬇️ Descargar todos los segmentos (ZIP)',
            zip_buf,
            'sosafe_audiencias_completo.zip',
            'application/zip',
        )

        ai_box(format_audiences_prompt, audiences, mrr_recovery_potential)
```

**Nota:** hay un error en el f-string del banner — el `.replace(',','.')` no funciona dentro de un f-string de HTML. Usar variable:

```python
total_personas_str = f"{total_personas:,}".replace(',', '.')
# y en el HTML: {total_personas_str}
```

- [ ] **Step 2: Verificar sintaxis**

```bash
cd /Users/julian/sosafe/analytics && python3 -c "import ast; ast.parse(open('app.py').read()); print('OK')"
```

- [ ] **Step 3: Correr todos los tests**

```bash
cd /Users/julian/sosafe/analytics && /Users/julian/Library/Python/3.9/bin/pytest tests/ -v
```
Esperado: PASSED (todos)

- [ ] **Step 4: Commit final**

```bash
cd /Users/julian/sosafe/analytics && git add app.py && git commit -m "feat: Tab 10 Audiencias with 6 segments, opportunity banner, ZIP download"
```

---

## Task 14: Smoke test — levantar Streamlit y verificar visualmente

- [ ] **Step 1: Levantar Streamlit**

```bash
pkill -f "streamlit run" 2>/dev/null; sleep 1
cd /Users/julian/sosafe/analytics && /Users/julian/Library/Python/3.9/bin/streamlit run app.py --server.port 8502 &
sleep 4 && curl -s -o /dev/null -w "%{http_code}" http://localhost:8502
```
Esperado: `200`

- [ ] **Step 2: Verificar que el app importa sin errores**

```bash
cd /Users/julian/sosafe/analytics && python3 -c "
import sys
sys.argv = ['streamlit']
from src.cleaner import clean_data
from src.metrics import calc_cmrr_chart, calc_retention_by_era, calc_health_score
from src.audiences import build_audiences
from src.charts import cmrr_chart, retention_by_era_line, churn_by_plan_bar, churn_by_era_bar
print('All imports OK')
"
```
Esperado: `All imports OK`

- [ ] **Step 3: Cargar CSV en el browser y verificar los 10 tabs**

Abrir `http://localhost:8502`, subir el CSV, y confirmar que cada tab carga sin error visible.
