
from config import OUT


def make_srt(captions, duration):

    path = OUT / "subtitles_en.srt"

    if not captions:
        raise RuntimeError("No English subtitles provided.")

    def stamp(value):

        ms = int(round((value % 1) * 1000))

        sec = int(value)

        if ms == 1000:
            sec += 1
            ms = 0

        hours, rem = divmod(sec, 3600)

        minutes, seconds = divmod(rem, 60)

        return (
            f"{hours:02}:"
            f"{minutes:02}:"
            f"{seconds:02},"
            f"{ms:03}"
        )

    rows = []

    for index, caption in enumerate(captions):

        start = duration * index / len(captions)

        end = duration * (index + 1) / len(captions)

        rows.extend([
            str(index + 1),
            f"{stamp(start)} --> {stamp(end)}",
            caption,
            ""
        ])

    path.write_text(
        "\n".join(rows),
        encoding="utf-8-sig"
    )

    print("English subtitles generated successfully!")

    return path
