
import os
import json
import sys

from dotenv import load_dotenv
from config import OUT

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload


# Future Tech Vision channel ID
EXPECTED_CHANNEL_ID = "UCTTxqqUHlT_1bEBO5LkDorA"

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly"
]


def load_environment():

    load_dotenv()

    required = [
        "YOUTUBE_CLIENT_ID",
        "YOUTUBE_CLIENT_SECRET",
        "YOUTUBE_REFRESH_TOKEN"
    ]

    for key in required:
        if not os.getenv(key):
            raise RuntimeError(
                f"Missing environment variable: {key}"
            )


def authenticate_youtube():

    print("\nAuthenticating YouTube account...")

    credentials = Credentials(
        token=None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
        scopes=SCOPES
    )

    credentials.refresh(Request())

    youtube = build(
        "youtube",
        "v3",
        credentials=credentials
    )

    print("Authentication successful!")

    return youtube


def verify_channel(youtube):

    print("\nVerifying YouTube channel...")

    response = youtube.channels().list(
        part="snippet",
        mine=True
    ).execute()

    channels = response.get("items", [])

    if not channels:
        raise RuntimeError(
            "No YouTube channel found."
        )

    channel = channels[0]

    channel_id = channel["id"]
    channel_name = channel["snippet"]["title"]

    print("Channel name:", channel_name)
    print("Channel ID:", channel_id)

    if channel_id != EXPECTED_CHANNEL_ID:

        raise RuntimeError(
            "Wrong YouTube channel authenticated!\n"
            f"Expected: {EXPECTED_CHANNEL_ID}\n"
            f"Received: {channel_id}"
        )

    print("Correct Future Tech Vision channel verified!")


def load_metadata():

    metadata_file = OUT / "metadata.json"

    if not metadata_file.exists():
        raise FileNotFoundError(
            f"Metadata not found: {metadata_file}"
        )

    with open(
        metadata_file,
        "r",
        encoding="utf-8"
    ) as file:

        metadata = json.load(file)

    required = [
        "title",
        "description",
        "tags"
    ]

    for field in required:

        if field not in metadata:
            raise RuntimeError(
                f"Missing metadata field: {field}"
            )

    return metadata


def upload_video(youtube, metadata):

    video = OUT / "short.mp4"
    thumbnail = OUT / "thumbnail.jpg"

    if not video.exists():
        raise FileNotFoundError(
            f"Video not found: {video}"
        )

    if video.stat().st_size < 100000:
        raise RuntimeError(
            "Video file is too small or invalid."
        )

    privacy = os.getenv(
        "YOUTUBE_PRIVACY",
        "private"
    ).lower()

    if privacy not in (
        "private",
        "unlisted",
        "public"
    ):

        raise RuntimeError(
            "Invalid YOUTUBE_PRIVACY setting."
        )

    body = {
        "snippet": {
            "title": metadata["title"][:100],
            "description": metadata["description"],
            "tags": metadata["tags"][:500],
            "categoryId": metadata.get(
                "categoryId",
                "28"
            )
        },

        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False
        }
    }

    print("\nPreparing video upload...")

    print("Title:", metadata["title"])

    print("Privacy:", privacy)

    print(
        "Video size:",
        round(
            video.stat().st_size / (1024 * 1024),
            2
        ),
        "MB"
    )

    media = MediaFileUpload(
        str(video),
        mimetype="video/mp4",
        chunksize=5 * 1024 * 1024,
        resumable=True
    )

    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media
    )

    response = None

    print("\nUploading video...")

    while response is None:

        status, response = request.next_chunk(num_retries=5)

        if status:

            progress = int(
                status.progress() * 100
            )

            print(
                f"Upload progress: {progress}%"
            )

    video_id = response["id"]

    video_url = (
        f"https://www.youtube.com/watch?v={video_id}"
    )

    print("\nVIDEO UPLOADED SUCCESSFULLY!")

    print("Video ID:", video_id)

    # Thumbnail upload is optional.
    # A thumbnail error must not mark video upload as failed.

    if thumbnail.exists():

        print("\nUploading custom thumbnail...")

        try:

            youtube.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(
                    str(thumbnail),
                    mimetype="image/jpeg"
                )
            ).execute()

            print(
                "Thumbnail uploaded successfully!"
            )

        except Exception as error:

            print(
                "\nThumbnail upload skipped."
            )

            print(
                "Reason:",
                error
            )

            print(
                "Your video is already uploaded."
            )

    else:

        print(
            "\nThumbnail file not found. Skipping thumbnail."
        )

    print("\n================================")
    print("FUTURE TECH VISION UPLOAD COMPLETE")
    print("================================")

    print("Video URL:", video_url)

    print("Privacy:", privacy)

    print("\nOpen your video:")
    print(video_url)

    return video_url


def main():

    print(
        "FUTURE TECH VISION - YOUTUBE UPLOADER"
    )

    print("------------------------------------")

    load_environment()

    youtube = authenticate_youtube()

    verify_channel(youtube)

    metadata = load_metadata()

    upload_video(
        youtube,
        metadata
    )


if __name__ == "__main__":

    try:

        main()

    except Exception as error:

        print("\nUPLOAD FAILED:")

        print(error)

        sys.exit(1)
