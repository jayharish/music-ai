"""
Analyze a reference beat: BPM, key, structure, drum pattern, energy.
Uses librosa (free, local).
"""
import numpy as np


def analyze(audio_path: str) -> dict:
    try:
        import librosa
    except ImportError:
        raise RuntimeError("Run: pip install librosa")

    print(f"  Loading audio: {audio_path}")
    y, sr = librosa.load(audio_path, sr=None, mono=True)
    duration = librosa.get_duration(y=y, sr=sr)

    # BPM
    print("  Detecting BPM...")
    tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
    bpm = round(float(tempo), 1)

    # Key
    print("  Detecting key...")
    chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
    chroma_mean = chroma.mean(axis=1)
    key_idx = int(np.argmax(chroma_mean))
    NOTE_NAMES = ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"]
    key_note = NOTE_NAMES[key_idx]

    # Major vs minor heuristic (minor third vs major third strength)
    minor_third = chroma_mean[(key_idx + 3) % 12]
    major_third = chroma_mean[(key_idx + 4) % 12]
    mode = "minor" if minor_third > major_third else "major"

    # Camelot wheel
    CAMELOT = {
        ("C","major"):"8B",("G","major"):"9B",("D","major"):"10B",
        ("A","major"):"11B",("E","major"):"12B",("B","major"):"1B",
        ("F#","major"):"2B",("C#","major"):"3B",("G#","major"):"4B",
        ("D#","major"):"5B",("A#","major"):"6B",("F","major"):"7B",
        ("A","minor"):"8A",("E","minor"):"9A",("B","minor"):"10A",
        ("F#","minor"):"11A",("C#","minor"):"12A",("G#","minor"):"1A",
        ("D#","minor"):"2A",("A#","minor"):"3A",("F","minor"):"4A",
        ("C","minor"):"5A",("G","minor"):"6A",("D","minor"):"7A",
    }
    camelot = CAMELOT.get((key_note, mode), "?")

    # Energy / loudness sections
    print("  Analyzing structure...")
    rms = librosa.feature.rms(y=y)[0]
    rms_mean = float(np.mean(rms))
    rms_max  = float(np.max(rms))

    # Detect drop (highest energy section)
    hop = 512
    times_rms = librosa.times_like(rms, sr=sr, hop_length=hop)
    drop_time = round(float(times_rms[np.argmax(rms)]), 1)

    # Spectral centroid (brightness)
    centroid = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
    brightness = "bright" if np.mean(centroid) > 3000 else "dark"

    # Beat positions (first 16)
    beat_times = librosa.frames_to_time(beats, sr=sr)[:16]
    beat_times = [round(float(t), 3) for t in beat_times]

    return {
        "bpm":        bpm,
        "key":        f"{key_note} {mode}",
        "key_note":   key_note,
        "mode":       mode,
        "camelot":    camelot,
        "duration_s": round(duration, 1),
        "drop_at_s":  drop_time,
        "brightness": brightness,
        "energy_mean": round(rms_mean, 4),
        "beat_times": beat_times,
    }


def print_report(info: dict):
    print(f"""
┌─────────────────────────────────┐
│        Beat Analysis Report     │
├─────────────────────────────────┤
│  BPM        : {info['bpm']:<19} │
│  Key        : {info['key']:<19} │
│  Camelot    : {info['camelot']:<19} │
│  Duration   : {str(info['duration_s'])+'s':<19} │
│  Character  : {info['brightness']:<19} │
│  Drop at    : {str(info['drop_at_s'])+'s':<19} │
└─────────────────────────────────┘""")
