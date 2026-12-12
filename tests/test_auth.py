
def test_student_registration(client):

    response = client.post(
        "/auth/register",
        json={
            "name": "Test Student",
            "email": "student@test.com",
            "password": "Student@123"
        }
    )

    assert response.status_code == 201
    assert response.json()["user"]["email"] == "student@test.com"
    assert response.json()["user"]["role"] == "USER"


def test_duplicate_registration(client):

    user_data = {
        "name": "Test Student",
        "email": "student@test.com",
        "password": "Student@123"
    }

    client.post("/auth/register", json=user_data)

    response = client.post(
        "/auth/register",
        json=user_data
    )

    assert response.status_code == 409


def test_login_and_logout(client):

    client.post(
        "/auth/register",
        json={
            "name": "Test Student",
            "email": "student@test.com",
            "password": "Student@123"
        }
    )

    client.post("/auth/logout")

    login_response = client.post(
        "/auth/login",
        json={
            "email": "student@test.com",
            "password": "Student@123"
        }
    )

    assert login_response.status_code == 200

    me_response = client.get("/auth/me")

    assert me_response.status_code == 200
    assert me_response.json()["email"] == "student@test.com"

    logout_response = client.post("/auth/logout")

    assert logout_response.status_code == 200

    me_response = client.get("/auth/me")

    assert me_response.status_code == 401
