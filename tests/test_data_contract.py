import pandas as pd

from qmsi.data_contract import validate_bars, require_session_id


def sample_bars():
    return pd.DataFrame(
        {
            "timestamp": pd.to_datetime(
                ["2026-12-10T13:00:00Z", "2026-12-10T13:01:00Z"]
            ),
            "symbol": ["WIN", "WIN"],
            "contract": ["WING27", "WING27"],
            "open": [100000, 100005],
            "high": [100010, 100015],
            "low": [99995, 100000],
            "close": [100005, 100010],
            "volume": [120, 98],
        }
    )


def test_valid_bars_are_accepted():
    report = validate_bars(sample_bars())
    assert report.accepted_count == 2
    assert report.rejected_count == 0


def test_duplicate_bar_is_rejected():
    frame = pd.concat([sample_bars(), sample_bars().iloc[[0]]], ignore_index=True)
    report = validate_bars(frame)
    assert report.accepted_count == 2
    assert report.rejected_count == 1
    assert report.rejected.iloc[0]["_reject_reason"] == "duplicate_bar_key"


def test_invalid_ohlc_is_rejected():
    frame = sample_bars()
    frame.loc[0, "high"] = 1
    report = validate_bars(frame)
    assert report.rejected_count == 1
    assert report.rejected.iloc[0]["_reject_reason"] == "ohlc_relationship_invalid"


def test_session_id_is_required():
    try:
        require_session_id(sample_bars())
    except ValueError as exc:
        assert "session_id missing" in str(exc)
    else:
        raise AssertionError("Expected missing session_id to fail")
