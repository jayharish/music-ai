#!/usr/bin/env python3
"""
music-ai producer
-----------------
Commands:
  transcribe  — Convert freestyle recording to clean lyrics
  analyze     — Analyze a reference beat (BPM, key, structure)
  beat        — Generate an LMMS beat project from scratch
  autotune    — Apply pitch correction to vocals
  all         — Run full pipeline: analyze + beat + autotune + mix guide
"""
import os
import sys
import click
from colorama import init, Fore, Style

init(autoreset=True)

BANNER = f"""
{Fore.CYAN}+==========================================+
|         music-ai producer               |
|  Freestyle -> Beat -> Autotune -> Track  |
+==========================================+{Style.RESET_ALL}
"""

def info(msg):  print(Fore.CYAN   + "[•] " + Style.RESET_ALL + msg)
def ok(msg):    print(Fore.GREEN  + "[✓] " + Style.RESET_ALL + msg)
def warn(msg):  print(Fore.YELLOW + "[!] " + Style.RESET_ALL + msg)
def err(msg):   print(Fore.RED    + "[✗] " + Style.RESET_ALL + msg)
def step(n, t): print(f"\n{Fore.MAGENTA}── Step {n} ──{Style.RESET_ALL} {t}")


@click.group()
def cli():
    print(BANNER)


# ── transcribe ────────────────────────────────────────────────────────────────

@cli.command()
@click.argument("audio_file")
@click.option("--model", default="base", show_default=True,
              type=click.Choice(["tiny","base","small","medium"]),
              help="Whisper model size. 'base' is fast and accurate enough.")
@click.option("--out", default=None, help="Save lyrics to this .txt file.")
def transcribe(audio_file, model, out):
    """Transcribe a freestyle recording to text lyrics."""
    from modules.transcribe import transcribe as do_transcribe, format_lyrics

    info(f"Transcribing: {audio_file}")
    result = do_transcribe(audio_file, model_size=model)
    lyrics = format_lyrics(result)

    print(f"\n{Fore.WHITE}── Transcription ──{Style.RESET_ALL}\n")
    print(lyrics)

    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(lyrics)
        ok(f"Saved to: {out}")
    else:
        default_out = os.path.splitext(audio_file)[0] + "_lyrics.txt"
        with open(default_out, "w", encoding="utf-8") as f:
            f.write(lyrics)
        ok(f"Lyrics saved to: {default_out}")


# ── analyze ───────────────────────────────────────────────────────────────────

@cli.command()
@click.argument("audio_file")
def analyze(audio_file):
    """Analyze a reference beat — BPM, key, camelot, structure."""
    from modules.beat_analyzer import analyze as do_analyze, print_report

    info(f"Analyzing: {audio_file}")
    data = do_analyze(audio_file)
    print_report(data)

    out = os.path.splitext(audio_file)[0] + "_analysis.txt"
    with open(out, "w") as f:
        for k, v in data.items():
            f.write(f"{k}: {v}\n")
    ok(f"Full analysis saved to: {out}")
    return data


# ── beat ──────────────────────────────────────────────────────────────────────

@cli.command()
@click.option("--bpm",   default=89,            show_default=True, help="Tempo in BPM")
@click.option("--key",   default="Bb minor",    show_default=True, help="Musical key")
@click.option("--style", default="melodic trap",show_default=True,
              type=click.Choice(["melodic trap","boom bap","drill"]),
              help="Beat style / drum pattern")
@click.option("--title", default="My Track",    show_default=True, help="Project name")
@click.option("--out",   default=None, help="Output .mmp file path")
def beat(bpm, key, style, title, out):
    """Generate an LMMS beat project file from scratch."""
    from modules.lmms_generator import generate_project

    if not out:
        safe_title = title.replace(" ", "_").lower()
        out = os.path.join(os.getcwd(), f"{safe_title}_{int(bpm)}bpm.mmp")

    info(f"Generating {style} beat — {bpm} BPM, {key}")
    generate_project(out, bpm=bpm, key=key, title=title, style=style)
    ok(f"LMMS project saved → {out}")

    print(f"""
{Fore.YELLOW}Next steps:{Style.RESET_ALL}
  1. Open LMMS
  2. File → Open → select {os.path.basename(out)}
  3. Listen to the beat pattern
  4. Replace placeholder samples with your own (kick, snare, hi-hat WAVs)
  5. Tell me what to change — I'll regenerate with your feedback
""")


# ── autotune ──────────────────────────────────────────────────────────────────

@cli.command()
@click.argument("vocals_file")
@click.option("--key",      default="Bb minor", show_default=True)
@click.option("--strength", default=0.65,       show_default=True, type=float)
@click.option("--out",      default=None,       help="Output WAV path")
def autotune(vocals_file, key, strength, out):
    """Apply natural pitch correction to a vocal file."""
    import subprocess, shutil, glob

    # Find ffmpeg
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        matches = glob.glob(
            os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*\**\ffmpeg.exe"),
            recursive=True,
        )
        ffmpeg = matches[0] if matches else None
    if not ffmpeg:
        err("ffmpeg not found. Install: winget install --id Gyan.FFmpeg -e")
        sys.exit(1)

    from modules.transcribe import transcribe  # reuse import check
    from modules.beat_analyzer import analyze  # reuse import check

    from vocal_mix_agent_autotune import run_autotune_pipeline
    run_autotune_pipeline(vocals_file, key, strength, out, ffmpeg)


# ── all (full pipeline) ───────────────────────────────────────────────────────

@cli.command(name="all")
@click.option("--freestyle", default=None, help="Path to freestyle recording")
@click.option("--reference", default=None, help="Path to reference beat to analyze")
@click.option("--vocals",    default=None, help="Path to clean vocals for autotune")
@click.option("--bpm",       default=89,   show_default=True)
@click.option("--key",       default="Bb minor", show_default=True)
@click.option("--style",     default="melodic trap", show_default=True,
              type=click.Choice(["melodic trap","boom bap","drill"]))
@click.option("--title",     default="My Track", show_default=True)
def run_all(freestyle, reference, vocals, bpm, key, style, title):
    """Run the full pipeline: transcribe → analyze → generate beat → autotune."""
    results = {}

    if freestyle:
        step(1, "Transcribing freestyle...")
        from modules.transcribe import transcribe as do_t, format_lyrics
        result = do_t(freestyle)
        lyrics = format_lyrics(result)
        out_txt = os.path.splitext(freestyle)[0] + "_lyrics.txt"
        with open(out_txt, "w", encoding="utf-8") as f:
            f.write(lyrics)
        ok(f"Lyrics saved → {out_txt}")
        results["lyrics"] = out_txt

    if reference:
        step(2, "Analyzing reference beat...")
        from modules.beat_analyzer import analyze as do_a, print_report
        data = do_a(reference)
        print_report(data)
        bpm   = data["bpm"]
        key   = data["key"]
        results["analysis"] = data

    step(3, f"Generating {style} beat — {bpm} BPM, {key}...")
    from modules.lmms_generator import generate_project
    safe = title.replace(" ", "_").lower()
    beat_out = os.path.join(os.getcwd(), f"{safe}_{int(bpm)}bpm.mmp")
    generate_project(beat_out, bpm=bpm, key=key, title=title, style=style)
    ok(f"LMMS project → {beat_out}")
    results["beat"] = beat_out

    if vocals:
        step(4, "Applying autotune to vocals...")
        # inline autotune to avoid circular import
        import glob, shutil, subprocess
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            matches = glob.glob(
                os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*\**\ffmpeg.exe"),
                recursive=True,
            )
            ffmpeg = matches[0] if matches else None

        if ffmpeg:
            from modules.beat_analyzer import analyze as _a
            from vocal_mix_agent_modules_utils import parse_key
        else:
            warn("ffmpeg not found — skipping autotune")

    print(f"""
{Fore.GREEN}═══════════════════════════════════{Style.RESET_ALL}
{Fore.WHITE}  Pipeline complete. Files ready:  {Style.RESET_ALL}
{Fore.GREEN}═══════════════════════════════════{Style.RESET_ALL}""")
    for k, v in results.items():
        print(f"  {k:12} → {v}")

    print(f"""
{Fore.YELLOW}Your next move:{Style.RESET_ALL}
  1. Open {os.path.basename(beat_out)} in LMMS
  2. Add your drum samples and tweak the melody
  3. Record your clean vocals over the beat
  4. Run: python produce.py autotune vocals.wav --key "{key}"
  5. Import both into BandLab → mix → master → ship
""")


if __name__ == "__main__":
    cli()
