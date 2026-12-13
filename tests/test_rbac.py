
from datetime import date

from app.main import password_hasher
from app.models import User, UserRole


def create_test_accounts(db_session):
    admin = User(
        name="Test Admin",
        email="admin@slotsync.local",
        password_hash=password_hasher.hash("Admin@12345"),
        role=UserRole.ADMIN
    )

    student = User(
        name="Test Student",
        email="demo@slotsync.local",
        password_hash=password_hasher.hash("Demo@12345"),
        role=UserRole.USER
    )

    db_session.add_all([admin, student])
    db_session.commit()


def login_as_admin(client):
    response = client.post(
        "/auth/login",
        json={
            "email": "admin@slotsync.local",
            "password": "Admin@12345"
        }
    )
    assert response.status_code == 200


def login_as_student(client):
    response = client.post(
        "/auth/login",
        json={
            "email": "demo@slotsync.local",
            "password": "Demo@12345"
        }
    )
    assert response.status_code == 200


def test_admin_cannot_create_booking(client, db_session):
    create_test_accounts(db_session)
    login_as_admin(client)

    response = client.post(
        "/bookings",
        json={
            "resource_id": 1,
            "booking_date": date.today().isoformat(),
            "start_time": "10:00",
            "end_time": "11:00",
            "purpose": "Admin booking test"
        }
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Student access required."


def test_admin_cannot_access_student_booking_history(client, db_session):
    create_test_accounts(db_session)
    login_as_admin(client)

    response = client.get("/me/bookings")

    assert response.status_code == 403


def test_admin_cannot_cancel_booking(client, db_session):
    create_test_accounts(db_session)
    login_as_admin(client)

    response = client.patch("/bookings/1/cancel")

    assert response.status_code == 403


def test_student_can_access_booking_history(client, db_session):
    create_test_accounts(db_session)
    login_as_student(client)

    response = client.get("/me/bookings")

    assert response.status_code == 200


def test_student_cannot_access_admin_bookings(client, db_session):
    create_test_accounts(db_session)
    login_as_student(client)

    response = client.get("/admin/bookings")

    assert response.status_code == 403
