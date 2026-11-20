import pytest



def voyage_json(contract_id:int,from_port,to_port,cosp_at:str,eosp_at:str |None = None):
    return {
        "contract_id":contract_id,
        "from_port_id":from_port.id,
        "to_port_id":to_port.id,
        "cosp_at":cosp_at,
        "eosp_at":eosp_at
    }



@pytest.fixture
def contract_id(auth_client):
    active_contract=auth_client.post("/contracts",json={"company":"Blue Line","rank":"Second Engineer","start_date":"2025-03-01","vessel":{"name":"MV AEGEAN"}})

    assert active_contract.status_code == 201
    active_contract_id=active_contract.json()["id"]

    return active_contract_id


def test_create_voyage(auth_client,contract_id,ports):
    voyage=auth_client.post("/voyages",json=voyage_json(contract_id,ports["istanbul"],ports["mersin"],"2025-04-01T08:00:00+00:00","2025-04-04T08:00:00+00:00"))

    assert voyage.status_code == 201

    data=voyage.json()

    assert data["from_port"]["name"] =="Istanbul"
    assert data["is_active"] == False
    assert data["distance_nm"] > 0

@pytest.mark.parametrize(
    "from_key,to_key,cosp,eosp,message",
    [
        ("istanbul","istanbul","2025-04-01T08:00:00+00:00", "2025-04-04T08:00:00+00:00", "Departure and arrival ports must be different"),
        ("istanbul","mersin","2025-02-01T08:00:00+00:00","2025-02-04T08:00:00+00:00","COSP cannot be before the contract start date."),
        ("istanbul","mersin","2025-04-04T08:00:00+00:00","2025-04-01T08:00:00+00:00","EOSP must be after COSP") 
    ],
)
def test_invalid_voyage_is_rejected(auth_client,contract_id,ports,from_key,to_key,cosp,eosp,message):
    voyage=voyage_json(contract_id,ports[from_key],ports[to_key],cosp,eosp)
    response=auth_client.post("/voyages",json=voyage)

    assert response.status_code== 422
    assert response.json()["detail"] == message

def test_only_one_active_voyage(auth_client,contract_id,ports):
    voyage=auth_client.post("/voyages",json=voyage_json(contract_id,ports["istanbul"],ports["mersin"],"2025-04-01T08:00:00+00:00"))

    assert voyage.status_code == 201

    voyage2=auth_client.post("/voyages",json=voyage_json(contract_id,ports["istanbul"],ports["mersin"],"2025-04-03T08:00:00+00:00"))

    assert voyage2.status_code == 409

def test_eosp_ends_voyage_once(auth_client,contract_id,ports):
    voyage=auth_client.post("/voyages",json=voyage_json(contract_id,ports["istanbul"],ports["mersin"],"2025-03-01T08:00:00+00:00"))
    assert voyage.status_code == 201
    voyage_id=voyage.json()["id"]

    first=auth_client.post(f"/voyages/{voyage_id}/eosp",json={"eosp_at":"2025-04-04T08:00:00+00:00"})
    assert first.status_code == 200
    assert first.json()["is_active"] == False
    second=auth_client.post(f"/voyages/{voyage_id}/eosp",json={"eosp_at":"2025-04-04T08:00:00+00:00"})

    assert second.status_code == 409
    assert second.json()["detail"] == "This voyage has already ended."

def test_cannot_add_voyage_to_another_users_contract(auth_client,contract_id,ports):
    logout=auth_client.post("/auth/logout")
    assert logout.status_code == 204
    register=auth_client.post("/auth/register",json={"email":"intruder@example.com","password":"intruder1234"})
    assert register.status_code == 201
    login=auth_client.post("/auth/login",data={"username":"intruder@example.com","password":"intruder1234"})
    assert login.status_code == 204

    intruder_voyage=auth_client.post("/voyages",json=voyage_json(contract_id,ports["istanbul"],ports["mersin"],"2025-05-03T08:00:00+00:00"))
    assert intruder_voyage.status_code == 404
    assert intruder_voyage.json()["detail"] =="Contract not found"



