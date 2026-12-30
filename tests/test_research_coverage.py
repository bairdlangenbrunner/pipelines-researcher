import datetime, os, sys
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from research_coverage import FUELS, plan

H = ['Country'] + [f'{f}: {m}' for f in FUELS.values() for m in ('manual', 'AI-assisted')] + ['Notes', 'LastUpdated']
ROWS = [['intro'], H, ['Canada', 'done'], ['Chad', '', 'done']]
DAY = datetime.date(2026, 12, 27)


def test_sets_ai_column_note_and_date():
    assert plan(ROWS, 'Canada', ['products'], 'in progress', 'Started.', today=DAY) == {'I3': 'in progress', 'L3': 'Started.', 'M3': 46383}


def test_done_is_not_reopened_without_force():
    with pytest.raises(SystemExit):
        plan(ROWS, 'Chad', ['gas'], 'in progress')
    assert plan(ROWS, 'Chad', ['gas'], 'in progress', force=True, today=DAY)['C4'] == 'in progress'


def test_same_value_changes_nothing():
    assert plan(ROWS, 'Chad', ['gas'], 'done') == {}


def test_new_country_gets_a_row():
    assert plan(ROWS, 'Malta', ['crude'], 'done', today=DAY) == {'A5': 'Malta', 'E5': 'done', 'M5': 46383}
