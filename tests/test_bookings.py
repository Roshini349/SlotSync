
from datetime import date, timedelta, time

from app.models import (
    User, Resource, Booking,
    UserRole, ResourceType, BookingStatus
)
from app.main import password_hasher


def create_student(db_session):
    user = User(
        name="Test Student",
        email="booking@test.com",
        password_hash=password_hasher.hash("Student@123"),
        role=UserRole.USER
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def create_resource(db_session):
    resource = Resource(
        name="Booking Test Lab",
        resource_type=ResourceType.LAB,
        capacity=40,
        location="Block A",
        active=True
    )
    db_session.add(resource)
    db_session.commit()
    db_session.refresh(resource)
    return resource


def login_student(client):
    registration = client.post(
        "/auth/register",
        json={
            "name": "Test Student",
            "email": "booking@test.com",
            "password": "Student@123"
        }
    )

    if registration.status_code == 409:
        return client.post(
            "/auth/login",
            json={
                "email": "booking@test.com",
                "password": "Student@123"
            }
        )

    return registration


def test_create_booking(client, db_session):
    resource = create_resource(db_session)
    login_student(client)

    response = client.post(
        "/bookings",
        json={
            "resource_id": resource.id,
            "booking_date": (
                date.today() + timedelta(days=1)
            ).isoformat(),
            "start_time": "09:00:00",
            "end_time": "10:00:00",
            "purpose": "Project discussion"
        }
    )

    assert response.status_code == 200
    assert response.json()["status"] == "PENDING"


def test_unauthenticated_booking_rejected(client, db_session):
    resource = create_resource(db_session)

    response = client.post(
        "/bookings",
        json={
            "resource_id": resource.id,
            "booking_date": (
                date.today() + timedelta(days=1)
            ).isoformat(),
            "start_time": "09:00:00",
            "end_time": "10:00:00",
            "purpose": "Project discussion"
        }
    )

    assert response.status_code == 401


def test_invalid_booking_time_rejected(client, db_session):
    resource = create_resource(db_session)
    login_student(client)

    response = client.post(
        "/bookings",
        json={
            "resource_id": resource.id,
            "booking_date": (
                date.today() + timedelta(days=1)
            ).isoformat(),
            "start_time": "11:00:00",
            "end_time": "10:00:00",
            "purpose": "Project discussion"
        }
    )

    assert response.status_code == 400


def test_overlapping_approved_booking_rejected(client, db_session):
    student = create_student(db_session)
    resource = create_resource(db_session)

    tomorrow = date.today() + timedelta(days=1)

    existing_booking = Booking(
        user_id=student.id,
        resource_id=resource.id,
        booking_date=tomorrow,
        start_time=time(9, 0),
        end_time=time(11, 0),
        purpose="Existing booking",
        status=BookingStatus.APPROVED
    )

    db_session.add(existing_booking)
    db_session.commit()

    login_student(client)

    response = client.post(
        "/bookings",
        json={
            "resource_id": resource.id,
            "booking_date": tomorrow.isoformat(),
            "start_time": "10:00:00",
            "end_time": "12:00:00",
            "purpose": "Overlapping booking"
        }
    )

    assert response.status_code == 409

    suggested_slot = response.json()["detail"]["suggested_slot"]
    assert suggested_slot is not None
    assert suggested_slot["date"] == tomorrow.isoformat()


def test_adjacent_booking_allowed(client, db_session):
    student = create_student(db_session)
    resource = create_resource(db_session)

    tomorrow = date.today() + timedelta(days=1)

    existing_booking = Booking(
        user_id=student.id,
        resource_id=resource.id,
        booking_date=tomorrow,
        start_time=time(9, 0),
        end_time=time(11, 0),
        purpose="Existing booking",
        status=BookingStatus.APPROVED
    )

    db_session.add(existing_booking)
    db_session.commit()

    login_student(client)

    response = client.post(
        "/bookings",
        json={
            "resource_id": resource.id,
            "booking_date": tomorrow.isoformat(),
            "start_time": "11:00:00",
            "end_time": "12:00:00",
            "purpose": "Adjacent booking"
        }
    )

    assert response.status_code == 200
    assert response.json()["status"] == "PENDING"


def test_cancel_own_booking_and_prevent_other_user_access(
    client, db_session
):
    student = create_student(db_session)
    resource = create_resource(db_session)

    booking = Booking(
        user_id=student.id,
        resource_id=resource.id,
        booking_date=date.today() + timedelta(days=1),
        start_time=time(9, 0),
        end_time=time(10, 0),
        purpose="Cancellation test",
        status=BookingStatus.PENDING
    )

    db_session.add(booking)
    db_session.commit()
    db_session.refresh(booking)

    # Log in as another student.
    client.post(
        "/auth/register",
        json={
            "name": "Another Student",
            "email": "another@test.com",
            "password": "Student@123"
        }
    )

    response = client.patch(
        f"/bookings/{booking.id}/cancel"
    )

    assert response.status_code == 404

    # Log in as the original booking owner.
    client.post(
        "/auth/login",
        json={
            "email": "booking@test.com",
            "password": "Student@123"
        }
    )

    response = client.patch(
        f"/bookings/{booking.id}/cancel"
    )

    assert response.status_code == 200
