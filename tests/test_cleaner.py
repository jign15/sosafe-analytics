import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pandas as pd
import pytest
from src.cleaner import clean_data, PRICE_MAP


BASE = {
    'ID': '1000',
    'First name': 'Test',
    'Email': 'test@test.com',
    'Phone': "'+56912345678",
    'Home address': 'Santiago',
    'Description': 'Lite mensual en iOS',
    'Price clp': '',
    'Store Status': 'Active',
    'SOSAFE Status': 'Active',
    'Start date Suscription': '2024-01-15T00:00:00.000Z',
    'Next Billing Date': '2026-04-15T00:00:00.000Z',
    'Platform billing': 'App Store',
    'Sosafe Home': '0',
    'Smartlab cameras': '0',
    'Tuya External cameras': '0',
}


def row(overrides=None):
    r = dict(BASE)
    if overrides:
        r.update(overrides)
    return r


def df1(overrides=None):
    return pd.DataFrame([row(overrides)])


class TestChileFilter:
    def test_keeps_chile_phone(self):
        result = clean_data(df1({'Phone': "'+56912345678"}))
        assert len(result) == 1

    def test_removes_non_chile_phone(self):
        result = clean_data(df1({'Phone': "'+1234567890"}))
        assert len(result) == 0

    def test_handles_phone_with_spaces(self):
        result = clean_data(df1({'Phone': "'+56 9 1234 5678"}))
        assert len(result) == 1

    def test_removes_invalid_email(self):
        result = clean_data(df1({'Email': ''}))
        assert len(result) == 0


class TestPriceMapping:
    def test_fills_lite_mensual_ios(self):
        result = clean_data(df1({'Description': 'Lite mensual en iOS', 'Price clp': ''}))
        assert result.iloc[0]['Price clp'] == 2990

    def test_fills_chubb_ios(self):
        result = clean_data(df1({'Description': 'sosafe-chubb-100-uf-ios-monthly', 'Price clp': ''}))
        assert result.iloc[0]['Price clp'] == 6990

    def test_fills_lite_anual_ios(self):
        result = clean_data(df1({'Description': 'Lite anual en iOS', 'Price clp': ''}))
        assert result.iloc[0]['Price clp'] == 34990

    def test_does_not_overwrite_existing_price(self):
        result = clean_data(df1({'Description': 'Basic y Basic Legacy mensual Android', 'Price clp': '2990'}))
        assert result.iloc[0]['Price clp'] == 2990


class TestCalculatedFields:
    def test_mrr_contribution_monthly(self):
        result = clean_data(df1({'Description': 'Lite mensual en iOS', 'Price clp': ''}))
        assert result.iloc[0]['mrr_contribution'] == 2990

    def test_mrr_contribution_annual_divided_by_12(self):
        result = clean_data(df1({'Description': 'Lite anual en iOS', 'Price clp': ''}))
        assert result.iloc[0]['mrr_contribution'] == round(34990 / 12)

    def test_platform_ios(self):
        result = clean_data(df1({'Platform billing': 'App Store'}))
        assert result.iloc[0]['platform'] == 'iOS'

    def test_platform_android(self):
        result = clean_data(df1({'Platform billing': 'Play Store'}))
        assert result.iloc[0]['platform'] == 'Android'

    def test_has_sosafe_camera_true(self):
        result = clean_data(df1({'Sosafe Home': '2'}))
        assert result.iloc[0]['has_sosafe_camera'] == True

    def test_has_sosafe_camera_false(self):
        result = clean_data(df1({'Sosafe Home': '0'}))
        assert result.iloc[0]['has_sosafe_camera'] == False

    def test_churn_era_pre_nov_2025(self):
        result = clean_data(df1({'Start date Suscription': '2025-06-01T00:00:00.000Z'}))
        assert result.iloc[0]['churn_era'] == 'pre_nov_2025'

    def test_churn_era_post_nov_2025(self):
        result = clean_data(df1({'Start date Suscription': '2025-11-15T00:00:00.000Z'}))
        assert result.iloc[0]['churn_era'] == 'post_nov_2025'

    def test_cohort_month_format(self):
        result = clean_data(df1({'Start date Suscription': '2024-03-15T00:00:00.000Z'}))
        assert result.iloc[0]['cohort_month'] == '2024-03'

    def test_days_active_positive(self):
        result = clean_data(df1({
            'Start date Suscription': '2024-01-01T00:00:00.000Z',
            'Next Billing Date': '2026-04-01T00:00:00.000Z',
            'SOSAFE Status': 'Inactive',
        }))
        assert result.iloc[0]['days_active'] > 0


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
        assert result['has_smartlab_camera'].iloc[0] == True

    def test_has_smartlab_camera_false_when_zero(self):
        df = pd.DataFrame([self._make_row(smartlab='0')])
        result = clean_data(df)
        assert result['has_smartlab_camera'].iloc[0] == False

    def test_has_tuya_camera_true(self):
        df = pd.DataFrame([self._make_row(tuya='2')])
        result = clean_data(df)
        assert result['has_tuya_camera'].iloc[0] == True

    def test_has_tuya_camera_false_when_empty(self):
        df = pd.DataFrame([self._make_row(tuya='')])
        result = clean_data(df)
        assert result['has_tuya_camera'].iloc[0] == False
