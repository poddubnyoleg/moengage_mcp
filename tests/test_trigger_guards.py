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
    _, err, _ = sanitize_trigger_condition(tc)
    assert err is not None
    assert "cancel-on-action" in err


def test_executed_false_in_nested_group_is_refused():
    tc = _delay_trigger(secondary_included_filters={
        "filter_operator": "and",
        "filters": [{
            "filter_operator": "or",
            "filters": [{
                "filter_type": "actions",
                "action_name": "streak_booster_claimed",
                "executed": False,
                "execution": {"type": "atleast", "count": 1},
            }],
        }],
    })
    _, err, _ = sanitize_trigger_condition(tc)
    assert err is not None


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
    out, err, _ = sanitize_trigger_condition(tc)
    assert err is None
    assert out["secondary_included_filters"]["filters"]


def test_empty_secondary_block_is_stripped():
    tc = _delay_trigger(secondary_included_filters={"filter_operator": "and", "filters": []})
    out, err, _ = sanitize_trigger_condition(tc)
    assert err is None
    assert "secondary_included_filters" not in out


def test_nested_empty_secondary_block_is_stripped():
    tc = _delay_trigger(secondary_included_filters={
        "filter_operator": "and",
        "filters": [{"filter_operator": "and", "filters": []}],
    })
    out, err, _ = sanitize_trigger_condition(tc)
    assert err is None
    assert "secondary_included_filters" not in out


def test_malformed_secondary_shapes_do_not_raise():
    for bad in ([], {"filters": True}, {"filters": [None, 3, "x"]}, "junk"):
        out, err, _ = sanitize_trigger_condition(_delay_trigger(secondary_included_filters=bad))
        assert err is None
        assert "secondary_included_filters" not in out


def test_asap_rejected_fields_are_stripped_with_warning():
    tc = _delay_trigger(trigger_delay_type="ASAP")
    out, err, warnings = sanitize_trigger_condition(tc)
    assert err is None
    for key in ("trigger_delay_value", "trigger_relation", "trigger_attr",
                "trigger_delay_granularity"):
        assert key not in out
    assert out["included_filters"]
    assert any("ASAP" in w for w in warnings)


def test_empty_ido_stripped_for_non_intelligent_delay():
    tc = _delay_trigger(intelligent_delay_optimization={})
    out, err, warnings = sanitize_trigger_condition(tc)
    assert err is None
    assert "intelligent_delay_optimization" not in out
    assert any("intelligent_delay_optimization" in w for w in warnings)


def test_populated_ido_kept_for_intelligent_delay():
    tc = _delay_trigger(
        trigger_delay_type="INTELLIGENT_DELAY",
        intelligent_delay_optimization={"min_delay_value": 1},
    )
    out, err, warnings = sanitize_trigger_condition(tc)
    assert err is None
    assert out["intelligent_delay_optimization"] == {"min_delay_value": 1}
    assert not warnings


def test_delay_trigger_is_untouched():
    tc = _delay_trigger()
    out, err, warnings = sanitize_trigger_condition(tc)
    assert err is None
    assert out == tc
    assert not warnings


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


def test_uplift_only_goal_not_flagged():
    data = {"conversion_goal_stats": [{"goal_name": "g", "UPLIFT": 1.2}]}
    assert not _has_countless_goal_stats(data)


def test_search_rejects_archived_status():
    from moengage_mcp.campaigns.tool_impl.search import search_campaigns
    result = search_campaigns(status=["archived"])
    assert result["success"] is False
    assert "include_archive_campaigns" in result["error"]
