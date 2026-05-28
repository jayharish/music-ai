"""
Transcribe a freestyle audio recording to text using OpenAI Whisper (runs locally, free).
"""
import os
import sys


def transcribe(audio_path: str, model_size: str = "base") -> dict:
    """
    Transcribe audio file to text.
    model_size options: tiny, base, small, medium, large
      - base: fast, good enough for rap (recommended)
      - small: slower, more accurate
      - medium: best accuracy, needs ~5GB RAM
    Returns dict with 'text' and 'segments' (timestamped lines).
    """
    try:
        import whisper
    except ImportError:
        print("Run: pip install openai-whisper")
        sys.exit(1)

    if not os.path.isfile(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    print(f"  Loading Whisper ({model_size}) model...")
    model = whisper.load_model(model_size)

    print(f"  Transcribing: {os.path.basename(audio_path)}")
    result = model.transcribe(audio_path, language="en")

    return {
        "text": result["text"].strip(),
        "segments": [
            {
                "start": round(s["start"], 2),
                "end":   round(s["end"], 2),
                "line":  s["text"].strip(),
            }
            for s in result["segments"]
        ],
    }


def format_lyrics(transcription: dict) -> str:
    """Format transcription segments into readable lyric lines."""
    lines = []
    for seg in transcription["segments"]:
        lines.append(seg["line"])
    return "\n".join(lines)
