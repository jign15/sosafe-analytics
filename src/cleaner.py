import pandas as pd
from datetime import datetime, timezone
from typing import Optional

PRICE_MAP = {
    'Lite mensual en iOS': 2990,
    'Lite montly en Android': 2990,
    'Lite anual en iOS': 34990,
    'Lite anual en Android': 34990,
    'App Store Monthly Subscription Legacy': 2990,
    'Basic y Basic Legacy mensual Android': None,  # mantener existente
    'Basic mensual en iOS': 9990,
    'Basic anual en iOS': 95990,
    'Basic anual en Android': 95990,
    'Standard mensual en iOS': 14990,
    'Standard mensual en Android': 14990,
    'Standard anual en iOS': 143990,
    'Standard anual en Android': 143990,
    'Pro mensual en iOS': 19990,
    'Pro mensual en Android': 19990,
    'Pro anual en iOS': 191990,
    'Pro anual en Android': 191990,
    'sosafe-chubb-100-uf-ios-monthly': 6990,
    'sosafe-chubb-100-uf-android-monthly': 6990,
}

ANNUAL_PLANS = {
    'Lite anual en iOS', 'Lite anual en Android',
    'Basic anual en iOS', 'Basic anual en Android',
    'Standard anual en iOS', 'Standard anual en Android',
    'Pro anual en iOS', 'Pro anual en Android',
}

NOV_2025 = datetime(2025, 11, 1, tzinfo=timezone.utc)


def _is_chile(phone: str) -> bool:
    cleaned = str(phone).replace("'", '').replace('+', '').replace(' ', '')
    return cleaned.startswith('56') and len(cleaned) >= 10


def _fill_price(row) -> int:
    current = str(row['Price clp']).strip()
    if current and current not in ('', 'nan'):
        try:
            return int(float(current))
        except ValueError:
            pass
    mapped = PRICE_MAP.get(row['Description'])
    return mapped if mapped is not None else 0


def _mrr_contribution(row) -> int:
    price = row['Price clp']
    if not price:
        return 0
    if row['Description'] in ANNUAL_PLANS:
        return round(price / 12)
    return int(price)


def _platform(row) -> str:
    return 'iOS' if row['Platform billing'] == 'App Store' else 'Android'


def _parse_date(val) -> Optional[datetime]:
    if pd.isna(val) or str(val).strip() == '':
        return None
    try:
        dt = pd.to_datetime(val, utc=True)
        return dt.to_pydatetime()
    except Exception:
        return None


def _days_active(row) -> int:
    start = _parse_date(row['Start date Suscription'])
    if start is None:
        return 0
    if row['SOSAFE Status'] == 'Active':
        end = datetime.now(timezone.utc)
    else:
        end = _parse_date(row['Next Billing Date'])
        if end is None:
            end = datetime.now(timezone.utc)
    delta = end - start
    return max(0, delta.days)


def _churn_era(row) -> str:
    start = _parse_date(row['Start date Suscription'])
    if start is None:
        return 'pre_nov_2025'
    return 'post_nov_2025' if start >= NOV_2025 else 'pre_nov_2025'


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    # Normalizar nombre de columna ID (puede tener BOM)
    df = df.rename(columns={col: col.lstrip('\ufeff') for col in df.columns})

    # Filtrar Chile
    df = df[df['Phone'].apply(_is_chile)].copy()

    # Filtrar email vacío
    df = df[df['Email'].astype(str).str.strip().str.len() > 0].copy()

    if df.empty:
        return df.reset_index(drop=True)

    # Llenar Price clp
    df['Price clp'] = df.apply(_fill_price, axis=1)

    # Campos calculados
    df['is_annual'] = df['Description'].isin(ANNUAL_PLANS)
    df['mrr_contribution'] = df.apply(_mrr_contribution, axis=1)
    df['platform'] = df.apply(_platform, axis=1)
    df['has_sosafe_camera'] = (
        df['Sosafe Home'].astype(str).str.strip()
        .replace('', '0').astype(float).astype(int) > 0
    )
    df['has_smartlab_camera'] = (
        df['Smartlab cameras'].astype(str).str.strip()
        .replace('', '0').astype(float).astype(int) > 0
    )
    df['has_tuya_camera'] = (
        df['Tuya External cameras'].astype(str).str.strip()
        .replace('', '0').astype(float).astype(int) > 0
    )
    df['days_active'] = df.apply(_days_active, axis=1)
    df['cohort_month'] = pd.to_datetime(
        df['Start date Suscription'], utc=True, errors='coerce'
    ).dt.strftime('%Y-%m')
    df['churn_era'] = df.apply(_churn_era, axis=1)
    df['is_active'] = df['SOSAFE Status'] == 'Active'

    return df.reset_index(drop=True)
