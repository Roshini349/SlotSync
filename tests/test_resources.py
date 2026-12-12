
from app.models import Resource, ResourceType


def test_get_resources(client, db_session):

    resource = Resource(
        name="Test Computer Lab",
        resource_type=ResourceType.LAB,
        capacity=40,
        location="Block A",
        active=True
    )

    db_session.add(resource)
    db_session.commit()

    response = client.get("/resources")

    assert response.status_code == 200

    resources = response.json()

    assert len(resources) == 1
    assert resources[0]["name"] == "Test Computer Lab"
    assert resources[0]["capacity"] == 40
