from datetime import time

from scheduler import (
    calculate_end_time,
    has_overlap,
    generate_time_slots,
    validate_booking_time
)


# Test whether the appointment end time is calculated correctly.
def test_calculate_end_time():

    result = calculate_end_time(time(9, 0), 30)

    assert result == time(9, 30)


# Test an appointment that continues into the next hour.
def test_end_time_next_hour():

    result = calculate_end_time(time(9, 45), 30)

    assert result == time(10, 15)


# Test whether overlapping appointments are detected.
def test_overlapping_appointments():

    result = has_overlap(
        time(9, 0),
        time(9, 30),
        time(9, 15),
        time(9, 45)
    )

    assert result is True


# Test two appointments that do not overlap.
def test_non_overlapping_appointments():

    result = has_overlap(
        time(9, 0),
        time(9, 30),
        time(10, 0),
        time(10, 30)
    )

    assert result is False


# One appointment can start when another appointment finishes.
def test_adjacent_appointments():

    result = has_overlap(
        time(9, 0),
        time(9, 30),
        time(9, 30),
        time(10, 0)
    )

    assert result is False


# Generate four available 30-minute appointments.
def test_generate_time_slots():

    slots = generate_time_slots(
        time(9, 0),
        time(11, 0),
        30
    )

    assert slots == [
        "09:00",
        "09:30",
        "10:00",
        "10:30"
    ]


# Existing bookings must be excluded from available slots.
def test_exclude_booked_slots():

    bookings = [
        (time(9, 30), time(10, 0))
    ]

    slots = generate_time_slots(
        time(9, 0),
        time(11, 0),
        30,
        bookings
    )

    assert slots == [
        "09:00",
        "10:00",
        "10:30"
    ]


# A booking within working hours should be accepted.
def test_valid_booking_time():

    result = validate_booking_time(
        time(10, 0),
        30
    )

    assert result is True


# A booking outside working hours should be rejected.
def test_invalid_booking_time():

    result = validate_booking_time(
        time(8, 0),
        30
    )

    assert result is False


# A booking must finish before the provider closes.
def test_booking_exceeds_closing_time():

    result = validate_booking_time(
        time(16, 45),
        30
    )

    assert result is False


# Invalid appointment durations must be rejected.
def test_invalid_duration():

    result = validate_booking_time(
        time(10, 0),
        0
    )

    assert result is False