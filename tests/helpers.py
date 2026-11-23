# Signing in and out in tests the way the iOS app does: tokens, no cookies


def sign_in(client,email,password):
    """Signs in the way the app does (POST /auth/token) and sends the access token from then on."""
    response=client.post("/auth/token",data={"username":email,"password":password})
    if response.status_code == 200:
        tokens=response.json()
        client.headers["Authorization"]=f"Bearer {tokens['access_token']}"
        client.refresh_token=tokens["refresh_token"]
    return response


def sign_out(client):
    """Ends the session the way the app does (POST /auth/token/revoke) and stops sending the token."""
    response=client.post("/auth/token/revoke",json={"refresh_token":getattr(client,"refresh_token","")})
    client.headers.pop("Authorization",None)
    return response
