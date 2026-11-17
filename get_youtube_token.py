
from pathlib import Path
from dotenv import set_key
from google_auth_oauthlib.flow import InstalledAppFlow

BASE_DIR = Path(__file__).resolve().parent

CLIENT_FILE = BASE_DIR / "youtube_client_secret.json"
ENV_FILE = BASE_DIR / ".env"

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly"
]

def main():

    if not CLIENT_FILE.exists():
        raise FileNotFoundError(
            "youtube_client_secret.json not found in project folder."
        )

    print("Opening Google authorization...")

    flow = InstalledAppFlow.from_client_secrets_file(
        str(CLIENT_FILE),
        scopes=SCOPES
    )

    credentials = flow.run_local_server(
        port=0,
        access_type="offline",
        prompt="consent"
    )

    if not credentials.refresh_token:
        raise RuntimeError(
            "Refresh token not received. Try authorizing again."
        )

    set_key(str(ENV_FILE), "YOUTUBE_CLIENT_ID", credentials.client_id)
    set_key(str(ENV_FILE), "YOUTUBE_CLIENT_SECRET", credentials.client_secret)
    set_key(str(ENV_FILE), "YOUTUBE_REFRESH_TOKEN", credentials.refresh_token)
    set_key(str(ENV_FILE), "YOUTUBE_PRIVACY", "private")

    print("\nSUCCESS!")
    print("YouTube credentials saved to .env")
    print("Privacy setting: private")
    print("Do not share your .env file.")

if __name__ == "__main__":
    main()
