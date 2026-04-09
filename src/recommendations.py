import os
from anthropic import Anthropic
from pathlib import Path
from typing import Dict, Any

_client = None


def _get_client() -> Anthropic:
    global _client
    if _client is None:
        _client = Anthropic(api_key=os.environ['ANTHROPIC_API_KEY'])
    return _client


def _load_system_prompt() -> str:
    path = Path(__file__).parent.parent / 'prompts' / 'system_prompt.md'
    return path.read_text(encoding='utf-8')


def get_recommendation(metric_prompt: str) -> str:
    if not os.environ.get('ANTHROPIC_API_KEY'):
        return "🔑 *Configura tu `ANTHROPIC_API_KEY` en el archivo `.env` para activar el análisis con IA.*"
    try:
        client = _get_client()
        response = client.messages.create(
            model='claude-sonnet-4-6',
            max_tokens=700,
            system=_load_system_prompt(),
            messages=[{'role': 'user', 'content': metric_prompt}]
        )
        return response.content[0].text
    except Exception as e:
        return f"⚠️ No se pudo obtener análisis de IA: {str(e)}"


def format_mrr_prompt(mrr: Dict) -> str:
    from prompts.metric_prompts import MRR_PROMPT
    return MRR_PROMPT.format(
        mrr_total=mrr.get('total', 0),
        active_users=mrr.get('active_users', 0),
        ios_mrr=mrr.get('by_platform', {}).get('iOS', 0),
        android_mrr=mrr.get('by_platform', {}).get('Android', 0),
        camera_mrr=mrr.get('by_camera', {}).get(True, 0),
        no_camera_mrr=mrr.get('by_camera', {}).get(False, 0),
    )


def format_churn_prompt(churn: Dict) -> str:
    from prompts.metric_prompts import CHURN_PROMPT
    bp = churn.get('by_platform', {})
    bc = churn.get('by_camera', {})
    be = churn.get('by_era', {})
    return CHURN_PROMPT.format(
        churn_pct=churn.get('overall', 0) * 100,
        total_users=churn.get('total_users', 0),
        active_users=churn.get('total_users', 0) - churn.get('total_churned', 0),
        churned_users=churn.get('total_churned', 0),
        ios_churn=bp.get('iOS', 0) * 100,
        android_churn=bp.get('Android', 0) * 100,
        camera_churn=bc.get(True, 0) * 100,
        no_camera_churn=bc.get(False, 0) * 100,
        pre_churn=be.get('pre_nov_2025', 0) * 100,
        post_churn=be.get('post_nov_2025', 0) * 100,
    )


def format_cltv_prompt(cltv: Dict) -> str:
    from prompts.metric_prompts import CLTV_PROMPT
    bc = cltv.get('by_camera', {})
    cam = bc.get(True, {})
    nocam = bc.get(False, {})
    avg_days = cltv.get('avg_days_active', 0)
    return CLTV_PROMPT.format(
        avg_days=avg_days,
        avg_months=avg_days / 30 if avg_days else 0,
        avg_pesos=cltv.get('avg_clv_pesos', 0),
        camera_pesos=cam.get('avg_pesos', 0),
        no_camera_pesos=nocam.get('avg_pesos', 0),
    )


def format_camera_prompt(camera: Dict) -> str:
    from prompts.metric_prompts import CAMERA_PROMPT
    wc = camera.get('with_camera', {})
    wo = camera.get('without_camera', {})
    return CAMERA_PROMPT.format(
        with_count=wc.get('total_users', 0),
        with_churn=wc.get('churn_rate', 0) * 100,
        with_days=wc.get('avg_days_active', 0),
        without_count=wo.get('total_users', 0),
        without_churn=wo.get('churn_rate', 0) * 100,
        without_days=wo.get('avg_days_active', 0),
    )


def format_platform_prompt(platform_data: Dict) -> str:
    from prompts.metric_prompts import PLATFORM_PROMPT
    ios = platform_data.get('iOS', {})
    android = platform_data.get('Android', {})
    return PLATFORM_PROMPT.format(
        ios_users=ios.get('total_users', 0),
        ios_mrr=ios.get('mrr', 0),
        ios_churn=ios.get('churn_rate', 0) * 100,
        ios_cltv=ios.get('avg_clv_pesos', 0),
        ios_days=ios.get('avg_days_active', 0),
        android_users=android.get('total_users', 0),
        android_mrr=android.get('mrr', 0),
        android_churn=android.get('churn_rate', 0) * 100,
        android_cltv=android.get('avg_clv_pesos', 0),
        android_days=android.get('avg_days_active', 0),
    )


def format_audiences_prompt(audiences: Dict, mrr_fn) -> str:
    from prompts.metric_prompts import AUDIENCES_PROMPT
    return AUDIENCES_PROMPT.format(
        paywall_count=len(audiences.get('paywall_blocked', [])),
        paywall_mrr=mrr_fn(audiences.get('paywall_blocked')),
        smartlab_count=len(audiences.get('smartlab_migration', [])),
        smartlab_mrr=mrr_fn(audiences.get('smartlab_migration')),
        pre2025_count=len(audiences.get('no_value_pre2025', [])),
        pre2025_mrr=mrr_fn(audiences.get('no_value_pre2025')),
        high_count=len(audiences.get('high_value_lost', [])),
        high_mrr=mrr_fn(audiences.get('high_value_lost')),
        at_risk_count=len(audiences.get('at_risk_active', [])),
    )
