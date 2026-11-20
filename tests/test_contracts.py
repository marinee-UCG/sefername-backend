import pytest
from datetime import date,timedelta

def contract_json(start_date:str,end_date:str | None = None) ->dict:
    return{
        "company":"Blue Line",
        "rank":"Second Engineer",
        "start_date":start_date,
        "end_date":end_date,
        "vessel":{"name":"MV AEGEAN"}
    }




def test_create_contract(auth_client):
    response=auth_client.post("/contracts",json={"company":"Blue Line","rank":"Second Eng","start_date":"2025-03-01","end_date":"2025-09-01","vessel":{"name":"MV AEGEAN"}})

    
    assert response.status_code==201
    data=response.json()
    assert data["vessel"]["name"] == "MV AEGEAN"
    assert data["end_date"] == "2025-09-01"

def test_list_contracts(auth_client):
    auth_client.post("/contracts",json={"company":"Blue Line","rank":"Second Eng","start_date":"2025-03-01","end_date":"2025-09-01","vessel":{"name":"MV AEGEAN"}})
    response=auth_client.get("/contracts")
    assert response.status_code == 200


    contracts=response.json()

    assert len(contracts) == 1
    assert contracts[0]["company"] == "Blue Line"

def test_only_one_active_contract(auth_client):
    auth_client.post("/contracts",json=contract_json("2026-06-01"))
    response=auth_client.post("/contracts",json=contract_json("2026-06-01"))

    assert response.status_code == 409
    assert response.json()["detail"] == "You already have an active contract. Please complete it first."

def test_end_date_must_be_after_start(auth_client):

    response=auth_client.post("/contracts",json=contract_json("2025-09-01","2025-03-01"))

    assert response.status_code == 422

def test_sign_on_cannot_be_in_future(auth_client):

    future=date.today() + timedelta(days=10)

    response=auth_client.post("/contracts",json=contract_json(future.isoformat()))

    assert response.status_code == 422
    assert response.json()["detail"] == "Sign-on date cannot be in the future"

def test_contracts_cannot_overlap(auth_client):
    first=auth_client.post("/contracts",json=contract_json("2025-03-01","2025-09-01"))
    response=auth_client.post("/contracts",json=contract_json("2025-06-01","2025-12-01"))

    assert response.status_code == 409
    assert "overlap" in response.json()["detail"]

def test_same_day_handover_is_allowed(auth_client):
    first=auth_client.post("/contracts",json=contract_json("2025-03-01","2025-09-01"))
    response=auth_client.post("/contracts",json=contract_json("2025-09-01","2025-12-01"))

    assert response.status_code == 201

def test_cannot_touch_another_users_contract(auth_client):
    created=auth_client.post("/contracts",json=contract_json("2025-03-01","2025-09-01"))
    assert created.status_code == 201
    contract_id=created.json()["id"]

    logout=auth_client.post("/auth/logout")
    assert logout.status_code == 204
    auth_client.post("/auth/register",json={"email":"intruder@example.com","password":"secret123456"})
    auth_client.post("/auth/login",data={"username":"intruder@example.com","password":"secret123456"})
    response1=auth_client.get(f"/contracts/{contract_id}")
    response2=auth_client.patch(f"/contracts/{contract_id}",json={"company":"Hacked"}) 
    response3=auth_client.delete(f"/contracts/{contract_id}") 

    assert response1.status_code == 404
    assert response2.status_code == 404
    assert response3.status_code == 404

    auth_client.post("/auth/logout")
    auth_client.post("/auth/login",data={"username":"sailor@example.com","password":"secret123"})
    again=auth_client.get("/contracts")

    assert len(again.json()) == 1
    assert again.json()[0]["company"] == "Blue Line"

def test_delete_contract(auth_client):
    contract=auth_client.post("/contracts",json=contract_json("2025-06-01","2025-11-05"))

    assert contract.status_code == 201

    contract_id=contract.json()["id"]

    delete=auth_client.delete(f"/contracts/{contract_id}")

    assert delete.status_code == 204

    after_delete=auth_client.get("/contracts")

    assert len(after_delete.json()) == 0

    null_get=auth_client.get(f"/contracts/{contract_id}")

    assert null_get.status_code == 404

def test_contract_with_voyage_cannot_be_deleted(auth_client,ports):
    finished_contract=auth_client.post("/contracts",json=contract_json("2025-03-01","2025-09-01"))

    assert finished_contract.status_code == 201
    finished_contract_id=finished_contract.json()["id"]

    voyage=auth_client.post("/voyages",json={"contract_id":finished_contract_id,"from_port_id":ports["istanbul"].id,"to_port_id":ports["mersin"].id,"cosp_at":"2025-04-01T08:00:00+00:00","eosp_at":"2025-04-04T08:00:00+00:00"})

    assert voyage.status_code == 201

    delete_response=auth_client.delete(f"/contracts/{finished_contract_id}")
    assert delete_response.status_code == 409
    assert delete_response.json()["detail"] == "This contract has voyages.Delete them first"


