
from config import OUT


def make_srt(captions, duration):

    OUT.mkdir(
        parents=True,
        exist_ok=True
    )

    path = OUT / "subtitles_hi.srt"

    # Validate input

    if not isinstance(captions, list) or not captions:
        raise RuntimeError(
            "No Hindi subtitles provided."
        )

    if duration is None or duration <= 0:
        raise RuntimeError(
            "Video duration must be greater than zero."
        )

    # Convert seconds into SRT timestamp

    def stamp(value):

        total_ms = int(round(value * 1000))

        hours, remainder = divmod(
            total_ms,
            3600000
        )

        minutes, remainder = divmod(
            remainder,
            60000
        )

        seconds, milliseconds = divmod(
            remainder,
            1000
        )

        return (
            f"{hours:02}:"
            f"{minutes:02}:"
            f"{seconds:02},"
            f"{milliseconds:03}"
        )

    rows = []

    total_captions = len(captions)

    for index, caption in enumerate(captions):

        if not isinstance(caption, str) or not caption.strip():

            raise RuntimeError(
                f"Hindi subtitle {index + 1} is empty or invalid."
            )

        # Divide the narration duration among captions

        start = duration * index / total_captions
        end = duration * (index + 1) / total_captions

        # Prevent invalid zero-length subtitles

        if end <= start:
            raise RuntimeError(
                f"Invalid subtitle timing at scene {index + 1}."
            )

        rows.extend([
            str(index + 1),
            f"{stamp(start)} --> {stamp(end)}",
            caption.strip(),
            ""
        ])

    # Save subtitles with UTF-8 BOM for Hindi compatibility

    path.write_text(
        "\n".join(rows),
        encoding="utf-8-sig"
    )

    print(
        "\nHindi subtitles generated successfully!",
        flush=True
    )

    print(
        "Total subtitles:",
        total_captions,
        flush=True
    )

    print(
        "Subtitle duration:",
        round(duration, 2),
        "seconds",
        flush=True
    )

    print(
        "Subtitle file:",
        path,
        flush=True
    )

    return path
