
import json
import os
import re
import time

from difflib import SequenceMatcher
from pathlib import Path
from groq import Groq

from config import DATA


HISTORY_FILE = DATA / "topic_history.json"

MAX_ATTEMPTS = 5
HISTORY_LIMIT = 100


def load_history():

    if not HISTORY_FILE.exists():
        return []

    try:

        history = json.loads(
            HISTORY_FILE.read_text(encoding="utf-8")
        )

        if isinstance(history, list):
            return history

        return []

    except Exception as error:

        print("History loading error:", error)

        return []


def save_history(history):

    DATA.mkdir(
        parents=True,
        exist_ok=True
    )

    HISTORY_FILE.write_text(
        json.dumps(
            history[-HISTORY_LIMIT:],
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )


def normalize_topic(topic):

    topic = topic.lower().strip()

    topic = re.sub(
        r"[^a-z0-9 ]",
        "",
        topic
    )

    topic = re.sub(
        r"\s+",
        " ",
        topic
    )

    return topic


def get_topic_text(item):

    if isinstance(item, dict):
        return str(item.get("topic", ""))

    return str(item)


def is_duplicate(candidate, history):

    candidate_normalized = normalize_topic(candidate)

    for item in history:

        old_topic = normalize_topic(
            get_topic_text(item)
        )

        if not old_topic:
            continue

        # Exact duplicate check

        if candidate_normalized == old_topic:
            return True

        # Similar wording check

        similarity = SequenceMatcher(
            None,
            candidate_normalized,
            old_topic
        ).ratio()

        if similarity >= 0.75:
            return True

    return False


def generate_topic(client, history, attempt):

    recent_topics = [
        get_topic_text(item)
        for item in history[-HISTORY_LIMIT:]
    ]

    prompt = f"""
You are the technology content strategist for
a YouTube Shorts channel called Future Tech Vision.

Generate ONE completely fresh technology video topic.

The channel publishes two videos every day.
Each topic must be different and interesting.

TOPIC REQUIREMENTS:

1. Generate an original topic, not from a predefined list.
2. Explore different areas of technology and science.
3. Topics can include:
   AI, robotics, space, future gadgets, medical technology,
   electric vehicles, engineering, energy, quantum computing,
   inventions, biotechnology, materials science and more.
4. Avoid repeating or closely resembling previous topics.
5. Do not simply reword an older topic.
6. Choose a specific subject that can be explained in
   a 35-45 second educational video.
7. Prefer surprising, fascinating and visually interesting ideas.
8. Choose real technology, scientific research or credible
   emerging innovations.
9. Do not invent fictional scientific discoveries.
10. Avoid generic topics such as "The Future of AI".

PREVIOUSLY USED TOPICS:
{json.dumps(recent_topics, ensure_ascii=False)}

GENERATION ATTEMPT:
{attempt} of {MAX_ATTEMPTS}

Return ONLY valid JSON in this format:

{{
    "category": "Technology category",
    "topic": "A fresh and specific video topic"
}}
"""

    response = client.chat.completions.create(
        model=os.getenv(
            "GROQ_MODEL",
            "openai/gpt-oss-120b"
        ),
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an expert technology researcher "
                    "and creative YouTube topic strategist. "
                    "Return valid JSON only."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=1,
        response_format={
            "type": "json_object"
        }
    )

    content = response.choices[0].message.content

    data = json.loads(content)

    category = str(
        data.get("category", "")
    ).strip()

    topic = str(
        data.get("topic", "")
    ).strip()

    if not category or not topic:
        raise ValueError(
            "Groq returned an empty category or topic."
        )

    if len(topic) < 15 or len(topic) > 180:
        raise ValueError(
            "Generated topic length is invalid."
        )

    return {
        "category": category,
        "topic": topic
    }


def next_topic():

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is missing. "
            "Add it to your .env file or GitHub Secrets."
        )

    client = Groq(
        api_key=api_key
    )

    history = load_history()

    print(
        "\nGenerating a completely new AI technology topic...",
        flush=True
    )

    for attempt in range(1, MAX_ATTEMPTS + 1):

        print(
            f"\nTopic generation attempt {attempt}/{MAX_ATTEMPTS}",
            flush=True
        )

        try:

            result = generate_topic(
                client,
                history,
                attempt
            )

            topic = result["topic"]

            if is_duplicate(topic, history):

                print(
                    "Duplicate or similar topic rejected:",
                    topic,
                    flush=True
                )

                continue

            # Save only after a new topic is accepted.

            history.append({
                "category": result["category"],
                "topic": topic
            })

            save_history(history)

            print(
                "\nNEW TOPIC GENERATED!",
                flush=True
            )

            print(
                "Category:",
                result["category"],
                flush=True
            )

            print(
                "Topic:",
                topic,
                flush=True
            )

            return result

        except Exception as error:

            print(
                f"Attempt {attempt} failed: {error}",
                flush=True
            )

            if attempt < MAX_ATTEMPTS:
                time.sleep(3)

    raise RuntimeError(
        "Could not generate a fresh topic after "
        f"{MAX_ATTEMPTS} attempts. Video generation stopped."
    )
