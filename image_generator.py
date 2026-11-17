import base64, requests
from io import BytesIO
from PIL import Image
from config import CF_TOKEN, CF_ACCOUNT, CF_MODEL, OUT

def make_image(prompt, index):
    if not CF_TOKEN or not CF_ACCOUNT:
        raise RuntimeError("Cloudflare image credentials are missing. No paid fallback is enabled.")
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT}/ai/run/{CF_MODEL}"
    full_prompt = (
        "Ultra-realistic cinematic 3D technology documentary frame, premium film lighting, "
        "high detail, realistic materials, vertical 9:16 composition, no text, no logos, no watermark. "
        + prompt
    )[:1900]
    response = requests.post(url, headers={"Authorization": f"Bearer {CF_TOKEN}"},
                             json={"prompt": full_prompt}, timeout=180)
    if response.status_code in (400, 401, 403, 429):
        raise RuntimeError(
            f"Cloudflare stopped (HTTP {response.status_code}). Check credentials, model or free quota. "
            f"No paid fallback. {response.text[:700]}"
        )
    response.raise_for_status()
    encoded = response.json().get("result", {}).get("image")
    if not encoded:
        raise RuntimeError("Cloudflare response did not contain an image.")
    path = OUT / f"scene_{index:02}.png"
    Image.open(BytesIO(base64.b64decode(encoded))).convert("RGB").save(path)
    return path
