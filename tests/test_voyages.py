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
