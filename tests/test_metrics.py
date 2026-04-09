import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pandas as pd
import pytest
from src.metrics import (
    calc_mrr, calc_churn_rate, calc_cltv,
    calc_cohort_retention, calc_platform_comparison,
    calc_camera_impact, calc_nmrr_trend,
    calc_cmrr_chart, calc_retention_by_era, calc_health_score,
)


def active_row(mrr=2990, platform='iOS', camera=False, cohort='2024-01',
               days=365, era='pre_nov_2025'):
    return {
        'is_active': True, 'mrr_contribution': mrr, 'platform': platform,
        'has_sosafe_camera': camera, 'cohort_month': cohort,
        'days_active': days, 'churn_era': era,
        'SOSAFE Status': 'Active', 'Description': 'Lite mensual en iOS',
        'Start date Suscription': '2024-01-15T00:00:00.000Z',
        'Next Billing Date': '2026-04-15T00:00:00.000Z',
    }


def inactive_row(mrr=2990, platform='iOS', camera=False, cohort='2024-01',
                 days=30, era='pre_nov_2025'):
    return {
        'is_active': False, 'mrr_contribution': mrr, 'platform': platform,
        'has_sosafe_camera': camera, 'cohort_month': cohort,
        'days_active': days, 'churn_era': era,
        'SOSAFE Status': 'Inactive', 'Description': 'Lite mensual en iOS',
        'Start date Suscription': '2024-01-15T00:00:00.000Z',
        'Next Billing Date': '2024-06-15T00:00:00.000Z',
    }


class TestMRR:
    def test_mrr_sums_active_only(self):
        df = pd.DataFrame([active_row(mrr=2990), inactive_row(mrr=2990)])
        assert calc_mrr(df)['total'] == 2990

    def test_mrr_by_platform(self):
        df = pd.DataFrame([
            active_row(mrr=2990, platform='iOS'),
            active_row(mrr=9990, platform='Android'),
        ])
        result = calc_mrr(df)
        assert result['by_platform']['iOS'] == 2990
        assert result['by_platform']['Android'] == 9990

    def test_mrr_by_camera(self):
        df = pd.DataFrame([
            active_row(mrr=2990, camera=True),
            active_row(mrr=2990, camera=False),
        ])
        result = calc_mrr(df)
        assert result['by_camera'][True] == 2990
        assert result['by_camera'][False] == 2990


class TestChurn:
    def test_churn_rate_zero_when_all_active(self):
        df = pd.DataFrame([active_row(), active_row()])
        rate = calc_churn_rate(df)
        assert rate['overall'] == 0.0

    def test_churn_rate_50_percent(self):
        df = pd.DataFrame([active_row(), inactive_row()])
        rate = calc_churn_rate(df)
        assert rate['overall'] == 0.5

    def test_churn_by_platform(self):
        df = pd.DataFrame([
            active_row(platform='iOS'),
            inactive_row(platform='iOS'),
            active_row(platform='Android'),
        ])
        result = calc_churn_rate(df)
        assert result['by_platform']['iOS'] == 0.5
        assert result['by_platform']['Android'] == 0.0


class TestCLTV:
    def test_cltv_days_active_users(self):
        df = pd.DataFrame([active_row(days=365), active_row(days=180)])
        result = calc_cltv(df)
        assert result['avg_days_active'] == pytest.approx(272.5)

    def test_cltv_pesos(self):
        df = pd.DataFrame([active_row(mrr=2990, days=365)])
        result = calc_cltv(df)
        expected = round((365 / 30) * 2990)
        assert result['avg_clv_pesos'] == pytest.approx(expected, rel=0.01)


class TestPlatformComparison:
    def test_returns_both_platforms(self):
        df = pd.DataFrame([active_row(platform='iOS'), active_row(platform='Android')])
        result = calc_platform_comparison(df)
        assert 'iOS' in result
        assert 'Android' in result

    def test_platform_mrr(self):
        df = pd.DataFrame([active_row(mrr=2990, platform='iOS')])
        result = calc_platform_comparison(df)
        assert result['iOS']['mrr'] == 2990


class TestCameraImpact:
    def test_camera_reduces_churn(self):
        df = pd.DataFrame([
            active_row(camera=True),
            active_row(camera=True),
            active_row(camera=False),
            inactive_row(camera=False),
        ])
        result = calc_camera_impact(df)
        assert result['with_camera']['churn_rate'] < result['without_camera']['churn_rate']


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
        assert '2m' in result.columns
