import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from typing import Dict, Any


def mrr_gauge(mrr_total: int) -> go.Figure:
    fig = go.Figure(go.Indicator(
        mode="number",
        value=mrr_total,
        number={'prefix': '$', 'valueformat': ',.0f', 'suffix': ' CLP'},
        title={'text': 'MRR Total mensual'},
    ))
    fig.update_layout(height=200, margin=dict(t=40, b=0))
    return fig


def mrr_by_plan_bar(by_plan: Dict[str, int]) -> go.Figure:
    if not by_plan:
        return go.Figure()
    sorted_items = sorted(by_plan.items(), key=lambda x: x[1], reverse=True)
    plans = [i[0] for i in sorted_items]
    values = [i[1] for i in sorted_items]
    fig = px.bar(x=values, y=plans, orientation='h',
                 labels={'x': 'MRR (CLP)', 'y': 'Plan'},
                 title='MRR por Plan',
                 color=values, color_continuous_scale='Blues')
    fig.update_layout(showlegend=False, height=max(300, len(plans) * 35))
    return fig


def nmrr_trend_line(nmrr_df: pd.DataFrame) -> go.Figure:
    if nmrr_df.empty:
        return go.Figure()
    fig = go.Figure()
    fig.add_trace(go.Bar(x=nmrr_df['month'], y=nmrr_df['new_mrr'],
                         name='MRR Nuevo', marker_color='#2ecc71'))
    fig.add_trace(go.Bar(x=nmrr_df['month'], y=[-v for v in nmrr_df['churned_mrr']],
                         name='MRR Churneado', marker_color='#e74c3c'))
    fig.add_trace(go.Scatter(x=nmrr_df['month'], y=nmrr_df['nmrr'],
                             name='Net MRR', mode='lines+markers',
                             line=dict(color='#3498db', width=2)))
    fig.update_layout(title='Tendencia NMRR mensual', barmode='overlay',
                      xaxis_title='Mes', yaxis_title='CLP', height=400)
    return fig


def churn_by_platform_bar(churn_by_platform: Dict) -> go.Figure:
    if not churn_by_platform:
        return go.Figure()
    platforms = list(churn_by_platform.keys())
    rates = [churn_by_platform[p] * 100 for p in platforms]
    fig = px.bar(x=platforms, y=rates,
                 labels={'x': 'Plataforma', 'y': 'Churn Rate (%)'},
                 title='Churn Rate por Plataforma',
                 color=rates, color_continuous_scale='Reds')
    fig.update_layout(showlegend=False, height=300)
    return fig


def cohort_heatmap(cohort_df: pd.DataFrame) -> go.Figure:
    if cohort_df is None or cohort_df.empty:
        return go.Figure()
    fig = px.imshow(cohort_df,
                    labels=dict(x='Meses activo', y='Cohorte', color='% Activo'),
                    title='Retención por Cohorte (%)',
                    color_continuous_scale='RdYlGn',
                    zmin=0, zmax=100,
                    text_auto=True)
    fig.update_layout(height=max(400, len(cohort_df) * 22))
    return fig


def cltv_by_plan_bar(cltv_by_plan: Dict) -> go.Figure:
    if not cltv_by_plan:
        return go.Figure()
    plans = list(cltv_by_plan.keys())
    pesos = [cltv_by_plan[p].get('avg_pesos', 0) for p in plans]
    sorted_items = sorted(zip(plans, pesos), key=lambda x: x[1], reverse=True)
    plans = [i[0] for i in sorted_items]
    pesos = [i[1] for i in sorted_items]
    fig = px.bar(x=plans, y=pesos,
                 labels={'x': 'Plan', 'y': 'CLTV promedio (CLP)'},
                 title='CLTV por Plan',
                 color=pesos, color_continuous_scale='Greens')
    fig.update_layout(showlegend=False, height=380,
                      xaxis={'tickangle': -30})
    return fig


def platform_comparison_bar(platform_data: Dict) -> go.Figure:
    if not platform_data:
        return go.Figure()
    platforms = list(platform_data.keys())
    metrics = ['churn_rate', 'avg_days_active']
    fig = go.Figure()
    for platform in platforms:
        data = platform_data[platform]
        fig.add_trace(go.Bar(
            name=platform,
            x=['Churn Rate (%)', 'Días activo promedio', 'Usuarios activos'],
            y=[
                data.get('churn_rate', 0) * 100,
                data.get('avg_days_active', 0),
                data.get('active_users', 0),
            ]
        ))
    fig.update_layout(title='Comparación iOS vs Android', barmode='group', height=400)
    return fig


def mom_growth_chart(nmrr_df: pd.DataFrame) -> go.Figure:
    """Gráfico MoM: barras apiladas MRR anterior + NMRR + Churn, línea acumulado, % growth."""
    if nmrr_df.empty or len(nmrr_df) < 2:
        return go.Figure()

    df = nmrr_df.copy()

    # MRR acumulado = suma de new_mrr - churned_mrr acumulado
    df['mrr_acumulado'] = df['nmrr'].cumsum()

    # Growth rate % vs mes anterior
    df['growth_pct'] = df['nmrr'].pct_change() * 100

    fig = go.Figure()

    # Barra: MRR nuevo del mes
    fig.add_trace(go.Bar(
        x=df['month'], y=df['new_mrr'],
        name='MRR Nuevo', marker_color='#2ecc71',
        yaxis='y'
    ))

    # Barra: Churn MRR (negativo)
    fig.add_trace(go.Bar(
        x=df['month'], y=[-v for v in df['churned_mrr']],
        name='MRR Churneado', marker_color='#e74c3c',
        yaxis='y'
    ))

    # Barra: NMRR neto
    colors_nmrr = ['#27ae60' if v >= 0 else '#c0392b' for v in df['nmrr']]
    fig.add_trace(go.Bar(
        x=df['month'], y=df['nmrr'],
        name='NMRR Neto', marker_color=colors_nmrr,
        yaxis='y', opacity=0.85
    ))

    # Línea: MRR acumulado (eje secundario)
    fig.add_trace(go.Scatter(
        x=df['month'], y=df['mrr_acumulado'],
        name='MRR Acumulado', mode='lines+markers',
        line=dict(color='#3498db', width=3),
        yaxis='y2'
    ))

    # Anotaciones % growth
    for _, row in df.dropna(subset=['growth_pct']).iterrows():
        pct = row['growth_pct']
        color = '#27ae60' if pct >= 0 else '#e74c3c'
        sign = '+' if pct >= 0 else ''
        fig.add_annotation(
            x=row['month'], y=row['nmrr'],
            text=f"{sign}{pct:.0f}%",
            showarrow=False,
            font=dict(size=10, color=color),
            yshift=14
        )

    fig.update_layout(
        title='Crecimiento MoM — MRR Nuevo vs Churn vs Acumulado (CLP)',
        barmode='overlay',
        xaxis_title='Mes',
        yaxis=dict(title='CLP mensual', tickformat=',.0f',
                   tickprefix='$', separatethousands=True),
        yaxis2=dict(title='MRR Acumulado (CLP)', overlaying='y', side='right',
                    tickformat=',.0f', tickprefix='$'),
        height=480,
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1),
        hovermode='x unified',
    )
    return fig


def camera_impact_bar(camera_data: Dict) -> go.Figure:
    if not camera_data:
        return go.Figure()
    labels = ['Con cámara Sosafe', 'Sin cámara']
    churn = [
        camera_data.get('with_camera', {}).get('churn_rate', 0) * 100,
        camera_data.get('without_camera', {}).get('churn_rate', 0) * 100,
    ]
    days = [
        camera_data.get('with_camera', {}).get('avg_days_active', 0),
        camera_data.get('without_camera', {}).get('avg_days_active', 0),
    ]
    fig = go.Figure()
    fig.add_trace(go.Bar(name='Churn Rate (%)', x=labels, y=churn,
                         marker_color=['#2ecc71', '#e74c3c']))
    fig.add_trace(go.Bar(name='Días activo promedio', x=labels, y=days,
                         marker_color=['#3498db', '#95a5a6']))
    fig.update_layout(title='Impacto de Cámara Sosafe Home',
                      barmode='group', height=380)
    return fig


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
