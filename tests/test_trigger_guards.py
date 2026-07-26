"""Unit tests for sanitize_trigger_condition and the stats empty-goal hint."""

from moengage_mcp.campaigns.tool_impl._builders import sanitize_trigger_condition
from moengage_mcp.campaigns.tool_impl.stats import _has_countless_goal_stats


def _delay_trigger(**overrides):
    tc = {
        "included_filters": {
            "filter_operator": "and",
            "filters": [{
                "filter_type": "actions",
                "action_name": "streak_continue",
                "executed": True,
                "execution": {"type": "atleast", "count": 1},
            }],
        },
        "trigger_delay_type": "DELAY",
        "trigger_delay_value": 24,
        "trigger_delay_granularity": "HOURS",
        "trigger_relation": "AFTER",
        "trigger_attr": "If Action",
    }
    tc.update(overrides)
    return tc


def test_executed_false_secondary_is_refused():
    tc = _delay_trigger(secondary_included_filters={
        "filter_operator": "and",
        "filters": [{
            "filter_type": "actions",
            "action_name": "streak_booster_claimed",
            "executed": False,
            "execution": {"type": "atleast", "count": 1},
        }],
    })
    _, err = sanitize_trigger_condition(tc)
    assert err is not None
    assert "cancel-on-action" in err


def test_executed_true_secondary_passes():
    tc = _delay_trigger(secondary_included_filters={
        "filter_operator": "and",
        "filters": [{
            "filter_type": "actions",
            "action_name": "purchase",
            "executed": True,
            "execution": {"type": "atleast", "count": 1},
        }],
    })
    out, err = sanitize_trigger_condition(tc)
    assert err is None
    assert out["secondary_included_filters"]["filters"]


def test_empty_secondary_block_is_stripped():
    tc = _delay_trigger(secondary_included_filters={"filter_operator": "and", "filters": []})
    out, err = sanitize_trigger_condition(tc)
    assert err is None
    assert "secondary_included_filters" not in out


def test_asap_rejected_fields_are_stripped():
    tc = _delay_trigger(trigger_delay_type="ASAP")
    out, err = sanitize_trigger_condition(tc)
    assert err is None
    for key in ("trigger_delay_value", "trigger_relation", "trigger_attr",
                "trigger_delay_granularity"):
        assert key not in out
    assert out["included_filters"]


def test_delay_trigger_is_untouched():
    tc = _delay_trigger()
    out, err = sanitize_trigger_condition(tc)
    assert err is None
    assert out == tc


def test_countless_goal_stats_detected():
    data = {"cmp1": [{"platforms": {"ANDROID": {
        "conversion_goal_stats": [{"goal_name": "streak_continue"}],
    }}}]}
    assert _has_countless_goal_stats(data)


def test_populated_goal_stats_not_flagged():
    data = {"cmp1": [{"platforms": {"ANDROID": {
        "conversion_goal_stats": [{"goal_name": "streak_continue", "total": 10,
                                   "unique": 8, "cvr": 61.5}],
    }}}]}
    assert not _has_countless_goal_stats(data)
