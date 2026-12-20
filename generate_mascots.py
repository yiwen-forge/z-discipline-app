import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
API_URL = "https://ark.cn-beijing.volces.com/api/v3/images/generations"
MODEL = "doubao-seedream-5-0-pro-260628"
API_KEY = os.getenv("ARK_API_KEY", "")

STYLE_PREFIX = (
    "Handcrafted Chinese folk painted clay sculpture, cute chibi mascot, "
    "chunky round body, short sculpted limbs, visible finger-pressed clay texture, "
    "carved details, matte pottery surface with soft glaze highlights, "
    "warm studio light, clean flat background, no text, no watermark, high quality. "
)

MASCOTS = [
    {
        "id": "ghost-cat",
        "prompt": STYLE_PREFIX + (
            "Semi-transparent light blue ghost cat, cat ears, deep blue eye mask "
            "with bow ribbon at the back, holding a small glowing flashlight, "
            "soft blue glow, sly playful smile."
        )
    },
    {
        "id": "hat-cat",
        "prompt": STYLE_PREFIX + (
            "Pure black round chubby cat, red baseball cap, holding a checklist "
            "clipboard with clock and checkbox, giant red pencil behind the back, "
            "proud side-eye expression."
        )
    },
    {
        "id": "leather-cat",
        "prompt": STYLE_PREFIX + (
            "Pure black round chubby cat, yellow vertical slit eyes, two small "
            "fangs, wearing a black mini leather motorcycle jacket, sitting upright, "
            "smug confident expression."
        )
    },
    {
        "id": "seed",
        "prompt": STYLE_PREFIX + (
            "Cream white round ball mascot, two tender green leaves on the head, "
            "one leaf has a growth scale, holding a small watering can, pink blush "
            "cheeks, gentle healing smile."
        )
    },
    {
        "id": "rocket-fish",
        "prompt": STYLE_PREFIX + (
            "White and orange fish rocket robot, rounded fish head, two orange fins, "
            "blue flame tail, small white flag with a clock circle icon, excited "
            "determined expression."
        )
    },
    {
        "id": "clock-robot",
        "prompt": STYLE_PREFIX + (
            "Round white astronaut robot, full clock face on the helmet, left hand "
            "holding a tomato alarm clock, right hand holding a time controller, "
            "cute serious reliable expression."
        )
    },
    {
        "id": "sloth",
        "prompt": STYLE_PREFIX + (
            "Light green round sloth, white face and belly, white headphones, closed "
            "relaxed eyes, holding a glass of water, sun and moon icons on the belly, "
            "healing calm expression."
        )
    },
    {
        "id": "owl",
        "prompt": STYLE_PREFIX + (
            "Purple-gray round owl, white belly, black round vintage glasses, holding "
            "a dark blue book, glowing light bulb badge on the chest, quiet smart "
            "expression."
        )
    },
    {
        "id": "squirrel",
        "prompt": STYLE_PREFIX + (
            "Red-brown round squirrel, big fluffy tail, thin-frame glasses, gold coin "
            "in the left hand, pen and notebook in the right hand, green ledger under "
            "the tail, serious cute expression."
        )
    }
]


def call_image_api(api_key, mascot):
    body = json.dumps({
        "model": MODEL,
        "prompt": mascot["prompt"],
        "response_format": "url",
        "size": "2K",
        "stream": False,
        "watermark": True
    }, ensure_ascii=False).encode("utf-8")

    request = urllib.request.Request(
        API_URL,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + api_key
        },
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=300) as response:
        data = json.loads(response.read().decode("utf-8"))

    image_url = data["data"][0]["url"]
    output_path = ASSETS_DIR / f"mascot-{mascot['id']}.png"
    with urllib.request.urlopen(image_url, timeout=180) as image_response:
        output_path.write_bytes(image_response.read())
    return output_path


def main():
    print("Star Cat Mascot Generator")
    print("9 mascots will be generated one by one.")
    api_key = API_KEY

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for index, mascot in enumerate(MASCOTS, start=1):
        print(f"Generating {index}/9: {mascot['id']} ...")
        try:
            output_path = call_image_api(api_key, mascot)
            print(f"Done: {output_path.name}")
        except urllib.error.HTTPError as error:
            message = error.read().decode("utf-8", errors="replace")
            print(f"Failed: {mascot['id']}")
            print(message[:800])
            return
        except Exception as error:
            print(f"Failed: {mascot['id']}: {error}")
            return
        time.sleep(1)

    print("All done. 9 mascots saved to assets folder.")


if __name__ == "__main__":
    main()
