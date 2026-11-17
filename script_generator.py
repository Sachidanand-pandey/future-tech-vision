
import json
import re
import requests

from config import GROQ_KEY, GROQ_MODEL


def ask_groq(messages, temperature=0.5):

    if not GROQ_KEY:
        raise RuntimeError(
            "GROQ_API_KEY is missing. Add it to your .env file."
        )

    url = "https://api.groq.com/openai/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {GROQ_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": GROQ_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_completion_tokens": 4000,
        "reasoning_effort": "low",
        "include_reasoning": False,
        "response_format": {
            "type": "json_object"
        }
    }

    try:
        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=120
        )

    except requests.exceptions.Timeout:
        raise RuntimeError("Groq API request timed out.")

    except requests.exceptions.RequestException as error:
        raise RuntimeError(f"Groq connection failed: {error}")

    if response.status_code != 200:
        raise RuntimeError(
            f"Groq error {response.status_code}: "
            f"{response.text[:1500]}"
        )

    try:
        result = response.json()
    except ValueError:
        raise RuntimeError("Groq returned an invalid API response.")

    choices = result.get("choices", [])

    if not choices:
        raise RuntimeError(
            f"Groq returned no choices: {str(result)[:1500]}"
        )

    content = choices[0].get("message", {}).get("content")

    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("Groq returned empty content.")

    content = content.strip()

    content = re.sub(
        r"^```(?:json)?\s*",
        "",
        content,
        flags=re.IGNORECASE
    )

    content = re.sub(r"\s*```$", "", content)

    try:
        data = json.loads(content)
    except json.JSONDecodeError as error:
        raise RuntimeError(
            f"Groq returned invalid JSON: {error}\n"
            f"{content[:2000]}"
        )

    if not isinstance(data, dict):
        raise RuntimeError("Groq response must be a JSON object.")

    return data


def make_script(topic):

    topic_name = topic["topic"]

    prompt = f"""
Create an engaging YouTube Short about:

{topic_name}

VIDEO REQUIREMENTS:

1. Duration: 35 to 45 seconds.
2. Narration language: Natural Hindi.
3. Subtitle language: English.
4. Video title: English.
5. Video description: English.
6. Visual style: Ultra-realistic cinematic 3D documentary.
7. Format: Vertical 9:16.
8. Audience: General technology audience.
9. Start with a powerful curiosity hook.

NARRATION REQUIREMENTS:

- Write the complete narration in natural Hindi.
- Use Devanagari script.
- Target 75 to 90 Hindi words.
- Make it conversational and easy to understand.
- Explain technical concepts in simple Hindi.
- Avoid unnecessary English words.
- Use English technical terms only when commonly used.
- End with an interesting conclusion or question.

SUBTITLE REQUIREMENTS:

- Every subtitle must be in English.
- Translate the corresponding Hindi narration naturally.
- Keep subtitles short and easy to read.
- Each subtitle must match its scene narration.

RETURN EXACTLY ONE VALID JSON OBJECT:

{{
    "title": "English title, maximum 65 characters",
    "description": "Interesting English description",
    "tags": [
        "technology",
        "future",
        "gadgets"
    ],
    "narration_hi": "Complete Hindi narration in Devanagari",
    "fact_note": "Explain established facts and uncertain claims",
    "scenes": [
        {{
            "visual_prompt": "Detailed cinematic 3D visual prompt",
            "caption_en": "English subtitle for this scene",
            "narration_line_hi": "Hindi narration for this scene"
        }}
    ]
}}

SCENE REQUIREMENTS:

- Generate EXACTLY 5 scenes.
- Do not generate 4, 6, 7 or any other number.
- Each scene must contain:
  visual_prompt
  caption_en
  narration_line_hi

VISUAL PROMPT REQUIREMENTS:

- Ultra-realistic cinematic 3D documentary style.
- Vertical 9:16 composition.
- Distinct visuals for every scene.
- Professional cinematic lighting.
- Detailed realistic environments.
- Realistic materials and textures.
- No text.
- No logos.
- No watermark.
- Show clear visual action or movement in each scene.

FACT CHECKING:

- Do not invent specifications.
- Do not invent dates.
- Do not invent statistics.
- Do not invent company announcements.
- Distinguish existing technology from future concepts.
- Use may or could for uncertain claims.

IMPORTANT:

- Use double quotes in JSON.
- No trailing commas.
- No Markdown.
- No explanations outside JSON.
- Return valid JSON only.
- EXACTLY 5 scenes.
"""

    messages = [
        {
            "role": "system",
            "content": (
                "You are a professional Hindi technology journalist "
                "and YouTube Shorts scriptwriter. "
                "Write natural Hindi narration in Devanagari "
                "with accurate, concise English subtitles. "
                "Generate engaging and factually responsible content. "
                "Always return valid JSON containing exactly five scenes."
            )
        },
        {
            "role": "user",
            "content": prompt
        }
    ]

    print("\nGenerating Hindi technology script using Groq...")

    data = ask_groq(messages, temperature=0.5)

    required_fields = [
        "title",
        "description",
        "tags",
        "narration_hi",
        "fact_note",
        "scenes"
    ]

    for field in required_fields:
        if field not in data:
            raise RuntimeError(
                f"Generated script is missing field: {field}"
            )

    if not isinstance(data["scenes"], list):
        raise RuntimeError("Scenes must be a list.")

    # Handle Groq returning more than five scenes.
    if len(data["scenes"]) < 5:
        raise RuntimeError(
            f"Expected at least 5 scenes, received {len(data['scenes'])}."
        )

    if len(data["scenes"]) > 5:
        print(
            f"Groq generated {len(data['scenes'])} scenes. "
            "Keeping the first 5."
        )
        data["scenes"] = data["scenes"][:5]

    # Validate all five scenes.
    for index, scene in enumerate(data["scenes"]):

        if not isinstance(scene, dict):
            raise RuntimeError(
                f"Scene {index + 1} must be a JSON object."
            )

        for field in [
            "visual_prompt",
            "caption_en",
            "narration_line_hi"
        ]:

            value = scene.get(field)

            if not isinstance(value, str) or not value.strip():
                raise RuntimeError(
                    f"Scene {index + 1} is missing {field}."
                )

    narration = data["narration_hi"]

    if not isinstance(narration, str) or not narration.strip():
        raise RuntimeError("Hindi narration is empty.")

    word_count = len(narration.split())

    if word_count < 60:
        raise RuntimeError(
            f"Hindi narration is too short: {word_count} words."
        )

    if not isinstance(data["tags"], list):
        raise RuntimeError("Tags must be a list.")

    print("\nHindi script generated successfully!")
    print("Title:", data["title"])
    print("Hindi narration words:", word_count)
    print("Scenes:", len(data["scenes"]))

    return data
