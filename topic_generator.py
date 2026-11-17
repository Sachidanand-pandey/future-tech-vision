import json, random
from config import DATA

TOPICS = [
    ("AI & Robots", "How humanoid robots are being developed to help people"),
    ("Future Gadgets", "Could smart glasses become our next smartphone?"),
    ("Electric Vehicles", "How solid-state batteries could change electric cars"),
    ("Space Technology", "Why reusable rockets matter for future space travel"),
    ("Amazing Inventions", "How brain-computer interfaces may help people communicate"),
    ("AI & Robots", "How robot vision helps machines understand surroundings"),
    ("Future Gadgets", "The science behind foldable and rollable displays"),
    ("Electric Vehicles", "How regenerative braking recovers energy"),
    ("Space Technology", "How satellites help predict extreme weather"),
    ("Amazing Inventions", "How 3D printing is changing medical manufacturing"),
    ("Future Gadgets", "How augmented reality overlays digital information"),
    ("Space Technology", "How scientists search for water on the Moon")
]

def next_topic():
    path = DATA / "topic_history.json"
    try:
        history = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        history = []
    choices = [x for x in TOPICS if x[1] not in history] or TOPICS[:]
    item = random.choice(choices)
    history = (history + [item[1]])[-100:]
    path.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"category": item[0], "topic": item[1]}
