import os
import httpx
from anthropic import Anthropic
from pathlib import Path
from typing import List, Dict, Any
import pandas as pd


def _load_system_prompt() -> str:
    path = Path(__file__).parent.parent / 'prompts' / 'system_prompt.md'
    return path.read_text(encoding='utf-8')


def _client() -> Anthropic:
    http = httpx.Client(trust_env=False)
    return Anthropic(api_key=os.environ['ANTHROPIC_API_KEY'], http_client=http)


def build_data_context(metrics: Dict[str, Any], audiences: Dict[str, Any], df: pd.DataFrame = None) -> str:
    mrr = metrics.get('mrr', {})
    churn = metrics.get('churn', {})
    cltv = metrics.get('cltv', {})

    def aud_line(key: str, label: str) -> str:
        seg = audiences.get(key)
        n = len(seg) if seg is not None and not (hasattr(seg, 'empty') and seg.empty) else 0
        mrr_val = int(seg['mrr_contribution'].sum()) if seg is not None and not (hasattr(seg, 'empty') and seg.empty) and 'mrr_contribution' in seg.columns else 0
        return f"- {label}: {n:,} personas | MRR potencial ${mrr_val:,.0f} CLP"

    # MRR por plan (todos)
    by_plan = mrr.get('by_plan', {})
    plan_lines = '\n'.join(f"  · {plan}: ${v:,.0f} CLP" for plan, v in sorted(by_plan.items(), key=lambda x: -x[1]))

    # Churn por plan
    churn_plan = churn.get('by_plan', {})
    churn_plan_lines = '\n'.join(f"  · {plan}: {v*100:.1f}%" for plan, v in sorted(churn_plan.items(), key=lambda x: -x[1]))

    # CLTV por plan
    cltv_plan = cltv.get('by_plan', {})
    cltv_plan_lines = '\n'.join(
        f"  · {plan}: {int(v.get('avg_days', 0))} días | ${int(v.get('avg_pesos', 0)):,} CLP CLV"
        for plan, v in sorted(cltv_plan.items(), key=lambda x: -x[1].get('avg_pesos', 0))
    ) if cltv_plan else '  (sin datos)'

    # Resumen de cámaras desde df si está disponible
    camera_section = ''
    if df is not None and not df.empty:
        total = len(df)
        active = df[df['is_active']]
        churned = df[~df['is_active']]
        cam_active = active['has_sosafe_camera'].sum() if 'has_sosafe_camera' in active.columns else 0
        tuya_active = active['has_tuya_camera'].sum() if 'has_tuya_camera' in active.columns else 0
        smartlab_all = df['has_smartlab_camera'].sum() if 'has_smartlab_camera' in df.columns else 0
        camera_section = f"""
── DISTRIBUCIÓN CÁMARAS ──
Activos con cámara Sosafe Home: {int(cam_active):,} ({cam_active/len(active)*100:.1f}% de activos)
Activos con cámara Tuya: {int(tuya_active):,} ({tuya_active/len(active)*100:.1f}% de activos)
Usuarios con cámara Smartlab (histórico): {int(smartlab_all):,}
Activos sin ninguna cámara: {int(len(active) - cam_active):,}
"""
        # Retención por era
        if 'churn_era' in df.columns:
            era_counts = df.groupby(['churn_era', 'is_active']).size().unstack(fill_value=0)
            era_section = '\n── RETENCIÓN POR ERA ──\n'
            for era in ['pre_nov_2025', 'post_nov_2025']:
                if era in era_counts.index:
                    row = era_counts.loc[era]
                    tot = row.sum()
                    act = row.get(True, 0)
                    era_section += f"  · {era}: {int(act):,} activos / {int(tot):,} total ({act/tot*100:.1f}% retención)\n"
            camera_section += era_section

    context = f"""
DATOS REALES DE SOSAFE (CSV cargado en esta sesión):

── MRR ──
MRR Total activos: ${mrr.get('total', 0):,.0f} CLP/mes
Usuarios activos: {mrr.get('active_users', 0):,}
MRR iOS: ${mrr.get('by_platform', {}).get('iOS', 0):,.0f} | Android: ${mrr.get('by_platform', {}).get('Android', 0):,.0f}
MRR con cámara Sosafe: ${mrr.get('by_camera', {}).get(True, 0):,.0f} | Sin cámara: ${mrr.get('by_camera', {}).get(False, 0):,.0f}
MRR por plan:
{plan_lines}

── CHURN ──
Churn global: {churn.get('overall', 0)*100:.1f}%
Total usuarios históricos: {churn.get('total_users', 0):,}
Churneados: {churn.get('total_churned', 0):,}
Churn iOS: {churn.get('by_platform', {}).get('iOS', 0)*100:.1f}% | Android: {churn.get('by_platform', {}).get('Android', 0)*100:.1f}%
Churn con cámara Sosafe: {churn.get('by_camera', {}).get(True, 0)*100:.1f}% | Sin cámara: {churn.get('by_camera', {}).get(False, 0)*100:.1f}%
Churn era pre-Nov 2025: {churn.get('by_era', {}).get('pre_nov_2025', 0)*100:.1f}% | post-Nov 2025: {churn.get('by_era', {}).get('post_nov_2025', 0)*100:.1f}%
Churn por plan:
{churn_plan_lines}

── CLTV ──
Días activo promedio: {cltv.get('avg_days_active', 0):.0f} días
CLV promedio: ${cltv.get('avg_clv_pesos', 0):,.0f} CLP
CLV por plan:
{cltv_plan_lines}
{camera_section}
── AUDIENCIAS ACCIONABLES (sin duplicados entre segmentos) ──
{aud_line('canceled_in_window',  'Cancelados en Ventana (activos, Store cancelado)')}
{aud_line('at_risk_active',      'Activos en Riesgo (sin cámara Sosafe, <60 días)')}
{aud_line('no_tuya_active',      'Activos sin Cámara Tuya (upsell)')}
{aud_line('smartlab_migration',  'Smartlab a Migrar (churneados con cámara deprecated, post-Nov 2025)')}
{aud_line('high_value_lost',     'High Value Perdidos (Basic/Standard/Pro/Chubb churneados)')}
{aud_line('paywall_churned',     'Paywall Churneados (post-Nov 2025)')}
{aud_line('no_value_pre2025',    'Sin Valor Pre-2025 (pre-Nov 2025, low value)')}
{aud_line('churned_no_camera',   'Churneados sin Cámara (nunca tuvieron ninguna)')}
"""
    return context


def chat(
    user_message: str,
    history: List[Dict[str, str]],
    data_context: str,
) -> str:
    api_key = os.environ.get('ANTHROPIC_API_KEY')
    if not api_key:
        return "🔑 Configura tu `ANTHROPIC_API_KEY` en el archivo `.env` para activar el chat."
    try:
        client = _client()
        system = _load_system_prompt() + "\n\n" + data_context
        messages = history + [{'role': 'user', 'content': user_message}]
        response = client.messages.create(
            model='claude-sonnet-4-6',
            max_tokens=1200,
            system=system,
            messages=messages,
        )
        return response.content[0].text
    except Exception as e:
        return f"⚠️ Error al conectar con Claude: {str(e)}"
