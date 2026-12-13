"""
SlotWise Scheduling Library

This contains reusable functions for appointment
time calculations, availability generation and conflict
detection.

"""

from datetime import datetime, date, time, timedelta


# Default provider working hours.
OPENING_TIME = time(9, 0)
CLOSING_TIME = time(17, 0)


def calculate_end_time(start_time, duration_minutes):
    """
    Calculate the finishing time of an appointment.

    Example:
    Start: 09:00
    Duration: 30 minutes
    End: 09:30
    """

    # Reject invalid appointment durations.
    if duration_minutes <= 0:
        raise ValueError("Duration must be greater than zero.")

    # Combine the time with a date so minutes can be added.
    start = datetime.combine(date.today(), start_time)

    end = start + timedelta(minutes=duration_minutes)

    # SlotWise does not support overnight appointments.
    if end.date() != start.date():
        raise ValueError("Overnight appointments are not supported.")

    return end.time()


def has_overlap(start_one, end_one, start_two, end_two):
    
    # Check whether two appointments overlap.

    # Returns True when a time conflict exists.
    # Returns False when the appointments are separate.
   

    return start_one < end_two and end_one > start_two


def validate_booking_time(
    start_time,
    duration_minutes,
    opening_time=OPENING_TIME,
    closing_time=CLOSING_TIME
):
   
   # Check that an appointment starts and finishes
   # within the provider's working hours.  
    

    # Reject invalid service durations.
    if duration_minutes <= 0:
        return False

    try:

        end_time = calculate_end_time(
            start_time,
            duration_minutes
        )

    except ValueError:
        return False

    # Both the start and end must be within working hours.
    return (
        start_time >= opening_time
        and start_time < closing_time
        and end_time <= closing_time
    )


def generate_time_slots(
    opening_time,
    closing_time,
    duration_minutes,
    existing_bookings=None
):
    
   # Generate available appointment times.
    # Any conflicting time slots are excluded.
    

    # Prevent invalid durations and infinite loops.
    if duration_minutes <= 0:
        raise ValueError("Duration must be greater than zero.")

    if opening_time >= closing_time:
        raise ValueError("Invalid working hours.")

    # Use an empty list when no bookings exist.
    if existing_bookings is None:
        existing_bookings = []

    available_slots = []

    # Convert working hours into datetime objects.
    current = datetime.combine(
        date.today(),
        opening_time
    )

    closing = datetime.combine(
        date.today(),
        closing_time
    )

    duration = timedelta(minutes=duration_minutes)

    # Continue until another full appointment cannot fit.
    while current + duration <= closing:

        slot_start = current.time()

        slot_end = (current + duration).time()

        # Check the proposed slot against existing bookings.
        conflict = any(
            has_overlap(
                slot_start,
                slot_end,
                booked_start,
                booked_end
            )
            for booked_start, booked_end in existing_bookings
        )

        # Only include slots without conflicts.
        if not conflict:

            available_slots.append(
                slot_start.strftime("%H:%M")
            )

        # Move forward by the service duration.
        current += duration

    return available_slots