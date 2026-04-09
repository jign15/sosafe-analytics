import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pandas as pd
from src.audiences import build_audiences, EXPORT_COLS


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


def row(overrides=None):
    r = dict(BASE)
    if overrides:
        r.update(overrides)
    return r


class TestAudiences:
    def test_paywall_churned(self):
        df = pd.DataFrame([row({'is_active': False, 'churn_era': 'post_nov_2025',
                                'SOSAFE Status': 'Inactive'})])
        result = build_audiences(df)
        assert len(result['paywall_churned']) == 1

    def test_paywall_churned_excludes_active(self):
        df = pd.DataFrame([row({'is_active': True, 'churn_era': 'post_nov_2025',
                                'SOSAFE Status': 'Active'})])
        result = build_audiences(df)
        assert len(result['paywall_churned']) == 0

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

    def test_smartlab_migration(self):
        df = pd.DataFrame([row({'is_active': False, 'churn_era': 'post_nov_2025',
                                'has_smartlab_camera': True})])
        result = build_audiences(df)
        assert len(result['smartlab_migration']) == 1

    def test_pre_2025_no_value(self):
        df = pd.DataFrame([row({'is_active': False, 'churn_era': 'pre_nov_2025',
                                'Description': 'Lite mensual en iOS'})])
        result = build_audiences(df)
        assert len(result['no_value_pre2025']) == 1

    def test_high_value_lost(self):
        df = pd.DataFrame([row({'is_active': False, 'Description': 'Basic mensual en iOS'})])
        result = build_audiences(df)
        assert len(result['high_value_lost']) == 1

    def test_high_value_excludes_lite(self):
        df = pd.DataFrame([row({'is_active': False, 'Description': 'Lite mensual en iOS'})])
        result = build_audiences(df)
        assert len(result['high_value_lost']) == 0

    def test_at_risk_actives(self):
        df = pd.DataFrame([row({'is_active': True, 'has_sosafe_camera': False, 'days_active': 30})])
        result = build_audiences(df)
        assert len(result['at_risk_active']) == 1

    def test_at_risk_excludes_old_active(self):
        df = pd.DataFrame([row({'is_active': True, 'has_sosafe_camera': False, 'days_active': 90})])
        result = build_audiences(df)
        assert len(result['at_risk_active']) == 0

    def test_export_cols_present(self):
        df = pd.DataFrame([row({'is_active': False, 'churn_era': 'pre_nov_2025',
                                'Description': 'Lite mensual en iOS'})])
        result = build_audiences(df)
        seg = result['no_value_pre2025']
        for col in EXPORT_COLS:
            assert col in seg.columns
