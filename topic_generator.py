import json
import os
import re
import time
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from groq import Groq

from config import DATA

HISTORY_FILE = DATA / "topic_history.json"

MAX_ATTEMPTS = 8
HISTORY_LIMIT = 150

IST = timezone(timedelta(hours=5, minutes=30))

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "become", "behind", "better",
    "by", "can", "change", "changing", "could", "day", "daily", "do", "does",
    "everyday", "faster", "for", "from", "future", "help", "helps", "how",
    "in", "inside", "into", "is", "it", "its", "like", "make", "makes",
    "matter", "may", "might", "more", "new", "next", "of", "on", "or",
    "ordinary", "our", "people", "real", "really", "researchers", "science",
    "scientists", "smarter", "so", "tech", "technology", "than", "that",
    "the", "their", "them", "these", "this", "to", "turn", "turning", "use",
    "used", "using", "what", "when", "where", "which", "who", "why", "will",
    "with", "without", "work", "works", "world", "your",
}

TECH_DOMAINS = [
    ("Photonic Computing", "light-based optical chips, silicon photonics, laser interconnects replacing copper"),
    ("DNA & Glass Storage", "5D quartz glass data storage, synthetic DNA data archiving, century-long memory"),
    ("Metamaterials", "self-healing concrete, negative-refraction cloaking, shape-memory alloys, acoustic metamaterials"),
    ("Micro & Soft Robotics", "origami microrobots, magnetic medical bots, soft octopus-inspired grippers"),
    ("Space Engineering", "orbital solar power beaming, laser space debris removal, 3D-printed lunar habitats"),
    ("Extreme Data Centers", "undersea ocean-cooled data centers, liquid immersion cooling, orbital AI compute"),
    ("Neuromorphic & Bio-Compute", "brain-inspired spiking chips, memristors, biological organoid computing"),
    ("Atmospheric Water & Cooling", "MOF air-to-water desert harvesters, solid-state magnetocaloric cooling, radiative cooling paint"),
    ("Kinetic & Next-Gen Energy", "piezoelectric roads, diamond nuclear betavoltaic cells, high-altitude wind kites"),
    ("Bionic Vision & Wearables", "bionic retinal implants, smart AR contact lenses, bone-conduction wearables"),
    ("Acoustic & Haptic Tech", "acoustic levitation, mid-air ultrasonic haptics, directional sound lasers"),
    ("Carbon & Bio-Fuel Tech", "direct air carbon capture into fuel, artificial photosynthesis bionic leaves"),
    ("Clean Aviation & Transit", "liquid-hydrogen aircraft, silent solid-state ion thrusters, vacuum maglev pods"),
    ("Non-Invasive Diagnostics", "sweat-analyzing skin patches, disease-detecting breathalyzers, swallowable smart pills"),
    ("2D & Graphene Materials", "graphene supercapacitors, single-atom-thick transistors, transparent metallic wood"),
    ("Ocean & Forest Autonomy", "drone reforestation seed pods, autonomous robot kelp farms, deep-sea swarm mappers"),
    ("Quantum Sensing", "GPS-free quantum atomic compasses, diamond-defect brain magnetometers, quantum radar"),
    ("3D Bioprinting", "3D-printed corneas, lab-grown vascularized tissue, bio-ink wound printers"),
    ("Wireless Energy Transfer", "long-range microwave power beaming, resonant inductive EV roads"),
    ("Fiber & Disaster Sensing", "using undersea internet fiber cables to detect earthquakes and tsunamis in real time"),
    ("Quantum Communication", "satellite quantum key distribution, entangled photon networks"),
    ("Precision AgTech", "autonomous laser weeders, hyperspectral drone crop health scanners, aeroponic towers"),
    ("Extreme Aerogels", "super-insulating transparent silica aerogels, spacecraft heat-shield foams"),
    ("AI Climate & Physics", "AI protein folding for plastic-eating enzymes, AI plasma control in fusion reactors"),
]


def load_history():
    if not HISTORY_FILE.exists():
        return []

    try:
        history = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        if isinstance(history, list):
            return history
        return []
    except Exception as error:
        print("History loading error:", error)
        return []


def save_history(history):
    DATA.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(
        json.dumps(history[-HISTORY_LIMIT:], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def normalize_topic(topic):
    topic = str(topic).lower().strip()
    topic = re.sub(r"[^a-z0-9 ]", " ", topic)
    topic = re.sub(r"\s+", " ", topic).strip()
    return topic


def extract_keywords(topic):
    words = normalize_topic(topic).split()
    return {w for w in words if len(w) > 2 and w not in STOPWORDS}


def get_topic_text(item):
    if isinstance(item, dict):
        return str(item.get("topic", ""))
    return str(item)


def fetch_recent_youtube_titles(max_results=50):
    """Best-effort fetch of recent channel video titles so topics never repeat YouTube uploads."""
    client_id = os.getenv("YOUTUBE_CLIENT_ID")
    client_secret = os.getenv("YOUTUBE_CLIENT_SECRET")
    refresh_token = os.getenv("YOUTUBE_REFRESH_TOKEN")
    if not (client_id and client_secret and refresh_token):
        return []

    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        creds = Credentials(
            token=None,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=client_id,
            client_secret=client_secret,
            scopes=["https://www.googleapis.com/auth/youtube.readonly"],
        )
        creds.refresh(Request())
        yt = build("youtube", "v3", credentials=creds)
        ch = yt.channels().list(part="contentDetails", mine=True).execute()
        items = ch.get("items", [])
        if not items:
            return []
        uploads_id = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        pl = yt.playlistItems().list(
            part="snippet",
            playlistId=uploads_id,
            maxResults=max_results,
        ).execute()
        return [
            str(it["snippet"].get("title", "")).strip()
            for it in pl.get("items", [])
            if it.get("snippet", {}).get("title")
        ]
    except Exception:
        return []


def is_duplicate(candidate, previous_items):
    candidate_norm = normalize_topic(candidate)
    candidate_kw = extract_keywords(candidate)

    for item in previous_items:
        old_text = get_topic_text(item)
        old_norm = normalize_topic(old_text)
        if not old_norm:
            continue

        if candidate_norm == old_norm:
            return True

        if SequenceMatcher(None, candidate_norm, old_norm).ratio() >= 0.65:
            return True

        old_kw = extract_keywords(old_text)
        if candidate_kw and old_kw:
            shared = candidate_kw & old_kw
            smallest = min(len(candidate_kw), len(old_kw))
            if len(shared) >= 2 and (len(shared) / smallest) >= 0.60:
                return True

    return False


def pick_focus_domain(history, attempt):
    today = datetime.now(IST)
    recent_text = " ".join(get_topic_text(item).lower() for item in history[-5:])
    base = (today.toordinal() + len(history)) % len(TECH_DOMAINS)

    for step in range(len(TECH_DOMAINS)):
        idx = (base + (attempt - 1) * 5 + step) % len(TECH_DOMAINS)
        domain, examples = TECH_DOMAINS[idx]
        domain_words = [w for w in normalize_topic(domain).split() if len(w) > 3]
        if attempt <= 3 and any(w in recent_text for w in domain_words):
            continue
        return domain, examples

    return TECH_DOMAINS[(base + attempt - 1) % len(TECH_DOMAINS)]


def generate_topic(client, history, youtube_titles, attempt):
    recent_topics = [get_topic_text(item) for item in history[-HISTORY_LIMIT:]]
    avoid_list = list(dict.fromkeys(recent_topics + youtube_titles))
    domain, examples = pick_focus_domain(history, attempt)
    today_str = datetime.now(IST).strftime("%Y-%m-%d")

    prompt = f"""
You are the technology content strategist for a YouTube Shorts channel called Future Tech Vision.

TODAY'S DATE: {today_str}
FOCUS DOMAIN FOR THIS VIDEO: {domain}
IDEAS IN THIS DOMAIN (pick an original specific breakthrough, not limited to these): {examples}

Generate ONE completely fresh, fascinating, mind-blowing technology video topic that makes viewers say "Wait, that actually exists?!".

TOPIC REQUIREMENTS:
1. Stay inside or closely inspired by the FOCUS DOMAIN ({domain}) so every day covers a genuinely new area of future tech.
2. Prefer surprising, lesser-known, high-curiosity real breakthroughs or credible emerging prototypes.
3. Avoid generic overused topics (like generic humanoid robots, basic solid-state EV batteries, smart glasses, reusable rockets, or foldable phones) unless there is a radically different angle not in the avoid list.
4. Choose a specific mechanism, invention, or real-world experiment that fits a 35-45 second visual documentary.
5. Do NOT repeat, reword, or overlap in core subject with any item in the avoid list below.
6. Do not invent fictional scientific discoveries.

AVOID LIST (PREVIOUS TOPICS & UPLOADED VIDEO TITLES):
{json.dumps(avoid_list[-120:], ensure_ascii=False)}

GENERATION ATTEMPT: {attempt} of {MAX_ATTEMPTS}

Return ONLY valid JSON in this format:

{{
    "category": "{domain}",
    "topic": "A fresh, specific, curiosity-sparking video topic"
}}
"""

    response = client.chat.completions.create(
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an expert science and future-technology researcher "
                    "for YouTube Shorts. Pick unique, surprising, scientifically "
                    "credible topics every day. Return valid JSON only."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=1.0,
        response_format={"type": "json_object"},
    )

    content = response.choices[0].message.content
    data = json.loads(content)

    category = str(data.get("category", "")).strip()
    topic = str(data.get("topic", "")).strip()

    if not category or not topic:
        raise ValueError("Groq returned an empty category or topic.")

    if len(topic) < 15 or len(topic) > 180:
        raise ValueError("Generated topic length is invalid.")

    return {"category": category, "topic": topic}


def next_topic():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is missing. Add it to your .env file or GitHub Secrets."
        )

    client = Groq(api_key=api_key)
    history = load_history()
    youtube_titles = fetch_recent_youtube_titles()
    previous_items = history + youtube_titles

    print("\nGenerating a completely new AI technology topic...", flush=True)
    if youtube_titles:
        print(
            f"Loaded {len(youtube_titles)} recent YouTube titles to prevent repeats.",
            flush=True,
        )

    for attempt in range(1, MAX_ATTEMPTS + 1):
        print(f"\nTopic generation attempt {attempt}/{MAX_ATTEMPTS}", flush=True)
        try:
            result = generate_topic(client, history, youtube_titles, attempt)
            topic = result["topic"]

            if is_duplicate(topic, previous_items):
                print("Duplicate or similar topic rejected:", topic, flush=True)
                continue

            history.append({"category": result["category"], "topic": topic})
            save_history(history)

            print("\nNEW TOPIC GENERATED!", flush=True)
            print("Category:", result["category"], flush=True)
            print("Topic:", topic, flush=True)
            return topic

        except Exception as error:
            print(f"Attempt {attempt} failed: {error}", flush=True)
            if attempt < MAX_ATTEMPTS:
                time.sleep(2)

    raise RuntimeError(
        f"Could not generate a fresh topic after {MAX_ATTEMPTS} attempts. "
        "Video generation stopped."
    )
