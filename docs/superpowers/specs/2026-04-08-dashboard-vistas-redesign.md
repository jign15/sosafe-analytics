# Sosafe Analytics Dashboard — Rediseño de vistas

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Rediseñar las 10 vistas del dashboard Sosafe Analytics mejorando cada tab con más datos, mejor estructura visual y nuevas funcionalidades accionables.

**Architecture:** Cambios en `app.py` (lógica de tabs), `src/metrics.py` (nuevas métricas), `src/audiences.py` (nuevo segmento), `src/charts.py` (nuevos gráficos), `src/cleaner.py` (campos Smartlab/Tuya).

**Tech Stack:** Python 3.9, Streamlit, Pandas, Plotly, estilos en `src/styles.py`

---

## Resumen de decisiones por tab

### Tab 1 — 🔍 Diagnóstico → Opción A

**Data Health Score** prominente (0–100) calculado desde inconsistencias.
- **Score**: 100 − penalizaciones por cada tipo de inconsistencia (pesos a definir en implementación)
- **4 KPI cards**: Total CSV, Usuarios Chile (+56), Excluidos, Activos hoy
- **Inconsistencias**: tarjetas de color (rojo = problema, verde = ok) en lugar de `st.warning`/`st.success` de texto plano
- **Conteos** de Status, Store, Plataforma y Planes: mantener como están (texto)

---

### Tab 2 — 📋 Resumen Ejecutivo → Opción A modificada

**Fila 1 — Salud del negocio** (4 KPI cards):
- MRR Total
- Usuarios Activos
- Churn Global
- CLTV Promedio

**Fila 2 — Oportunidad** (3 KPI cards — sin Paywall Bloqueados):
- Total en Base
- Churneados
- Activos en Riesgo (con tooltip/caption explicando criterios: activos + sin cámara Sosafe Home + <60 días activos)

**Gráfico principal — CMRR simplificado** (reemplaza el NMRR actual):
- Fórmula: `MRR mes = MRR mes anterior + New MRR del mes − Churn del mes`
- Barra apilada por mes: 🔵 MRR base (mes anterior) + 🟢 New MRR + 🔴 Churn (hacia abajo)
- Línea verde encima conectando el tope de cada barra = MRR total del mes
- Calculado desde `nmrr_df` existente, agregando acumulado mes a mes

**Bloque de 3 insights automáticos** (reglas fijas, sin IA):
- Insight 1: plataforma con menor churn
- Insight 2: % MRR generado por usuarios con cámara
- Insight 3: MRR potencial recuperable del segmento "Cancelados en Ventana"

---

### Tab 3 — 💰 MRR → Opción C

**4 KPI cards**:
- MRR Total
- MRR iOS (con % del total)
- MRR Android (con % del total)
- MRR con Cámara Sosafe Home (con % del total)

**2 gráficos lado a lado**:
- Barras horizontales por plan (ya existe, mejorar estilo)
- Donut/pie iOS vs Android

**Tabla completa de planes** al final:
- Columnas: Plan, MRR, Suscriptores activos, Precio unitario, % del total
- Botón descarga CSV

---

### Tab 4 — 📈 MoM Growth → Opción C modificada

**4 KPI cards arriba**:
- MRR último mes
- NMRR neto último mes (+ o −, con color)
- Churn del último mes ($ perdidos)
- Mejor mes histórico (mes + valor)

**Gráfico**: mantener el gráfico de barras overlay actual (MRR nuevo + churneado + NMRR neto + línea acumulado)

**Indicador de aceleración/desaceleración**:
- Compara los últimos 3 meses de NMRR
- Mensaje contextual automático: "Tu crecimiento se aceleró / desaceleró X meses consecutivos"

**Tabla de detalle** mes a mes (ya existe, mejorar formato)

---

### Tab 5 — 📉 Churn → Opción C

**4 KPI cards**:
- Churn Rate Global
- Churn Pre-Nov 2025
- Churn Post-Nov 2025 (paywall activo)
- MRR Total Perdido (histórico acumulado en CLP)

**3 gráficos de barras** lado a lado:
- Churn por plataforma (ya existe)
- Churn por plan (nuevo)
- Churn por era pre/post Nov 2025 (nuevo)

**Bloque explicativo** (texto fijo):
- "¿Por qué el churn global se ve tan alto?" — contextualiza la diferencia entre pre y post Nov 2025

**Tabla win-back** al final:
- Usuarios churneados en los últimos 90 días
- Columnas: Email, Plan, MRR que representaba, tenía cámara (Sí/No), fecha de churn
- Botón descarga CSV para campañas de reactivación

---

### Tab 6 — 📅 Cohortes → Opción C modificada

**3 KPI cards**:
- Retención promedio 1 mes
- Retención promedio 3 meses
- Retención promedio 6 meses

**Heatmap granular mes a mes**:
- Columnas: M1, M2, M3, M4... hasta el máximo disponible en los datos
- Scroll horizontal habilitado (no truncar columnas a 1m/3m/6m/12m como hoy)
- Cambio en `calc_cohort_retention()`: iterar sobre `range(1, max_months+1)` en lugar de `[1, 3, 6, 12, 18, 24]`

**Gráfico de líneas** comparativo pre/post Nov 2025:
- Dos curvas: retención promedio cohortes pre-Nov 2025 vs post-Nov 2025
- Muestra el impacto del pivot de producto visualmente

**Bloque de insights**:
- Mejor cohorte (nombre + retención a 3m)
- Peor cohorte (nombre + retención a 3m)

---

### Tab 7 — 💎 CLTV → Opción C (solo estilo)

- Reemplazar `st.metric` por KPI cards estilizadas
- Agregar las 2 métricas de cámara que ya están en el código (`cam_cltv`)
- Mantener gráfico de barras por plan
- Sin nueva lógica

---

### Tab 8 — 📱 Plataformas → Opción B (solo estilo)

- Reemplazar `st.metric` por KPI cards estilizadas
- Mantener estructura de columnas y gráfico actual
- Sin nueva lógica

---

### Tab 9 — 📷 Cámaras → Opción C + extensiones

**Sección 1 — Sosafe Home (análisis actual)**:
- Banner de impacto destacado: diferencia de churn y días activo con/sin cámara
- Dos tarjetas grandes (con cámara / sin cámara): usuarios, churn, días activo, MRR
- Gráfico comparativo existente

**Sección 2 — Historia Smartlab (análisis histórico)**:
- KPIs de usuarios que tenían Smartlab: churn, días activo, CLTV
- Línea de retención: Smartlab vs sin cámara (comparación histórica)
- Bloque de predicción: "Qué predice esto para la adopción de Tuya"
- Requiere campo `has_smartlab_camera` en cleaner (ya existe como `Smartlab cameras`)

**Sección 3 — Oportunidad**:
- Lista de activos sin ninguna cámara (upsell)
- Botón descarga CSV activos sin cámara
- Botón descarga CSV: churneados que tienen cámara Tuya (para win-back Tuya)
  - Criterio: `Tuya External cameras` no vacío/nulo + `is_active = False`

---

### Tab 10 — 🎯 Audiencias → Opción C

**Banner de oportunidad total** arriba:
- MRR potencial total recuperable (suma de todos los segmentos)
- N personas totales en campañas

**6 segmentos como tarjetas** (siempre visibles, se expanden para tabla + descarga):

| # | Nombre | Criterio |
|---|--------|----------|
| 1 | 🚨 Cancelados en Ventana | `SOSAFE Status = Active` + `Store Status = Canceled` — mostrar días hasta `Next Billing Date` |
| 2 | 📅 Activados por Paywall Churneados | Suscripción desde Nov 2025 + churneados (`is_active = False`) |
| 3 | 📷 Smartlab a Migrar | Con cámara deprecated + churneados |
| 4 | ⭐ High Value Perdidos | Planes Basic/Standard/Pro + churneados |
| 5 | 💀 Sin Valor Pre-2025 | Suscripción antes de Nov 2025 + churneados |
| 6 | 🎯 Activos en Riesgo | Activos + sin cámara Sosafe Home + <60 días activos |

**Nuevo segmento "Cancelados en Ventana"** en `audiences.py`:
```python
canceled_in_window = df[
    (df['SOSAFE Status'] == 'Active') &
    (df['Store Status'] == 'Canceled')
].copy()
# Agregar columna: días hasta Next Billing Date
canceled_in_window['days_until_expiry'] = (
    pd.to_datetime(canceled_in_window['Next Billing Date'], utc=True) -
    pd.Timestamp.now(tz='UTC')
).dt.days
```

**Botón "Descargar todos (ZIP)"**:
- Genera un ZIP con los 6 CSVs en un clic
- Usar `zipfile` de Python stdlib

---

## Cambios en métricas y lógica

### `src/metrics.py`

**`calc_cmrr_chart(df)`** — nuevo:
```python
def calc_cmrr_chart(df: pd.DataFrame) -> pd.DataFrame:
    """CMRR simplificado: MRR base + new_mrr - churn por mes."""
    # Reutiliza nmrr_trend, agrega mrr_base (cumsum desplazado)
    nmrr = calc_nmrr_trend(df)
    nmrr['mrr_base'] = nmrr['nmrr'].cumsum().shift(1).fillna(0).astype(int)
    nmrr['total_mrr'] = nmrr['mrr_base'] + nmrr['new_mrr'] - nmrr['churned_mrr']
    return nmrr
```

**`calc_cohort_retention(df)`** — modificar:
- Cambiar `for m in [1, 3, 6, 12, 18, 24]:` por `for m in range(1, max_months + 1):`
- `max_months = int(df['months_active'].max())` o cap a 36

**`calc_retention_by_era(df)`** — nuevo:
```python
def calc_retention_by_era(df: pd.DataFrame) -> pd.DataFrame:
    """Retención promedio pre/post Nov 2025 por mes de antigüedad."""
    # Dos grupos: pre_nov_2025, post_nov_2025
    # Para cada grupo, calcular % activo a cada mes de antigüedad
```

### `src/audiences.py`

- Agregar segmento `canceled_in_window` (criterio arriba)
- Renombrar `paywall_blocked` → `paywall_churned` con criterio actualizado:
  - Antes: llegaron al paywall y no pagaron
  - Ahora: se suscribieron desde Nov 2025 + churneados (`is_active = False`)
- Agregar `mrr_recovery_potential` para el nuevo segmento

### `src/charts.py`

- **`cmrr_chart(df)`** — nuevo: barras apiladas (base + new − churn) + línea verde CMRR
- **`retention_by_era_line(df)`** — nuevo: dos líneas pre/post Nov 2025
- **`churn_by_plan_bar(churn_by_plan)`** — nuevo: igual a `churn_by_platform_bar` pero por plan
- **`churn_by_era_bar(churn_by_era)`** — nuevo: barras churn por era

### `src/cleaner.py`

- Agregar campo `has_smartlab_camera`: `True` si `Smartlab cameras` no está vacío/nulo
- Agregar campo `has_tuya_camera`: `True` si `Tuya External cameras` no está vacío/nulo
- (Estos campos ya existen en el CSV, solo hay que mapearlos)

---

## Cambios en `app.py`

- Actualizar `compute_all()` para incluir nuevas métricas
- Actualizar `build_audiences()` para incluir `canceled_in_window`
- Tab 10: lógica de descarga ZIP usando `zipfile` + `io.BytesIO`
- Tab 2: usar `calc_cmrr_chart()` en lugar de `nmrr_trend_line()`

---

## Lo que NO se implementa en esta fase

- Integración Mailchimp / plataformas de email (fase posterior)
- Upsells / Downgrades en CMRR (no hay historial de cambios de plan en el CSV)
- Análisis de upsells/downgrades (requiere campo de historial de plan)
