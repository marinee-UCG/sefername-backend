import base64

from pydantic import Field,field_validator
from pydantic_settings import BaseSettings,SettingsConfigDict

class Settings(BaseSettings):
    database_url:str
    test_database_url:str | None =None
    # Signs every token: too short and it can be guessed, so the app will not start with one
    secret_key:str=Field(min_length=32)
    algorithm:str="HS256"
    access_token_expire_minutes:int = 30
    # Refresh token: 180 days on the phone (renewed on every refresh), so four months at sea without a
    # connection do not end the session (2026-12-02); one day without "keep me signed in"
    refresh_token_expire_days:int = 180
    session_refresh_expire_days:int = 1
    upload_dir:str="uploads"
    # Uploaded files and sensitive fields (document numbers...) are stored encrypted (AES-256-GCM)
    # with this key: 32 random bytes, base64.
    # Make one with:  python -c "import os,base64;print(base64.urlsafe_b64encode(os.urandom(32)).decode())"
    # Keep a copy somewhere safe and NOT next to the backups: without it nothing encrypted can be read.
    data_encryption_key:str
    # After a key change, the previous keys still decrypt older data (newest first)
    data_encryption_old_keys:list[str]=[]
    max_upload_size_mb:int=10
    user_storage_limit_mb:int=200
    extract_per_hour:int = 10
    #Sign in with google/apple:the appids tokens must be issued for (te token's "aud").
    #Empty list=that button is off.Web and ios have diff.ids so it is a list
    google_client_ids:list[str]=[]
    apple_client_ids:list[str]=[]
    # Apple's rules: when an account is deleted, its "Sign in with Apple" link must be revoked at Apple.
    # Talking to Apple needs these three, from developer.apple.com > Keys (a key with "Sign in with Apple"):
    # the Team ID, the key's ID, and the downloaded .p8 file's text (line breaks may be written as "\n").
    # The private key is a secret: .env only. Empty = links are not revoked (sign-in still works).
    apple_team_id:str|None=None
    apple_key_id:str|None=None
    apple_private_key:str|None=None
    # Swagger (/docs) is handy on the laptop (DOCS_ENABLED=true in its .env); on the server it would show
    # every endpoint to anyone, so it is off unless turned on
    docs_enabled:bool=False
    promotion_service_days:int=900
    news_feed_url:str="https://www.trthaber.com/manset_articles.rss"
    news_refresh_minutes:int=15
    news_count:int=5
    currency_feed_url:str="https://www.tcmb.gov.tr/kurlar/today.xml"
    currency_refresh_minutes:int=60
    currency_codes:list[str]=["USD","EUR","GBP"]
    vessel_data_api:str=""
    registry_searches_per_hour:int=20
    vessel_port_api:str=""
    

    model_config=SettingsConfigDict(env_file=".env")

    @field_validator("data_encryption_key")
    @classmethod
    def check_file_key(cls,value:str) -> str:
        # A wrong key must stop the app at start, not on the first upload
        try:
            raw=base64.urlsafe_b64decode(value)
        except ValueError as exc:
            raise ValueError("DATA_ENCRYPTION_KEY is not valid base64") from exc
        if len(raw)!=32:
            raise ValueError("DATA_ENCRYPTION_KEY must be 32 bytes (base64 of os.urandom(32))")
        return value


settings=Settings()
