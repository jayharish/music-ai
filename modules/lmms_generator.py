"""
Generate an LMMS .mmp project file from beat parameters.
LMMS project files are XML — fully programmable.
"""
import xml.etree.ElementTree as ET
import xml.dom.minidom
import os


# 808 drum pattern for melodic trap (16 steps, 1=hit, 0=silence)
DEFAULT_PATTERNS = {
    "kick":   [1,0,0,0, 0,0,0,0, 1,0,0,0, 0,0,0,0],
    "snare":  [0,0,0,0, 1,0,0,0, 0,0,0,0, 1,0,0,0],
    "hihat":  [1,0,1,0, 1,0,1,0, 1,0,1,0, 1,0,1,0],
    "open_hh":[0,0,0,0, 0,0,1,0, 0,0,0,0, 0,0,1,0],
}

# Bb minor scale MIDI notes for melody (starting at C3=48)
BB_MINOR_MELODY = [46, 48, 49, 51, 53, 54, 56, 58]  # Bb2 through Bb3

SCALE_MIDI = {
    "Bb minor": [46,48,49,51,53,54,56,58],
    "C minor":  [48,50,51,53,55,56,58,60],
    "F minor":  [53,55,56,58,60,61,63,65],
    "G minor":  [43,45,46,48,50,51,53,55],
    "A minor":  [45,47,48,50,52,53,55,57],
    "D minor":  [50,52,53,55,57,58,60,62],
}


def _make_beat_track(parent, name, pattern_steps, sample_path, volume=100):
    """Add a beat+bassline instrument track."""
    track = ET.SubElement(parent, "track", {
        "type": "0", "name": name, "vol": str(volume),
        "muted": "0", "color": "",
    })
    ET.SubElement(track, "instrumenttrack", {
        "vol": str(volume), "pan": "0", "pitch": "0",
        "usemastervelocity": "1", "name": name,
    })
    bb = ET.SubElement(track, "bbtco", {
        "pos": "0", "len": "768", "muted": "0",
    })
    pattern = ET.SubElement(bb, "pattern")
    for step_idx, hit in enumerate(pattern_steps):
        if hit:
            pos = step_idx * 48  # 48 ticks per 16th note
            ET.SubElement(pattern, "note", {
                "pos": str(pos), "len": "48",
                "key": "57", "vol": "100", "pan": "0",
            })
    return track


def _make_melody_track(parent, name, note_sequence, key="Bb minor", volume=80):
    """Add a melody/pad instrument track with a simple note sequence."""
    notes = SCALE_MIDI.get(key, BB_MINOR_MELODY)
    track = ET.SubElement(parent, "track", {
        "type": "0", "name": name, "vol": str(volume),
        "muted": "0", "color": "",
    })
    seg = ET.SubElement(track, "segment", {
        "pos": "0", "len": str(len(note_sequence) * 192),
        "name": name,
    })
    pattern = ET.SubElement(seg, "pattern")
    pos = 0
    for idx, degree in enumerate(note_sequence):
        midi_note = notes[degree % len(notes)]
        ET.SubElement(pattern, "note", {
            "pos": str(pos), "len": "192",
            "key": str(midi_note), "vol": "90", "pan": "0",
        })
        pos += 192
    return track


def generate_project(
    output_path: str,
    bpm: float = 89,
    key: str = "Bb minor",
    title: str = "My Track",
    style: str = "melodic trap",
):
    """
    Generate an LMMS .mmp project file.

    Args:
        output_path: Where to save the .mmp file
        bpm:         Tempo
        key:         Musical key (e.g. 'Bb minor')
        title:       Project name
        style:       Hint for pattern variation ('melodic trap', 'boom bap', 'drill')
    """
    # Style-based pattern variations
    if "drill" in style.lower():
        patterns = {
            "kick":   [1,0,0,1, 0,0,0,0, 1,0,0,1, 0,0,0,0],
            "snare":  [0,0,0,0, 1,0,0,0, 0,0,0,0, 1,0,1,0],
            "hihat":  [1,1,1,1, 1,1,1,1, 1,1,1,1, 1,1,1,1],
            "open_hh":[0,0,0,0, 0,0,0,1, 0,0,0,0, 0,0,0,1],
        }
        melody_seq = [0, 2, 4, 2, 5, 4, 2, 0]
    elif "boom bap" in style.lower():
        patterns = {
            "kick":   [1,0,0,0, 1,0,0,0, 0,0,1,0, 0,0,0,0],
            "snare":  [0,0,0,0, 1,0,0,0, 0,0,0,0, 1,0,0,0],
            "hihat":  [0,1,0,1, 0,1,0,1, 0,1,0,1, 0,1,0,1],
            "open_hh":[0,0,0,0, 0,0,1,0, 0,0,0,0, 0,0,0,1],
        }
        melody_seq = [0, 3, 5, 3, 0, 5, 3, 5]
    else:  # melodic trap (default)
        patterns = DEFAULT_PATTERNS
        melody_seq = [0, 2, 3, 5, 3, 2, 0, 5]

    # Root XML
    root = ET.Element("lmms-project", {
        "version": "1.0", "type": "song",
        "creator": "vocal-mix-agent", "creatorversion": "1.2.2",
    })

    # Head
    head = ET.SubElement(root, "head")
    ET.SubElement(head, "bpm", {"value": str(int(bpm))})
    ET.SubElement(head, "mastervol", {"value": "100"})
    ET.SubElement(head, "masterpitch", {"value": "0"})
    ET.SubElement(head, "timesig_numerator", {"value": "4"})
    ET.SubElement(head, "timesig_denominator", {"value": "4"})

    # Song
    song = ET.SubElement(root, "song")
    trackcontainer = ET.SubElement(song, "trackcontainer", {
        "type": "song", "name": title,
    })

    # Beat+Bassline container track
    bb_track = ET.SubElement(trackcontainer, "track", {
        "type": "1", "name": "Beat + Bassline",
        "vol": "100", "muted": "0", "color": "",
    })
    bb_seg = ET.SubElement(bb_track, "bbtco", {
        "pos": "0", "len": "768", "muted": "0",
    })

    # Beat+Bassline editor
    bb_editor = ET.SubElement(bb_track, "bbtrack", {"name": title})

    for drum_name, pattern in patterns.items():
        drum_track = ET.SubElement(bb_editor, "track", {
            "type": "0", "name": drum_name.upper(),
            "vol": "100", "muted": "0",
        })
        inst = ET.SubElement(drum_track, "instrumenttrack", {
            "vol": "100", "pan": "0", "name": drum_name.upper(),
        })
        plugin = ET.SubElement(inst, "plugin", {"name": "audiofileprocessor"})
        # Placeholder — user replaces with their sample
        ET.SubElement(plugin, "audiofileprocessor", {
            "amplitude": "100", "loop": "0", "reversed": "0",
            "filename": f":/samples/{drum_name}.wav",
        })
        # Pattern steps
        bbtco = ET.SubElement(drum_track, "bbtco", {
            "pos": "0", "len": "768", "muted": "0",
        })
        pat = ET.SubElement(bbtco, "pattern")
        for i, hit in enumerate(pattern):
            if hit:
                ET.SubElement(pat, "note", {
                    "pos": str(i * 48), "len": "48",
                    "key": "57", "vol": "100", "pan": "0",
                })

    # Melody track
    melody_track = ET.SubElement(trackcontainer, "track", {
        "type": "0", "name": "MELODY / PAD",
        "vol": "80", "muted": "0", "color": "",
    })
    mel_inst = ET.SubElement(melody_track, "instrumenttrack", {
        "vol": "80", "pan": "0", "name": "MELODY",
    })
    ET.SubElement(mel_inst, "plugin", {"name": "tripleoscillator"})

    mel_seg = ET.SubElement(melody_track, "segment", {
        "pos": "0", "len": str(len(melody_seq) * 192), "name": "Melody",
    })
    mel_pat = ET.SubElement(mel_seg, "pattern")
    notes = SCALE_MIDI.get(key, BB_MINOR_MELODY)
    pos = 0
    for degree in melody_seq:
        midi_note = notes[degree % len(notes)]
        ET.SubElement(mel_pat, "note", {
            "pos": str(pos), "len": "192",
            "key": str(midi_note), "vol": "90", "pan": "0",
        })
        pos += 192

    # Pretty-print XML
    xml_str = ET.tostring(root, encoding="unicode")
    dom = xml.dom.minidom.parseString(xml_str)
    pretty = dom.toprettyxml(indent="  ")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(pretty)

    return output_path
