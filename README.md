# YouTube Transcription to Markdown

Fetches YouTube video transcripts and converts them into clean, searchable markdown files. No YouTube API key required.

## Setup

```bash
pip install -r requirements.txt
```

## Usage

**Basic — transcript without timestamps:**
```bash
python yt_to_markdown.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

**Include timestamps in the output:**
```bash
python yt_to_markdown.py "https://www.youtube.com/watch?v=VIDEO_ID" --timestamps
```

**Specify output filename:**
```bash
python yt_to_markdown.py "https://www.youtube.com/watch?v=VIDEO_ID" -o my-notes.md
```

**Choose a different language:**
```bash
python yt_to_markdown.py "https://www.youtube.com/watch?v=VIDEO_ID" --lang es
```

**Adjust paragraph grouping (seconds of silence before new paragraph):**
```bash
python yt_to_markdown.py "https://www.youtube.com/watch?v=VIDEO_ID" --gap 6.0
```

## Options

| Flag | Description | Default |
|------|-------------|---------|
| `-o`, `--output` | Output filename | Auto-generated from video title |
| `-t`, `--timestamps` | Include timestamps | Off |
| `-l`, `--lang` | Language code | `en` |
| `-g`, `--gap` | Paragraph gap threshold (seconds) | `4.0` |

## Example Output

```markdown
# How to Make Sourdough Bread

**Channel:** Baking With Jane
**Source:** [https://www.youtube.com/watch?v=abc123](https://www.youtube.com/watch?v=abc123)

---

## Transcript

Today we're going to learn how to make sourdough bread from scratch.
You'll need just three ingredients: flour, water, and salt.

First, let's talk about the starter. A sourdough starter is a
fermented mixture of flour and water...
```

## Notes

- The video must have captions/subtitles enabled (auto-generated captions work too).
- Private or age-restricted videos are not supported.
- The script groups sentences into paragraphs based on pauses in the audio — adjust `--gap` to control this.
