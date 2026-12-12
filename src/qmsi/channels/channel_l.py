"""Location channel L: session-cumulative trade VWAP and price location.

The caller must attest that the supplied stream is complete from session open.
This function cannot detect missing source events or prove feed completeness.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Sequence

from qmsi.market_calendar import CalendarStatus
from qmsi.session import SessionScopedTickEvent
from qmsi.tick_contract import EventAction


@dataclass(frozen=True, slots=True)
class LocationFeatures:
    """Session VWAP and latest-trade location, not a directional forecast."""

    symbol: str
    contract: str
    source_id: str
    session_id: str
    calendar_version: str
    session_open_timestamp: datetime
    first_observed_timestamp: datetime
    end_timestamp: datetime
    continuous_trade_count: int
    excluded_auction_event_count: int
    cumulative_quantity: Decimal
    price_quantity_sum: Decimal
    vwap: Decimal
    last_price: Decimal
    distance_from_vwap: Decimal
    relative_distance_ratio: Decimal
    location: str


def calculate_scoped_location_features(
    events: Sequence[SessionScopedTickEvent],
    *,
    session_stream_complete: bool,
) -> LocationFeatures:
    """Calculate session-cumulative VWAP from all supplied continuous trades.

    session_stream_complete=True is an explicit caller attestation that the
    supplied event stream starts at the session's opening boundary and contains
    every relevant trade through the latest event. It is not independently
    verifiable here. Auction events may be present in the input but are excluded
    from VWAP. The latest event itself must be a CONTINUOUS trade.

    No rolling window is used. The accumulator is session- and contract-scoped.
    """
    if not isinstance(session_stream_complete, bool):
        raise TypeError("session_stream_complete must be bool")
    if not session_stream_complete:
        raise ValueError(
            "session VWAP requires an explicit complete-from-open stream attestation"
        )
    stream = tuple(events)
    if not stream:
        raise ValueError("events cannot be empty")
    if any(not isinstance(item, SessionScopedTickEvent) for item in stream):
        raise TypeError("events must contain SessionScopedTickEvent instances")

    latest = stream[-1]
    if (
        latest.session_id is None
        or latest.calendar_version is None
        or latest.session_open_timestamp is None
        or latest.session_close_timestamp is None
    ):
        raise ValueError("latest event has no complete versioned session scope")
    if latest.segment_status is not CalendarStatus.CONTINUOUS or not latest.segment_id:
        raise ValueError("latest event must belong to a CONTINUOUS trading segment")

    symbol = latest.event.symbol
    contract = latest.event.contract
    source_id = latest.event.source_id
    session_id = latest.session_id
    calendar_version = latest.calendar_version
    session_open = latest.session_open_timestamp
    session_close = latest.session_close_timestamp

    previous = None
    continuous: list[SessionScopedTickEvent] = []
    auction_count = 0

    for item in stream:
        event = item.event
        if event.event_action is not EventAction.TRADE:
            raise ValueError(
                "location VWAP accepts executed TRADE events only; reconcile corrections/cancellations first"
            )
        if (
            item.session_id != session_id
            or item.calendar_version != calendar_version
            or item.session_open_timestamp != session_open
            or item.session_close_timestamp != session_close
            or event.symbol != symbol
            or event.contract != contract
            or event.source_id != source_id
        ):
            raise ValueError(
                "a session VWAP stream cannot mix sessions, calendars, symbols, contracts or sources"
            )
        if event.event_timestamp < session_open or event.event_timestamp >= session_close:
            raise ValueError("event timestamp falls outside its declared session")
        if previous is not None:
            prior = previous.event
            if event.event_timestamp < prior.event_timestamp:
                raise ValueError("events must be ordered by event_timestamp")
            if event.event_timestamp == prior.event_timestamp:
                if prior.sequence_number is None or event.sequence_number is None:
                    raise ValueError(
                        "ambiguous equal-timestamp ordering: both sequence numbers are required"
                    )
                if event.sequence_number <= prior.sequence_number:
                    raise ValueError("sequence_number must increase for equal timestamps")
        previous = item

        if item.segment_status is CalendarStatus.CONTINUOUS:
            if not item.segment_id:
                raise ValueError("CONTINUOUS events require segment_id")
            if item.segment_open_timestamp is None or item.segment_close_timestamp is None:
                raise ValueError("CONTINUOUS events require segment boundaries")
            if not (
                item.segment_open_timestamp <= event.event_timestamp < item.segment_close_timestamp
            ):
                raise ValueError("continuous event falls outside its segment boundaries")
            continuous.append(item)
        elif item.segment_status is CalendarStatus.AUCTION:
            auction_count += 1
        else:
            raise ValueError(
                "session VWAP accepts only CONTINUOUS trades and explicitly classified AUCTION events"
            )

    if not continuous or continuous[-1] is not latest:
        raise ValueError("latest event must be a CONTINUOUS trading event")

    quantity = sum((item.event.quantity for item in continuous), start=Decimal("0"))
    price_quantity = sum(
        (item.event.price * item.event.quantity for item in continuous),
        start=Decimal("0"),
    )
    if quantity <= 0:
        raise ValueError("session cumulative quantity must be positive")

    vwap = price_quantity / quantity
    last_price = latest.event.price
    distance = last_price - vwap
    relative_distance = distance / vwap
    location = "ABOVE" if distance > 0 else "BELOW" if distance < 0 else "AT"

    return LocationFeatures(
        symbol=symbol,
        contract=contract,
        source_id=source_id,
        session_id=session_id,
        calendar_version=calendar_version,
        session_open_timestamp=session_open,
        first_observed_timestamp=continuous[0].event.event_timestamp,
        end_timestamp=latest.event.event_timestamp,
        continuous_trade_count=len(continuous),
        excluded_auction_event_count=auction_count,
        cumulative_quantity=quantity,
        price_quantity_sum=price_quantity,
        vwap=vwap,
        last_price=last_price,
        distance_from_vwap=distance,
        relative_distance_ratio=relative_distance,
        location=location,
    )
