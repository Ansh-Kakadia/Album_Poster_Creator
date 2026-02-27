# Album Cover Poster Creator

An agentic AI system that generates custom album posters from a Spotify link. Give it any album URL and it autonomously fetches the metadata, designs a poster, critiques its own output, and iterates until the result meets quality standards.

![Sample poster](samples/album_poster.png)


---

## How It Works

The system runs a multi-step agentic loop powered by GPT-4o and GPT Image 1.5:

1. **Fetch** — pulls album metadata, cover art, and a scannable Spotify code via the Spotify API
2. **Design** — GPT-4o decides on a creative direction (color palette, layout, tracklist style) based on the album's aesthetic
3. **Generate** — GPT Image 1.5 renders the poster at 1024×1536
4. **Critique** — a GPT-4o vision model evaluates the output on composition, color harmony, readability, and fidelity to the album's style
5. **Iterate** — feedback is passed back to the generating agent, which produces a new draft and repeats the loop

The agent decides when the poster is good enough — not the user.

Every poster includes:
- The original album cover as the visual anchor
- A full tracklist
- A scannable Spotify code (shape preserved for scanning)
- A color palette and style derived from the album's metadata

---

## Architecture

```
main.py
└── agent.py          # Agentic loop (GPT-4o + tool calls)
    ├── tools.py       # Tool definitions: fetch, generate, evaluate
    ├── album_metadata.py  # Spotify API wrapper + metadata dataclass
    └── config.py      # API key loading + model config
```

The loop is cleanly separated into three concerns — evaluation, tool execution, and API configuration — making it easy to swap models or extend with new tools.

---

![Sample Poster](samples/cold_day_in_hell_poster.png)

---

## Setup

**Requirements:** Python 3.10+, OpenAI API key, Spotify API credentials

1. Clone the repo
   ```bash
   git clone https://github.com/Ansh-Kakadia/Album_Poster_Creator
   cd album-poster-creator
   ```

2. Install dependencies
   ```bash
   pip install -r requirements.txt
   ```

3. Create a `.env` file in the root directory
   ```
   OPENAI_API_KEY=your_openai_key
   SPOTIFY_CLIENT_ID=your_spotify_client_id
   SPOTIFY_CLIENT_SECRET=your_spotify_client_secret
   ```
   Get Spotify credentials at [developer.spotify.com](https://developer.spotify.com/dashboard)

4. Run
   ```bash
   python main.py
   ```

---

## Usage

```
Spotify album url: https://open.spotify.com/album/...
Any additional preferences? (Leave blank if you have none): dark, minimal
```

The generated poster is saved to `output/poster.png`.

---

## Models

| Role | Model |
|------|-------|
| Agent / Critic | GPT-4o |
| Image generation | GPT Image 1.5 |

Both can be overridden via environment variables:
```
IMAGE_MODEL=gpt-image-1.5
PROMPT_MODEL=gpt-4o
```

---

*Built by Ansh Kakadia*