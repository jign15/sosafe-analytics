import pandas as pd
from typing import Dict, Any


def calc_mrr(df: pd.DataFrame) -> Dict[str, Any]:
    activos = df[df['is_active']]
    total = int(activos['mrr_contribution'].sum())
    by_platform = activos.groupby('platform')['mrr_contribution'].sum().astype(int).to_dict()
    by_camera = activos.groupby('has_sosafe_camera')['mrr_contribution'].sum().astype(int).to_dict()
    by_plan = activos.groupby('Description')['mrr_contribution'].sum().astype(int).to_dict()
    return {
        'total': total,
        'by_platform': by_platform,
        'by_camera': by_camera,
        'by_plan': by_plan,
        'active_users': len(activos),
    }


def calc_churn_rate(df: pd.DataFrame) -> Dict[str, Any]:
    total = len(df)
    if total == 0:
        return {'overall': 0.0, 'by_platform': {}, 'by_plan': {}, 'by_camera': {}, 'by_era': {},
                'total_churned': 0, 'total_users': 0}

    churned = df[~df['is_active']]
    overall = len(churned) / total

    def churn_by(col):
        result = {}
        for val, group in df.groupby(col):
            c = len(group[~group['is_active']])
            result[val] = round(c / len(group), 4) if len(group) > 0 else 0.0
        return result

    return {
        'overall': round(overall, 4),
        'by_platform': churn_by('platform'),
        'by_plan': churn_by('Description'),
        'by_camera': churn_by('has_sosafe_camera'),
        'by_era': churn_by('churn_era'),
        'total_churned': len(churned),
        'total_users': total,
    }


def calc_cltv(df: pd.DataFrame) -> Dict[str, Any]:
    if len(df) == 0:
        return {'avg_days_active': 0, 'avg_clv_pesos': 0, 'by_plan': {}, 'by_platform': {}, 'by_camera': {}}

    df = df.copy()
    df['clv_pesos'] = (df['days_active'] / 30) * df['mrr_contribution']

    def cltv_by(col):
        return df.groupby(col).agg(
            avg_days=('days_active', 'mean'),
            avg_pesos=('clv_pesos', 'mean')
        ).round(0).to_dict('index')

    return {
        'avg_days_active': round(df['days_active'].mean(), 1),
        'avg_clv_pesos': round(df['clv_pesos'].mean(), 0),
        'by_plan': cltv_by('Description'),
        'by_platform': cltv_by('platform'),
        'by_camera': cltv_by('has_sosafe_camera'),
    }


def calc_cohort_retention(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df['months_active'] = (df['days_active'] / 30).astype(int)
    max_m = min(int(df['months_active'].max()), 36) if len(df) > 0 else 24

    # Edad observable de cada cohorte: meses desde la fecha de inicio del cohort hasta hoy
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)

    table = {}
    for cohort, group in df.groupby('cohort_month'):
        total = len(group)
        if total < 1:
            continue
        try:
            cohort_start = datetime.strptime(cohort + '-01', '%Y-%m-%d').replace(tzinfo=timezone.utc)
            observable_months = int((now - cohort_start).days / 30)
        except Exception:
            observable_months = max_m
        row = {}
        for m in range(1, max_m + 1):
            if m > observable_months:
                # No hay suficiente tiempo para observar esta retención — dejar en blanco
                row[f'{m}m'] = None
            else:
                still_active = len(group[group['months_active'] >= m])
                row[f'{m}m'] = round(still_active / total * 100, 1)
        table[cohort] = row

    if not table:
        return pd.DataFrame()
    return pd.DataFrame(table).T.sort_index()


def calc_platform_comparison(df: pd.DataFrame) -> Dict[str, Dict]:
    result = {}
    for platform, group in df.groupby('platform'):
        activos = group[group['is_active']]
        churned = group[~group['is_active']]
        clv = (group['days_active'] / 30 * group['mrr_contribution']).mean()
        result[platform] = {
            'total_users': len(group),
            'active_users': len(activos),
            'churned_users': len(churned),
            'churn_rate': round(len(churned) / len(group), 4) if len(group) > 0 else 0,
            'mrr': int(activos['mrr_contribution'].sum()),
            'avg_days_active': round(group['days_active'].mean(), 1),
            'avg_clv_pesos': round(clv, 0) if not pd.isna(clv) else 0,
        }
    return result


def calc_camera_impact(df: pd.DataFrame) -> Dict[str, Dict]:
    result = {}
    for has_cam, group in df.groupby('has_sosafe_camera'):
        key = 'with_camera' if has_cam else 'without_camera'
        activos = group[group['is_active']]
        churned = group[~group['is_active']]
        result[key] = {
            'total_users': len(group),
            'active_users': len(activos),
            'churn_rate': round(len(churned) / len(group), 4) if len(group) > 0 else 0,
            'mrr': int(activos['mrr_contribution'].sum()),
            'avg_days_active': round(group['days_active'].mean(), 1),
        }
    return result


def calc_diagnostics(raw_df: pd.DataFrame, clean_df: pd.DataFrame) -> Dict[str, Any]:
    """Diagnóstico de la data cruda vs limpia con conteos e inconsistencias."""
    total_raw = len(raw_df)
    total_chile = len(clean_df)
    no_chile = total_raw - total_chile

    # Conteos por SOSAFE Status
    status_counts = clean_df['SOSAFE Status'].value_counts().to_dict()

    # Conteos por Store Status
    store_counts = clean_df['Store Status'].value_counts().to_dict()

    # Conteos por plan
    plan_counts = clean_df['Description'].value_counts().to_dict()

    # Plataforma
    platform_counts = clean_df['platform'].value_counts().to_dict()

    # Inconsistencias: Store Active pero SOSAFE Inactive
    inconsistency_1 = clean_df[
        (clean_df['Store Status'] == 'Active') & (clean_df['SOSAFE Status'] == 'Inactive')
    ]

    # Inconsistencias: Store Expired pero SOSAFE Active
    inconsistency_2 = clean_df[
        (clean_df['Store Status'].isin(['Expired', 'Canceled'])) & (clean_df['SOSAFE Status'] == 'Active')
    ]

    # Sin dirección
    no_address = clean_df[
        clean_df['Home address'].astype(str).str.strip().isin(['', 'nan'])
    ]

    # Emails duplicados
    dup_emails = clean_df[clean_df['Email'].duplicated(keep=False)]

    # Sin precio mapeado (price = 0)
    no_price = clean_df[clean_df['mrr_contribution'] == 0]

    # Usuarios con fecha de inicio vacía
    no_start = clean_df[clean_df['cohort_month'].isna() | (clean_df['cohort_month'] == 'NaT')]

    return {
        'total_raw': total_raw,
        'total_chile': total_chile,
        'no_chile': no_chile,
        'status_counts': status_counts,
        'store_counts': store_counts,
        'plan_counts': plan_counts,
        'platform_counts': platform_counts,
        'inconsistency_store_active_sosafe_inactive': len(inconsistency_1),
        'inconsistency_expired_but_active': len(inconsistency_2),
        'no_address': len(no_address),
        'duplicate_emails': len(dup_emails),
        'no_price_mapped': len(no_price),
        'no_start_date': len(no_start),
    }


def calc_nmrr_trend(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df['start_month'] = pd.to_datetime(
        df['Start date Suscription'], utc=True, errors='coerce'
    ).dt.strftime('%Y-%m')
    df['end_month'] = pd.to_datetime(
        df['Next Billing Date'], utc=True, errors='coerce'
    ).dt.strftime('%Y-%m')

    months = sorted(df['start_month'].dropna().unique())
    rows = []
    for month in months:
        new_mrr = int(df[df['start_month'] == month]['mrr_contribution'].sum())
        churned_mrr = int(
            df[(df['end_month'] == month) & (~df['is_active'])]['mrr_contribution'].sum()
        )
        rows.append({
            'month': month,
            'new_mrr': new_mrr,
            'churned_mrr': churned_mrr,
            'nmrr': new_mrr - churned_mrr,
        })
    return pd.DataFrame(rows)


def calc_cmrr_chart(df: pd.DataFrame) -> pd.DataFrame:
    """CMRR real: MRR[mes] = MRR[mes-1] + New MRR[mes] - Churn[mes].

    El MRR base inicial se calcula como la suma de mrr_contribution de todos los
    usuarios que ya existían antes del primer mes del dataset y seguían activos
    o aún no habían churneado al inicio de ese mes.
    """
    if df.empty:
        return pd.DataFrame()
    nmrr = calc_nmrr_trend(df)
    if nmrr.empty:
        return pd.DataFrame()
    nmrr = nmrr.copy()

    # Calcular start_month y end_month para encontrar el MRR base inicial
    tmp = df.copy()
    tmp['start_month'] = pd.to_datetime(
        tmp['Start date Suscription'], utc=True, errors='coerce'
    ).dt.strftime('%Y-%m')
    tmp['end_month'] = pd.to_datetime(
        tmp['Next Billing Date'], utc=True, errors='coerce'
    ).dt.strftime('%Y-%m')

    first_month = nmrr['month'].iloc[0]

    # Usuarios activos ANTES del primer mes: empezaron antes y siguen activos
    # o su churn ocurrió en el primer mes o después
    pre_existing = tmp[
        (tmp['start_month'] < first_month) &
        (tmp['is_active'] | (tmp['end_month'] >= first_month))
    ]
    initial_mrr = int(pre_existing['mrr_contribution'].sum())

    # Recurrencia: MRR[i] = MRR[i-1] + new_mrr[i] - churned_mrr[i]
    total_mrr_list = []
    current = initial_mrr
    for _, row in nmrr.iterrows():
        current = current + int(row['new_mrr']) - int(row['churned_mrr'])
        total_mrr_list.append(current)

    mrr_base_list = [initial_mrr] + total_mrr_list[:-1]
    nmrr['mrr_base'] = mrr_base_list
    nmrr['total_mrr'] = total_mrr_list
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
