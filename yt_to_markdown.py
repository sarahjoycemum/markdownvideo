#!/usr/bin/env python3
"""
YouTube Video Transcription to Markdown Converter

Fetches the transcript of a YouTube video and converts it into
a clean, searchable markdown file.

Usage:
    python yt_to_markdown.py <youtube_url> [--output <filename.md>]
    python yt_to_markdown.py <youtube_url> --timestamps
    python yt_to_markdown.py <youtube_url> --lang es
"""

import argparse
import json
import re
import sys
import urllib.request
import urllib.error
from datetime import timedelta
from pathlib import Path

try:
    from youtube_transcript_api import YouTubeTranscriptApi
except ImportError:
    print("Error: youtube-transcript-api is required.")
    print("Install it with: pip install youtube-transcript-api")
    sys.exit(1)


def extract_video_id(url: str) -> str:
    """Extract the YouTube video ID from various URL formats."""
    patterns = [
        r'(?:v=|/v/|youtu\.be/|/embed/|/shorts/)([a-zA-Z0-9_-]{11})',
        r'^([a-zA-Z0-9_-]{11})$',  # bare video ID
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    raise ValueError(f"Could not extract video ID from: {url}")


def fetch_video_metadata(video_id: str) -> dict:
    """Fetch basic video metadata using the oEmbed endpoint (no API key needed)."""
    oembed_url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json"
    try:
        req = urllib.request.Request(oembed_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
            return {
                "title": data.get("title", "Untitled Video"),
                "author": data.get("author_name", "Unknown"),
                "url": f"https://www.youtube.com/watch?v={video_id}",
            }
    except (urllib.error.URLError, json.JSONDecodeError):
        return {
            "title": "Untitled Video",
            "author": "Unknown",
            "url": f"https://www.youtube.com/watch?v={video_id}",
        }


def format_timestamp(seconds: float) -> str:
    """Convert seconds to HH:MM:SS or MM:SS format."""
    td = timedelta(seconds=int(seconds))
    total_seconds = int(td.total_seconds())
    hours, remainder = divmod(total_seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def fetch_transcript(video_id: str, language: str = "en") -> list[dict]:
    """Fetch the transcript for a YouTube video.

    Returns a list of dicts with keys: text, start, duration.
    """
    try:
        ytt = YouTubeTranscriptApi()
        transcript = ytt.fetch(video_id, languages=[language])
        # Convert FetchedTranscriptSnippet objects to plain dicts
        return [
            {"text": snippet.text, "start": snippet.start, "duration": snippet.duration}
            for snippet in transcript
        ]
    except Exception:
        # If the requested language fails, try fetching any available transcript
        try:
            ytt = YouTubeTranscriptApi()
            transcript_list = ytt.list(video_id)
            for t in transcript_list:
                fetched = t.fetch()
                return [
                    {"text": s.text, "start": s.start, "duration": s.duration}
                    for s in fetched
                ]
        except Exception:
            pass

        print(f"Error: Could not fetch transcript for video {video_id}.")
        print("\nPossible reasons:")
        print("  - The video may not have captions/subtitles enabled")
        print("  - The video ID may be incorrect")
        print("  - The video may be private or age-restricted")
        sys.exit(1)


def group_into_paragraphs(entries: list[dict], gap_threshold: float = 4.0) -> list[dict]:
    """
    Group transcript entries into paragraphs based on pauses in speech.

    A new paragraph starts when there's a gap of `gap_threshold` seconds
    or more between entries.
    """
    if not entries:
        return []

    paragraphs = []
    current_texts = []
    current_start = entries[0]["start"]

    for i, entry in enumerate(entries):
        current_texts.append(entry["text"].strip())

        # Check if we should start a new paragraph
        if i < len(entries) - 1:
            current_end = entry["start"] + entry.get("duration", 0)
            next_start = entries[i + 1]["start"]
            gap = next_start - current_end

            if gap >= gap_threshold:
                paragraphs.append({
                    "start": current_start,
                    "text": " ".join(current_texts),
                })
                current_texts = []
                current_start = entries[i + 1]["start"]

    # Don't forget the last paragraph
    if current_texts:
        paragraphs.append({
            "start": current_start,
            "text": " ".join(current_texts),
        })

    return paragraphs


def transcript_to_markdown(
    metadata: dict,
    paragraphs: list[dict],
    include_timestamps: bool = False,
) -> str:
    """Convert grouped transcript paragraphs into a markdown document."""
    lines = []

    # Header
    lines.append(f"# {metadata['title']}")
    lines.append("")
    lines.append(f"**Channel:** {metadata['author']}  ")
    lines.append(f"**Source:** [{metadata['url']}]({metadata['url']})")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Transcript")
    lines.append("")

    for para in paragraphs:
        if include_timestamps:
            ts = format_timestamp(para["start"])
            lines.append(f"**[{ts}]** {para['text']}")
        else:
            lines.append(para["text"])
        lines.append("")

    lines.append("---")
    lines.append(f"*Transcript generated from YouTube video.*")
    lines.append("")

    return "\n".join(lines)


def sanitize_filename(title: str) -> str:
    """Turn a video title into a safe filename."""
    name = re.sub(r'[^\w\s-]', '', title)
    name = re.sub(r'[\s]+', '-', name).strip('-').lower()
    return name[:80] if name else "transcript"


def main():
    parser = argparse.ArgumentParser(
        description="Convert YouTube video transcripts to Markdown files."
    )
    parser.add_argument("url", help="YouTube video URL or video ID")
    parser.add_argument(
        "-o", "--output",
        help="Output markdown filename (default: auto-generated from title)",
    )
    parser.add_argument(
        "-t", "--timestamps",
        action="store_true",
        help="Include timestamps in the transcript",
    )
    parser.add_argument(
        "-l", "--lang",
        default="en",
        help="Transcript language code (default: en)",
    )
    parser.add_argument(
        "-g", "--gap",
        type=float,
        default=4.0,
        help="Seconds of silence to start a new paragraph (default: 4.0)",
    )

    args = parser.parse_args()

    # 1. Extract video ID
    video_id = extract_video_id(args.url)
    print(f"Video ID: {video_id}")

    # 2. Fetch metadata
    print("Fetching video metadata...")
    metadata = fetch_video_metadata(video_id)
    print(f"Title: {metadata['title']}")
    print(f"Channel: {metadata['author']}")

    # 3. Fetch transcript
    print("Fetching transcript...")
    raw_entries = fetch_transcript(video_id, language=args.lang)
    print(f"Retrieved {len(raw_entries)} transcript entries.")

    # 4. Group into paragraphs
    paragraphs = group_into_paragraphs(raw_entries, gap_threshold=args.gap)
    print(f"Grouped into {len(paragraphs)} paragraphs.")

    # 5. Convert to markdown
    markdown = transcript_to_markdown(
        metadata, paragraphs, include_timestamps=args.timestamps
    )

    # 6. Write to file
    if args.output:
        output_path = Path(args.output)
    else:
        output_path = Path(f"{sanitize_filename(metadata['title'])}.md")

    output_path.write_text(markdown, encoding="utf-8")
    print(f"\nMarkdown saved to: {output_path}")


if __name__ == "__main__":
    main()
