import pytest

from app.services.weather import Weather

@pytest.fixture(autouse=True)
def fake_weather(monkeypatch):
    def fake(lat,lon,at):
        return Weather(wind_bft=5,wind_dir_deg=270,wave_m=1.5)
    monkeypatch.setattr("app.routers.noon_reports.noon_weather",fake)

@pytest.fixture
def voyage_id(auth_client,ports):
    contract=auth_client.post("/contracts",json={"company":"Blue Line","rank":"Second Engineer","start_date":"2025-03-01","end_date":None,"vessel":{"name":"MV AEGEAN"}})
    assert contract.status_code == 201
    contract_id=contract.json()["id"]
    voyage=auth_client.post("/voyages",json={
        "contract_id":contract_id,
        "from_port_id":ports["istanbul"].id,
        "to_port_id":ports["mersin"].id,
        "cosp_at":"2025-04-01T08:00:00+00:00",
        "eosp_at":"2025-04-05T08:00:00+00:00"})
    assert voyage.status_code == 201
    voyage_id=voyage.json()["id"]
    return voyage_id

def test_create_noon_report(auth_client,voyage_id):
    noon=auth_client.post(f"/voyages/{voyage_id}/noon-reports",json={"recorded_at":"2025-04-02T09:00:00+00:00","lat":39.5,"lon":25.8,"note":"Calm sea"})
    assert noon.status_code == 201
    noon_data=noon.json()
    assert noon_data["wind_bft"] == 5
    assert noon_data["wind_dir_deg"] == 270
    assert noon_data["distance_nm"] > 0

def test_one_noon_per_day(auth_client,voyage_id):
    noon=auth_client.post(f"/voyages/{voyage_id}/noon-reports",json={"recorded_at":"2025-04-02T09:00:00+00:00","lat":39.5,"lon":25.8,"note":"Calm sea"})
    assert noon.status_code == 201
    noon2=auth_client.post(f"/voyages/{voyage_id}/noon-reports",json={"recorded_at":"2025-04-02T09:15:00+00:00","lat":38.9,"lon":26.0,"note":"Calm"})
    assert noon2.status_code == 409
    assert noon2.json()["detail"] == "There is already a noon report for this day. Edit it instead"

@pytest.mark.parametrize(
    "recorded_at,message",
    [ 
    ("2025-04-01T07:00:00+00:00", "Noon report cannot be before COSP"),
    ("2025-04-05T09:00:00+00:00", "Noon report cannot be after EOSP"),
    ],
)
def test_noon_must_be_inside_voyage(auth_client,voyage_id,recorded_at,message):
    noon1=auth_client.post(f"/voyages/{voyage_id}/noon-reports",json={"recorded_at":recorded_at,"lat":39.5,"lon":26.0,"note":"Calm"})
    assert noon1.status_code == 422
    assert noon1.json()["detail"] == message
    

def test_distance_is_from_previous_noon(auth_client,voyage_id):
    noon1=auth_client.post(f"/voyages/{voyage_id}/noon-reports",json={"recorded_at":"2025-04-02T09:00:00+00:00","lat":39.5,"lon":25.8,"note":"Calm"})
    assert noon1.status_code == 201
    noon2=auth_client.post(f"/voyages/{voyage_id}/noon-reports",json={"recorded_at":"2025-04-03T09:00:00+00:00","lat":37.5,"lon":26.5,"note":"Calm"})
    assert noon2.status_code == 201
    reports=auth_client.get(f"/voyages/{voyage_id}/noon-reports")
    data=reports.json()
    assert len(data) == 2
    assert data[0]["distance_nm"] == pytest.approx(171.2,abs=0.5)
    assert data[1]["distance_nm"] == pytest.approx(124.5,abs=0.5)

def test_cannot_touch_another_users_voyage(auth_client,voyage_id):
    logout=auth_client.post("/auth/logout")
    assert logout.status_code == 204
    register=auth_client.post("/auth/register",json={"email":"intruder@example.com","password":"intruder1234"})
    assert register.status_code == 201
    login=auth_client.post("/auth/login",data={"username":"intruder@example.com","password":"intruder1234"})
    assert login.status_code == 204
    intruder_noon=auth_client.post(f"voyages/{voyage_id}/noon-reports",json={"recorded_at":"2025-04-02T09:00:00+00:00","lat":39.5,"lon":25.8,"note":"Calm"})
    assert intruder_noon.status_code == 404
    assert intruder_noon.json()["detail"] =="No voyage found"
    intruder_get=auth_client.get(f"/voyages/{voyage_id}/noon-reports")
    assert intruder_get.status_code == 404

