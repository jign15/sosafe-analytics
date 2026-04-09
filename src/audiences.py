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
    assigned: set = set()

    def assign(mask: pd.Series, extra_cols: list = None) -> pd.DataFrame:
        """Return users matching mask not yet assigned, mark them assigned."""
        eligible = df[mask & ~df['ID'].isin(assigned)].copy()
        assigned.update(eligible['ID'].tolist())
        cols = [c for c in EXPORT_COLS if c in eligible.columns]
        if extra_cols:
            cols += [c for c in extra_cols if c in eligible.columns and c not in cols]
        return eligible[cols].reset_index(drop=True)

    # 1. Cancelados en Ventana: SOSAFE Active + Store Canceled — mayor urgencia
    canceled_mask = (
        (df['SOSAFE Status'] == 'Active') &
        (df['Store Status'] == 'Canceled')
    )
    canceled = df[canceled_mask & ~df['ID'].isin(assigned)].copy()
    canceled['days_until_expiry'] = (
        pd.to_datetime(canceled['Next Billing Date'], utc=True, errors='coerce') -
        pd.Timestamp.now(tz='UTC')
    ).dt.days.fillna(0).astype(int)
    assigned.update(canceled['ID'].tolist())
    cols = [c for c in EXPORT_COLS if c in canceled.columns]
    if 'days_until_expiry' in canceled.columns:
        cols += ['days_until_expiry']
    canceled_in_window = canceled[cols].reset_index(drop=True)

    # 2. Activos en Riesgo: activos sin cámara Sosafe + <60 días
    at_risk_active = assign(
        df['is_active'] &
        (~df['has_sosafe_camera']) &
        (df['days_active'] < 60)
    )

    # 3. Activos sin Cámara Tuya: activos sin cámara Tuya (upsell)
    no_tuya_active = assign(
        df['is_active'] &
        (~df['has_tuya_camera'])
    )

    # 4. Smartlab a Migrar: churneados con cámara Smartlab + post-Nov 2025
    smartlab_migration = assign(
        (~df['is_active']) &
        df['has_smartlab_camera'] &
        (df['churn_era'] == 'post_nov_2025')
    )

    # 5. High Value Perdidos: churneados con plan premium
    high_value_lost = assign(
        (~df['is_active']) &
        df['Description'].isin(HIGH_VALUE_PLANS)
    )

    # 6. Activados por Paywall Churneados: churneados post-Nov 2025
    paywall_churned = assign(
        (~df['is_active']) &
        (df['churn_era'] == 'post_nov_2025')
    )

    # 7. Sin Valor Pre-2025: churneados pre-Nov 2025 no high value
    no_value_pre2025 = assign(
        (~df['is_active']) &
        (df['churn_era'] == 'pre_nov_2025')
    )

    # 8. Churneados sin Cámara: todos los churneados restantes sin ninguna cámara
    churned_no_camera = assign(
        (~df['is_active']) &
        (~df['has_sosafe_camera']) &
        (~df['has_smartlab_camera']) &
        (~df['has_tuya_camera'])
    )

    return {
        'canceled_in_window': canceled_in_window,
        'at_risk_active': at_risk_active,
        'no_tuya_active': no_tuya_active,
        'smartlab_migration': smartlab_migration,
        'high_value_lost': high_value_lost,
        'paywall_churned': paywall_churned,
        'no_value_pre2025': no_value_pre2025,
        'churned_no_camera': churned_no_camera,
    }


def mrr_recovery_potential(audience: pd.DataFrame) -> int:
    if audience is None or audience.empty or 'mrr_contribution' not in audience.columns:
        return 0
    return int(audience['mrr_contribution'].sum())
