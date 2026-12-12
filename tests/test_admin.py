
from datetime import date, timedelta, time

from app.models import (
    User, Resource, Booking,
    UserRole, ResourceType, BookingStatus
)
from app.main import password_hasher


def create_admin(db_session):
    admin = User(
        name="Test Admin",
        email="admin@test.com",
        password_hash=password_hasher.hash("Admin@123"),
        role=UserRole.ADMIN
    )

    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)

    return admin


def create_student(db_session):
    student = User(
        name="Test Student",
        email="student@test.com",
        password_hash=password_hasher.hash("Student@123"),
        role=UserRole.USER
    )

    db_session.add(student)
    db_session.commit()
    db_session.refresh(student)

    return student


def create_resource(db_session):
    resource = Resource(
        name="Admin Test Lab",
        resource_type=ResourceType.LAB,
        capacity=40,
        location="Block A",
        active=True
    )

    db_session.add(resource)
    db_session.commit()
    db_session.refresh(resource)

    return resource


def create_pending_booking(db_session, student, resource):
    booking = Booking(
        user_id=student.id,
        resource_id=resource.id,
        booking_date=date.today() + timedelta(days=1),
        start_time=time(9, 0),
        end_time=time(10, 0),
        purpose="Admin testing",
        status=BookingStatus.PENDING
    )

    db_session.add(booking)
    db_session.commit()
    db_session.refresh(booking)

    return booking


def login_admin(client):
    return client.post(
        "/auth/login",
        json={
            "email": "admin@test.com",
            "password": "Admin@123"
        }
    )


def test_student_cannot_access_admin_bookings(
    client, db_session
):
    create_student(db_session)

    client.post(
        "/auth/login",
        json={
            "email": "student@test.com",
            "password": "Student@123"
        }
    )

    response = client.get("/admin/bookings")

    assert response.status_code == 403


def test_admin_can_approve_booking(client, db_session):
    admin = create_admin(db_session)
    student = create_student(db_session)
    resource = create_resource(db_session)

    booking = create_pending_booking(
        db_session, student, resource
    )

    login_response = login_admin(client)
    assert login_response.status_code == 200

    response = client.patch(
        f"/admin/bookings/{booking.id}/approve"
    )

    assert response.status_code == 200

    db_session.refresh(booking)

    assert booking.status == BookingStatus.APPROVED


def test_admin_can_reject_booking(client, db_session):
    admin = create_admin(db_session)
    student = create_student(db_session)
    resource = create_resource(db_session)

    booking = create_pending_booking(
        db_session, student, resource
    )

    login_response = login_admin(client)
    assert login_response.status_code == 200

    response = client.patch(
        f"/admin/bookings/{booking.id}/reject"
    )

    assert response.status_code == 200

    db_session.refresh(booking)

    assert booking.status == BookingStatus.REJECTED
