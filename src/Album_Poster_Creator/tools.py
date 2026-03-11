from album_metadata import fetch_album_metadata
import requests
from pathlib import Path
import openai
from openai.types.chat import ChatCompletionToolParam
from config import get_openai_key, IMAGE_MODEL
import base64
from PIL import Image


def tool_evaluate_poster(poster_path: str) -> dict[str, str]:
    '''Evaluates the poster at the given path and returns the evaluation as a string.'''
    
    chat_model = openai.OpenAI(api_key=get_openai_key())
    image_bytes = Path(poster_path).read_bytes()
    b64 = base64.b64encode(image_bytes).decode("utf-8")
    
    response = chat_model.chat.completions.create(
        model="gpt-4o",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a design critic evaluating an album poster. "
                    "Rate it 1-10 and give specific, actionable feedback on: "
                    "composition, color harmony, readability, similarity to the album cover's style, and overall appeal. "
                    "Be concise."
                ),
            },
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                    {"type": "text", "text": "Evaluate this album poster."},
                ],
            },
        ],
        max_tokens=300,
    )
    
    feedback = response.choices[0].message.content
    if not feedback:
        return {"feedback" : "Unable to evaluate poster; no response from model"}
    return  {"feedback" : feedback}
    


def tool_fetch_album_metadata(url : str) -> dict[str, str]:
    
    try:
        album = fetch_album_metadata(url)
    except ValueError as e:
        raise e 
    
    
    cover_path = "output/cover.png"
    if album.cover_url:
        response = requests.get(album.cover_url)
        response.raise_for_status()
        Path(cover_path).parent.mkdir(parents=True, exist_ok=True)
        Path(cover_path).write_bytes(response.content)
        
       
    code_path = "output/code.png" 
    if album.scannable_code_url:
        response = requests.get(album.scannable_code_url)
        response.raise_for_status()
        Path(code_path).parent.mkdir(parents=True, exist_ok=True)
        Path(code_path).write_bytes(response.content)
    
    return {
        "name": album.name,
        "artists": ', '.join(album.artists),
        "total_tracks": str(album.total_tracks),
        "track_names": ', '.join(album.track_names),
        "cover_image_path": cover_path,
        "spotify_code_path": code_path,
    }
        
def tool_generate_poster(prompt: str, save_path='output/poster.png') -> dict[str,str]:
    
    image_model = openai.OpenAI(api_key=get_openai_key())
    
    response = image_model.images.generate(
        prompt=prompt,
        model=IMAGE_MODEL,
        size='1024x1536',
        n=1
    )    
    
    if not response.data or not response.data[0].b64_json:
        return {"error" : "could not generate image"}
    
    image_bytes = base64.b64decode(response.data[0].b64_json)
    path = Path(save_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(image_bytes)

    return {"saved_to": str(path), "size_bytes": str(len(image_bytes))}


def tool_place_spotify_code(
    poster_path: str,
    spotify_code_path: str,
    bg_color: str,
    fg_color: str,
    position: str = "bottom-right",
) -> dict[str, str]:
    """Recolors the Spotify scannable code and composites it onto the poster.

    bg_color / fg_color are 6-digit hex strings (no #), e.g. "1a2b3c".
    position is one of: bottom-right, bottom-left, bottom-center.
    Saves the result back to poster_path and returns {"saved_to": poster_path}.
    """

    def hex_to_rgb(h: str) -> tuple[int, int, int]:
        h = h.lstrip("#")
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))

    bg_rgb = hex_to_rgb(bg_color)
    fg_rgb = hex_to_rgb(fg_color)

    code_img = Image.open(spotify_code_path).convert("RGB")

    # Use the grayscale version as a blend mask so anti-aliased edges look smooth.
    # composite(A, B, mask): mask=255 → A (fg), mask=0 → B (bg)
    gray = code_img.convert("L")
    bg_layer = Image.new("RGB", code_img.size, bg_rgb)
    fg_layer = Image.new("RGB", code_img.size, fg_rgb)
    recolored = Image.composite(fg_layer, bg_layer, gray)

    poster = Image.open(poster_path).convert("RGBA")

    # Scale code to ~22 % of poster width
    code_w = int(poster.width * 0.22)
    aspect = recolored.height / recolored.width
    code_h = int(code_w * aspect)
    recolored = recolored.resize((code_w, code_h), Image.LANCZOS).convert("RGBA")

    padding = int(poster.width * 0.03)
    if position == "bottom-left":
        x, y = padding, poster.height - code_h - padding
    elif position == "bottom-center":
        x, y = (poster.width - code_w) // 2, poster.height - code_h - padding
    else:  # bottom-right (default)
        x, y = poster.width - code_w - padding, poster.height - code_h - padding

    poster.paste(recolored, (x, y))

    path = Path(poster_path)
    poster.convert("RGB").save(str(path))
    return {"saved_to": str(path)}


TOOL_SCHEMAS : list[ChatCompletionToolParam] = [
    {
        "type": "function",
        "function": {
            "name": "fetch_album_metadata",
            "description": "Fetches album metadata, downloads cover art and Spotify code from a Spotify URL.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "Spotify album URL"}
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "generate_poster",
            "description": "Generates an album poster image from a detailed visual prompt.",
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {"type": "string", "description": "Detailed visual description for the poster"},
                    "save_path": {"type": "string", "default": "output/poster.png"},
                },
                "required": ["prompt"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "evaluate_poster",
            "description": "Sends the poster to a vision model for quality critique.",
            "parameters": {
                "type": "object",
                "properties": {
                    "poster_path": {"type": "string", "description": "Path to the poster image"}
                },
                "required": ["poster_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "place_spotify_code",
            "description": (
                "Recolors the Spotify scannable code to match the poster palette and composites it "
                "onto the poster. Call this after generate_poster. "
                "bg_color is the background fill of the code bar; fg_color is the bar/dot color. "
                "Both are 6-digit hex strings without '#'. "
                "position is one of: bottom-right (default), bottom-left, bottom-center."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "poster_path":       {"type": "string", "description": "Path to the poster image"},
                    "spotify_code_path": {"type": "string", "description": "Path to the downloaded Spotify code PNG"},
                    "bg_color":          {"type": "string", "description": "6-digit hex background color of the code"},
                    "fg_color":          {"type": "string", "description": "6-digit hex foreground (bar) color of the code"},
                    "position":          {"type": "string", "enum": ["bottom-right", "bottom-left", "bottom-center"]},
                },
                "required": ["poster_path", "spotify_code_path", "bg_color", "fg_color"],
            },
        },
    },
]

TOOL_FUNCTIONS = {
    "fetch_album_metadata": tool_fetch_album_metadata,
    "generate_poster": tool_generate_poster,
    "evaluate_poster": tool_evaluate_poster,
    "place_spotify_code": tool_place_spotify_code,
}