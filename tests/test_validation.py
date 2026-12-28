from pathlib import Path
import sys

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'validation'))
import forecast as F
import inventory as I
from inputs import NAMES
from run_pipeline import analyze
import uci


def test_holdout_cannot_choose_winner():
    rows = pd.DataFrame(dict(fold=[0, 0, 1, 1], product_id=1, actual=[10,10,11,11],
                             model=['ets','snaive_wk']*2, forecast=[10,11,50,11]))
    assert F.select_model(rows)[0] == 'ets'
    rows.loc[rows.fold == 1, 'actual'] = 50
    assert F.select_model(rows)[0] == 'ets'
    rows.loc[rows.fold == 0, 'actual'] = 0
    assert F.select_model(rows)[0] == 'snaive_wk'
    with pytest.raises(ValueError):
        I.pb_prev_sigma(rows, 0)


def test_unit_weighted_fill():
    df = pd.DataFrame(dict(policy='baseline', units_sold=[1000,0],
                           units_lost=[0,10], fill_rate=[100,0], stockout_days=0,
                           avg_inventory=0, holding_cost=0, ordering_cost=0,
                           stockout_cost=0, total_cost=0))
    row = I.tradeoff_table(df).iloc[0]
    assert row.fill_rate == 50 and row.unit_fill_pct == 99.01
    df[['units_sold','units_lost']] = 0
    assert pd.isna(I.tradeoff_table(df).unit_fill_pct.iloc[0])


def test_sample_decision_and_holdout():
    result = analyze({n: ROOT/'example'/f'{n}.csv' for n in NAMES})
    assert result['run_details'].selected.item() == 'snaive_wk'
    assert result['backtest_predictions'].date.nunique() == 84
    assert set(result['backtest_predictions'].fold) == {1,2,3}
    assert result['forecasts'].forecast.sum() == pytest.approx(3014.5)
    assert result['impact_summary'].optimized_total_cost.item() == pytest.approx(6966.58)
    tea = result['inventory_recommendations'].set_index('product_id').loc[1]
    assert tea.reorder_point == 87.08 and tea.status == 'Healthy'
    expected = {'lightgbm':10.178475, 'ets':10.343287, 'snaive_wk':9.957222}
    assert result['model_metrics'].set_index('model').WAPE.to_dict() == pytest.approx(expected, abs=.01)


def test_real_data_reproduction():
    expected = pd.read_csv(ROOT/'validation'/'metrics.csv').set_index('model')
    observed = uci.validate().set_index('model')
    assert observed.index.tolist() == expected.index.tolist()
    assert observed.selected.equals(expected.selected)
    for metric in ['WAPE', 'selection_WAPE']:
        assert observed[metric].to_dict() == pytest.approx(expected[metric].to_dict(), abs=.01)
