
import json
import re
import requests

from config import GROQ_KEY, GROQ_MODEL


def ask_groq(messages, temperature=0.6):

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

        raise RuntimeError(
            "Groq API request timed out."
        )

    except requests.exceptions.RequestException as error:

        raise RuntimeError(
            f"Groq connection failed: {error}"
        )

    if response.status_code != 200:

        raise RuntimeError(
            f"Groq error {response.status_code}: "
            f"{response.text[:1500]}"
        )

    try:

        result = response.json()

    except ValueError:

        raise RuntimeError(
            "Groq returned an invalid API response."
        )

    choices = result.get("choices", [])

    if not choices:

        raise RuntimeError(
            f"Groq returned no choices: {str(result)[:1500]}"
        )

    content = choices[0].get(
        "message", {}
    ).get("content")

    if not isinstance(content, str) or not content.strip():

        raise RuntimeError(
            "Groq returned empty content."
        )

    content = content.strip()

    content = re.sub(
        r"^```(?:json)?\s*",
        "",
        content,
        flags=re.IGNORECASE
    )

    content = re.sub(
        r"\s*```$",
        "",
        content
    )

    try:

        data = json.loads(content)

    except json.JSONDecodeError as error:

        raise RuntimeError(
            f"Groq returned invalid JSON: {error}\n"
            f"{content[:2000]}"
        )

    if not isinstance(data, dict):

        raise RuntimeError(
            "Groq response must be a JSON object."
        )

    return data


def make_script(topic):

    if isinstance(topic, dict):

        topic_name = topic.get("topic", "")
        category = topic.get("category", "Technology")

    else:

        topic_name = str(topic)
        category = "Technology"

    if not topic_name.strip():

        raise RuntimeError(
            "No topic was provided to script_generator."
        )

    prompt = f"""
Create a high-quality YouTube Short for the channel
Future Tech Vision.

VIDEO TOPIC:
{topic_name}

CATEGORY:
{category}

VIDEO REQUIREMENTS:

1. Duration: 35 to 45 seconds.
2. Format: Vertical 9:16.
3. Narration language: Natural everyday spoken Indian Hindi in Devanagari script (the way Indian tech creators speak—smooth, conversational, never stiff or bookish).
4. Subtitle language: Clear, short English subtitles.
5. Title and description: English.
6. Visual style: Cinematic, realistic-looking 3D technology documentary.
7. Audience: General Indian technology audience.
8. The video must be understandable without technical knowledge.

INDIAN HINDI NARRATION:

- Generate exactly five narration lines, one for each scene, written in natural spoken Indian Hindi (Devanagari script).
- The five lines together must contain approximately 75 to 90 words.
- Sound like an engaging Indian YouTube creator speaking natural everyday Hindi—avoid heavy, bookish, or overly formal Sanskritized words (for example, write common tech terms naturally in Devanagari like टेक्नोलॉजी, बैटरी, चिप, लेज़र, सोलर, रोबोट, इंटरनेट so the Hindi voiceover sounds crisp and natural).
- Begin with a strong curiosity hook.
- Explain the technology clearly.
- Make the information interesting and educational.
- End with a memorable conclusion or question.
- Avoid unnecessary technical jargon.
- Do not repeat sentences or facts.
- Each scene narration line must continue naturally from the previous one.
- The five narration lines together must form one complete story.

ENGLISH SUBTITLES:

- Write all subtitles in clear, natural English.
- Translate each corresponding Hindi scene narration accurately.
- Keep each subtitle short and readable on a vertical mobile screen.
- Do not introduce additional facts.
- Make sure each subtitle matches its scene narration.

SCENE REQUIREMENTS:

Generate EXACTLY FIVE scenes.

Every scene must show a different part of the story.

Scene 1:
Introduce the topic with a visually interesting opening.

Scene 2:
Show how the technology works.

Scene 3:
Show a different technical detail, process or application.

Scene 4:
Show a real-world use, experiment or possible application.

Scene 5:
Show the outcome, future possibility or conclusion.

Do not force these scene descriptions if they do not fit the topic.
Choose the most suitable five moments for the actual subject.

VISUAL PROMPT REQUIREMENTS:

Every visual prompt must describe:

- The main physical subject.
- What the subject is doing.
- The environment and background.
- Lighting and materials.
- Camera angle and camera movement.
- A clear continuous action.

Create cinematic, realistic-looking 3D documentary visuals.

Use different environments and camera angles across the five scenes.

Examples of environments:
Research laboratories, factories, city streets, outer space,
medical facilities, underwater environments, homes,
industrial facilities and real-world technology applications.

These are examples only. Select environments appropriate
to the actual topic.

IMPORTANT VISUAL RULES:

- Do not repeat the same scene composition.
- Do not use the same generic blue platform in every scene.
- Do not use a showroom setup for every scene.
- Avoid floating objects without a clear purpose.
- Do not create a slideshow or still-image sequence.
- Do not use split-screen or collage layouts.
- No text, captions, logos or watermarks in visual prompts.
- Describe realistic physical movement.
- Do not claim generated visuals are real footage.

FACT CHECKING:

- Use scientifically credible information.
- Do not invent statistics, dates or specifications.
- Do not invent company announcements.
- Distinguish commercially available technology from prototypes.
- Distinguish research from future possibilities.
- Use "may" or "could" for uncertain claims.
- Do not present speculation as established fact.
- Keep the story focused on the requested topic.

YOUTUBE METADATA:

- Title: Interesting English title, maximum 65 characters.
- Description: Short and engaging English description.
- Tags: Relevant technology keywords.
- Fact note: Briefly explain established facts and uncertain claims.

RETURN EXACTLY ONE VALID JSON OBJECT:

{{
    "title": "English video title",
    "description": "English video description",
    "tags": [
        "technology",
        "future",
        "innovation"
    ],
    "fact_note": "Established facts and uncertain claims",
    "scenes": [
        {{
            "visual_prompt": "Detailed cinematic 3D visual description",
            "caption_en": "Short English subtitle for scene one",
            "narration_line_hi": "Hindi narration in Devanagari for scene one"
        }},
        {{
            "visual_prompt": "Different cinematic 3D visual description",
            "caption_en": "Short English subtitle for scene two",
            "narration_line_hi": "Hindi narration in Devanagari for scene two"
        }},
        {{
            "visual_prompt": "Different cinematic 3D visual description",
            "caption_en": "Short English subtitle for scene three",
            "narration_line_hi": "Hindi narration in Devanagari for scene three"
        }},
        {{
            "visual_prompt": "Different cinematic 3D visual description",
            "caption_en": "Short English subtitle for scene four",
            "narration_line_hi": "Hindi narration in Devanagari for scene four"
        }},
        {{
            "visual_prompt": "Different cinematic 3D visual description",
            "caption_en": "Short English subtitle for scene five",
            "narration_line_hi": "Hindi narration in Devanagari for scene five"
        }}
    ]
}}

IMPORTANT:

- Return exactly five scenes.
- Return one JSON object only.
- Use valid JSON double quotes.
- No Markdown.
- No explanations outside JSON.
- Do not include a separate full narration field.
- The five scene narration lines will be combined into
  the final Hindi narration.
"""


    messages = [
        {
            "role": "system",
            "content": (
                "You are a professional technology journalist, "
                "science researcher and cinematic YouTube Shorts "
                "scriptwriter for Future Tech Vision. "
                "Create accurate, engaging educational stories. "
                "Write natural everyday spoken Indian Hindi narration in Devanagari "
                "and accurate short English subtitles. Create five distinct "
                "cinematic 3D scene descriptions with different "
                "actions, environments and camera angles. "
                "Never invent scientific facts. Always return "
                "valid JSON."
            )
        },
        {
            "role": "user",
            "content": prompt
        }
    ]

    print(
        "\nGenerating Hindi technology script with English subtitles using Groq...",
        flush=True
    )

    data = ask_groq(
        messages,
        temperature=0.6
    )

    # STEP 1: Validate top-level fields

    required_fields = [
        "title",
        "description",
        "tags",
        "fact_note",
        "scenes"
    ]

    for field in required_fields:

        if field not in data:

            raise RuntimeError(
                f"Generated script is missing field: {field}"
            )

    for field in [
        "title",
        "description",
        "fact_note"
    ]:

        if not isinstance(data[field], str) or not data[field].strip():

            raise RuntimeError(
                f"Generated script has an empty or invalid {field}."
            )

    if len(data["title"]) > 65:

        raise RuntimeError(
            "Generated title is longer than 65 characters."
        )

    if not isinstance(data["tags"], list):

        raise RuntimeError(
            "Generated tags must be a list."
        )

    if not isinstance(data["scenes"], list):

        raise RuntimeError(
            "Generated scenes must be a list."
        )

    if len(data["scenes"]) != 5:

        raise RuntimeError(
            f"Expected exactly 5 scenes, received {len(data['scenes'])}."
        )

    # STEP 2: Validate each scene

    scene_narration = []
    english_captions = []
    visual_prompts = []

    for index, scene in enumerate(data["scenes"], start=1):

        if not isinstance(scene, dict):

            raise RuntimeError(
                f"Scene {index} must be a JSON object."
            )

        required_scene_fields = [
            "visual_prompt",
            "caption_en",
            "narration_line_hi"
        ]

        for field in required_scene_fields:

            value = scene.get(field)

            if not isinstance(value, str) or not value.strip():

                raise RuntimeError(
                    f"Scene {index} is missing {field}."
                )

        scene_narration.append(
            scene["narration_line_hi"].strip()
        )

        english_captions.append(
            scene["caption_en"].strip()
        )

        visual_prompts.append(
            scene["visual_prompt"].strip()
        )

    # STEP 3: Build one continuous Hindi narration
    # from the five scene narration lines.

    narration = " ".join(scene_narration)

    data["narration_hi"] = narration

    word_count = len(narration.split())

    if word_count < 60 or word_count > 115:

        raise RuntimeError(
            f"Hindi narration has {word_count} words. "
            "Expected approximately 75-90 words. "
            "Please generate the script again."
        )

    # STEP 4: Check that scene visuals are not identical.

    normalized_prompts = [
        re.sub(
            r"\s+",
            " ",
            prompt.lower().strip()
        )
        for prompt in visual_prompts
    ]

    if len(set(normalized_prompts)) != 5:

        raise RuntimeError(
            "Some visual prompts are identical. "
            "Five different scene descriptions are required."
        )

    # STEP 5: Final validation and output

    data["scenes"] = [
        {
            "visual_prompt": visual_prompts[index],
            "caption_en": english_captions[index],
            "narration_line_hi": scene_narration[index]
        }
        for index in range(5)
    ]

    print(
        "\nHindi script generated successfully!",
        flush=True
    )

    print(
        "Category:",
        category,
        flush=True
    )

    print(
        "Topic:",
        topic_name,
        flush=True
    )

    print(
        "Title:",
        data["title"],
        flush=True
    )

    print(
        "Hindi narration words:",
        word_count,
        flush=True
    )

    print(
        "Scenes:",
        len(data["scenes"]),
        flush=True
    )

    print(
        "\nHindi narration:",
        narration,
        flush=True
    )

    return data
