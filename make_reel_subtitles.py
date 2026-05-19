#!/usr/bin/env python3
import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).with_name(".deps")))

from faster_whisper import WhisperModel
from PIL import Image, ImageDraw, ImageFilter, ImageFont


ROOT = Path(__file__).resolve().parent
DEFAULT_INPUT_NAME = "video input.TS.mp4"
INPUT = ROOT / DEFAULT_INPUT_NAME
AUDIO = Path("/private/tmp/reel_audio.wav")
TRANSCRIPT = ROOT / "transcript.json"
ASS = ROOT / "dynamic_subtitles.ass"
FILTER_ASS = Path("/private/tmp/dynamic_subtitles.ass")
FRAME_DIR = Path("/private/tmp/reel_caption_frames")
OUTPUT = ROOT / "video input.TS.subtitled.mp4"
BASE_OUTPUT = ROOT / "video input.TS.reel_base.mp4"
AE_DATA = ROOT / "after_effects_caption_data.json"
AE_SCRIPT = ROOT / "reel_subtitles_after_effects.jsx"
AE_PROJECT = ROOT / "video input.TS.editable_subtitles.aep"
MODEL_NAME = "large-v3-turbo"
LANGUAGE = "fr"
FPS = 30000 / 1001
WIDTH = 1080
HEIGHT = 1920
TEXT_FONT_PATH = "/System/Library/Fonts/Supplemental/Arial Black.ttf"
EMOJI_FONT_PATH = "/System/Library/Fonts/Apple Color Emoji.ttc"
EMOJI_CENTER = (WIDTH / 2, HEIGHT * 0.43)
CAPTION_BASELINE_Y = 1268
CAPTION_FONT_SIZE = 45
CAPTION_LINE_HEIGHT = 58
PINK = (255, 151, 166, 255)
LIME = (208, 255, 48, 255)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Cree une video verticale sous-titree a partir d'un fichier video."
    )
    parser.add_argument(
        "video",
        nargs="?",
        default=DEFAULT_INPUT_NAME,
        help=f"Nom ou chemin de la video a sous-titrer. Par defaut: {DEFAULT_INPUT_NAME}",
    )
    parser.add_argument(
        "--force-transcript",
        action="store_true",
        help="Force une nouvelle transcription, meme si un fichier de transcript existe deja.",
    )
    return parser.parse_args()


def safe_filename_stem(path):
    safe = "".join(char if char.isalnum() or char in "._-" else "_" for char in path.stem)
    return safe.strip("._") or "video"


def resolve_input_path(video_arg):
    path = Path(video_arg).expanduser()
    if not path.is_absolute():
        path = ROOT / path
    return path.resolve()


def configure_paths(video_arg):
    global INPUT, AUDIO, TRANSCRIPT, ASS, FILTER_ASS, FRAME_DIR
    global OUTPUT, BASE_OUTPUT, AE_DATA, AE_SCRIPT, AE_PROJECT

    INPUT = resolve_input_path(video_arg)
    if not INPUT.exists():
        raise SystemExit(f"Video introuvable: {INPUT}")
    if not INPUT.is_file():
        raise SystemExit(f"Ce chemin n'est pas une video: {INPUT}")

    is_default_input = INPUT == (ROOT / DEFAULT_INPUT_NAME).resolve()
    stem = INPUT.stem
    safe_stem = safe_filename_stem(INPUT)

    AUDIO = Path("/private/tmp") / f"{safe_stem}.reel_audio.wav"
    FILTER_ASS = Path("/private/tmp") / f"{safe_stem}.dynamic_subtitles.ass"
    FRAME_DIR = Path("/private/tmp") / f"{safe_stem}.reel_caption_frames"

    if is_default_input:
        TRANSCRIPT = ROOT / "transcript.json"
        ASS = ROOT / "dynamic_subtitles.ass"
        OUTPUT = ROOT / "video input.TS.subtitled.mp4"
        BASE_OUTPUT = ROOT / "video input.TS.reel_base.mp4"
        AE_DATA = ROOT / "after_effects_caption_data.json"
        AE_SCRIPT = ROOT / "reel_subtitles_after_effects.jsx"
        AE_PROJECT = ROOT / "video input.TS.editable_subtitles.aep"
        return

    TRANSCRIPT = ROOT / f"{stem}.transcript.json"
    ASS = ROOT / f"{stem}.dynamic_subtitles.ass"
    OUTPUT = ROOT / f"{stem}.subtitled.mp4"
    BASE_OUTPUT = ROOT / f"{stem}.reel_base.mp4"
    AE_DATA = ROOT / f"{stem}.after_effects_caption_data.json"
    AE_SCRIPT = ROOT / f"{stem}.reel_subtitles_after_effects.jsx"
    AE_PROJECT = ROOT / f"{stem}.editable_subtitles.aep"


def source_signature():
    stat = INPUT.stat()
    return {
        "path": str(INPUT),
        "size": stat.st_size,
        "mtime": int(stat.st_mtime),
    }


def transcript_is_for_current_video(payload):
    return (
        payload.get("model") == MODEL_NAME
        and payload.get("language") == LANGUAGE
        and payload.get("source") == source_signature()
    )


def sh(args):
    subprocess.run(args, check=True)


def clean_word(word):
    return word.strip()


def normalize_words(words):
    normalized = []
    for word in words:
        text = word["word"].strip()
        if not text:
            continue
        if text.startswith("-") and normalized:
            normalized[-1]["word"] += text
            normalized[-1]["end"] = word["end"]
            normalized[-1]["probability"] = min(
                normalized[-1].get("probability", 1.0),
                word.get("probability", 1.0),
            )
            continue
        normalized.append(dict(word))
    return normalized


def ass_escape(text):
    return text.replace("\\", "\\\\").replace("{", r"\{").replace("}", r"\}")


def ass_time(seconds):
    seconds = max(0.0, float(seconds))
    cs = int(round(seconds * 100))
    h = cs // 360000
    cs %= 360000
    m = cs // 6000
    cs %= 6000
    s = cs // 100
    cs %= 100
    return f"{h:d}:{m:02d}:{s:02d}.{cs:02d}"


def group_words(words, index, max_words=5, max_chars=28):
    start = index
    while start > 0 and index - start < 2:
        start -= 1

    end = index + 1
    while end < len(words) and end - start < max_words:
        candidate = " ".join(w["word"] for w in words[start : end + 1])
        if len(candidate) > max_chars and end > index + 1:
            break
        end += 1

    while index - start > 2:
        start += 1
    return start, end


def build_ass(words, duration):
    header = """[Script Info]
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Reel,Arial,92,&H00FFFFFF,&H00FFFFFF,&H00111111,&H90000000,-1,0,0,0,100,100,0,0,1,7,2,2,80,80,380,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for i, word in enumerate(words):
        start = word["start"]
        next_start = words[i + 1]["start"] if i + 1 < len(words) else duration
        end = max(word["end"], next_start - 0.02, start + 0.12)
        end = min(end, duration)
        if end <= start:
            continue

        group_start, group_end = group_words(words, i)
        parts = []
        for j in range(group_start, group_end):
            text = ass_escape(words[j]["word"].upper())
            if j == i:
                parts.append(r"{\c&H18D7FF&\3c&H0C0C0C&}" + text + r"{\c&HFFFFFF&\3c&H111111&}")
            else:
                parts.append(text)
        caption = " ".join(parts)
        events.append(
            f"Dialogue: 0,{ass_time(start)},{ass_time(end)},Reel,,0,0,0,,{caption}"
        )
    return header + "\n".join(events) + "\n"


def event_end(words, index, duration):
    start = words[index]["start"]
    next_start = words[index + 1]["start"] if index + 1 < len(words) else duration
    return min(duration, max(words[index]["end"], next_start - 0.02, start + 0.12))


def active_word_index(words, t, duration):
    for i, word in enumerate(words):
        if word["start"] <= t < event_end(words, i, duration):
            return i
    return None


def chunk_emoji(text):
    lower = text.lower()
    if "bière" in lower:
        return "🍺"
    if "préfères" in lower:
        return "🤔"
    if "viens" in lower or "ici" in lower:
        return "📍"
    if "ça va" in lower:
        return "👌"
    if "parler" in lower or "sous-titre" in lower:
        return "🎙️"
    return "✨"


def build_caption_chunks(words, duration, max_words=5, max_chars=30):
    chunks = []
    start = 0
    while start < len(words):
        end = start
        char_count = 0
        while end < len(words):
            token = words[end]["word"]
            proposed = char_count + len(token) + (1 if end > start else 0)
            punctuation_break = token.endswith((".", "?", "!"))
            if end > start and (end - start >= max_words or proposed > max_chars):
                break
            end += 1
            char_count = proposed
            if punctuation_break and end - start >= 3:
                break

        if end <= start:
            end = start + 1

        text = " ".join(w["word"] for w in words[start:end])
        chunks.append(
            {
                "start_index": start,
                "end_index": end,
                "start": words[start]["start"],
                "end": words[end]["start"] if end < len(words) else duration,
                "emoji": chunk_emoji(text),
            }
        )
        start = end

    for i, chunk in enumerate(chunks):
        natural_end = chunks[i + 1]["start"] if i + 1 < len(chunks) else duration
        chunk["end"] = min(duration, natural_end)
    return chunks


def active_chunk(chunks, t):
    for chunk in chunks:
        if chunk["start"] <= t < chunk["end"]:
            return chunk
    return None


def text_width(draw, text, font):
    if not text:
        return 0
    box = draw.textbbox((0, 0), text, font=font, stroke_width=0)
    return box[2] - box[0]


def text_height(draw, text, font):
    if not text:
        return 0
    box = draw.textbbox((0, 0), text, font=font, stroke_width=0)
    return box[3] - box[1]


def measure_line_width(draw, line, font):
    space_width = text_width(draw, " ", font)
    return sum(text_width(draw, text, font) for text, _ in line) + space_width * max(0, len(line) - 1)


def layout_two_lines(draw, words, chunk, active_index, font, max_width=920):
    tokens = [
        (words[i]["word"].upper(), i == active_index)
        for i in range(chunk["start_index"], chunk["end_index"])
    ]
    if len(tokens) == 1:
        return [tokens, []]

    best_split = 1
    best_score = float("inf")
    for split in range(1, len(tokens)):
        first = tokens[:split]
        second = tokens[split:]
        w1 = measure_line_width(draw, first, font)
        w2 = measure_line_width(draw, second, font)
        overflow = max(0, w1 - max_width) + max(0, w2 - max_width)
        score = abs(w1 - w2) + overflow * 4
        if score < best_score:
            best_score = score
            best_split = split
    return [tokens[:best_split], tokens[best_split:]]


def make_outlined_emoji(emoji, emoji_font):
    canvas_size = 260
    emoji_layer = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    emoji_draw = ImageDraw.Draw(emoji_layer)
    box = emoji_draw.textbbox((0, 0), emoji, font=emoji_font, embedded_color=True)
    emoji_x = (canvas_size - (box[2] - box[0])) / 2 - box[0]
    emoji_y = (canvas_size - (box[3] - box[1])) / 2 - box[1]
    emoji_draw.text((emoji_x, emoji_y), emoji, font=emoji_font, embedded_color=True)

    alpha = emoji_layer.getchannel("A")
    outline_alpha = alpha
    for _ in range(8):
        outline_alpha = outline_alpha.filter(ImageFilter.MaxFilter(5))

    shadow_alpha = alpha
    for _ in range(8):
        shadow_alpha = shadow_alpha.filter(ImageFilter.MaxFilter(5))
    shadow_alpha = shadow_alpha.filter(ImageFilter.GaussianBlur(5))

    sticker = Image.new("RGBA", (canvas_size + 42, canvas_size + 42), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 96))
    shadow.putalpha(shadow_alpha)
    outline = Image.new("RGBA", (canvas_size, canvas_size), LIME)
    outline.putalpha(outline_alpha)
    sticker.alpha_composite(shadow, (29, 31))
    sticker.alpha_composite(outline, (21, 21))
    sticker.alpha_composite(emoji_layer, (21, 21))
    return sticker


def render_center_emoji(image, chunk, t, emoji_font):
    emoji = chunk.get("emoji", "✨")
    local = max(0.0, t - chunk["start"])
    phase = local / max(0.25, chunk["end"] - chunk["start"])
    pop = min(1.0, local / 0.18)
    wobble = math.sin(phase * math.pi * 5.0)
    scale = 0.75 + 0.30 * pop + 0.05 * wobble
    angle = 7.0 * math.sin(phase * math.pi * 4.0)
    center_x, center_y = EMOJI_CENTER
    center_x += 35 * math.sin(phase * math.pi * 2.0)
    center_y += 20 * math.sin(phase * math.pi * 3.0)

    sticker = make_outlined_emoji(emoji, emoji_font)
    scaled = sticker.resize(
        (max(1, int(sticker.width * scale)), max(1, int(sticker.height * scale))),
        Image.Resampling.LANCZOS,
    )
    rotated = scaled.rotate(angle, expand=True, resample=Image.Resampling.BICUBIC)
    image.alpha_composite(
        rotated,
        (int(center_x - rotated.width / 2), int(center_y - rotated.height / 2)),
    )


def render_caption_frame(words, chunk, active_index, t, font, emoji_font):
    image = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    if chunk is None:
        return image

    draw = ImageDraw.Draw(image)
    lines = layout_two_lines(draw, words, chunk, active_index, font)
    space_width = text_width(draw, " ", font)
    line_height = CAPTION_LINE_HEIGHT
    line_widths = [measure_line_width(draw, line, font) if line else 0 for line in lines]

    render_center_emoji(image, chunk, t, emoji_font)

    visible_lines = [line for line in lines if line]
    y = CAPTION_BASELINE_Y - ((len(visible_lines) - 1) * line_height / 2)
    for line, measured_width in zip(lines, line_widths):
        if not line:
            continue
        x = (WIDTH - measured_width) / 2
        for text, active in line:
            word_width = text_width(draw, text, font)
            if active:
                pill_pad_x = 13
                pill_pad_y = 5
                draw.rounded_rectangle(
                    (
                        x - pill_pad_x,
                        y - pill_pad_y,
                        x + word_width + pill_pad_x,
                        y + text_height(draw, text, font) + pill_pad_y,
                    ),
                    radius=8,
                    fill=PINK,
                )
            draw.text(
                (x + 2, y + 3),
                text,
                font=font,
                fill=(0, 0, 0, 86),
                stroke_width=0,
            )
            draw.text(
                (x, y),
                text,
                font=font,
                fill=(255, 255, 255, 255),
                stroke_width=2,
                stroke_fill=(255, 255, 255, 130),
            )
            x += word_width + space_width
        y += line_height
    return image


def render_caption_frames(words, duration):
    if FRAME_DIR.exists():
        shutil.rmtree(FRAME_DIR)
    FRAME_DIR.mkdir(parents=True, exist_ok=True)

    chunks = build_caption_chunks(words, duration)
    font = ImageFont.truetype(TEXT_FONT_PATH, CAPTION_FONT_SIZE)
    emoji_font = ImageFont.truetype(EMOJI_FONT_PATH, 160)
    total_frames = int(math.ceil(duration * FPS))
    for frame_index in range(total_frames):
        t = frame_index / FPS
        chunk = active_chunk(chunks, t)
        active_index = active_word_index(words, t, duration)
        if chunk and (active_index is None or not (chunk["start_index"] <= active_index < chunk["end_index"])):
            active_index = None
        frame = render_caption_frame(words, chunk, active_index, t, font, emoji_font)
        frame.save(FRAME_DIR / f"frame_{frame_index:05d}.png")
    return chunks


def render_base_video():
    sh([
        "ffmpeg",
        "-y",
        "-i",
        str(INPUT),
        "-map",
        "0:v:0",
        "-map",
        "0:a:0?",
        "-vf",
        "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        str(BASE_OUTPUT),
    ])


def layout_chunk_for_export(draw, words, chunk, font):
    lines = layout_two_lines(draw, words, chunk, None, font)
    space_width = text_width(draw, " ", font)
    line_height = CAPTION_LINE_HEIGHT
    line_widths = [measure_line_width(draw, line, font) if line else 0 for line in lines]
    visible_lines = [line for line in lines if line]
    y0 = CAPTION_BASELINE_Y - ((len(visible_lines) - 1) * line_height / 2)

    exported_lines = []
    for line_number, (line, measured_width) in enumerate(zip(lines, line_widths)):
        x = (WIDTH - measured_width) / 2
        y = y0 + line_number * line_height
        exported_words = []
        for text, _ in line:
            word_width = text_width(draw, text, font)
            exported_words.append(
                {
                    "text": text,
                    "x": x,
                    "y": y,
                    "width": word_width,
                    "height": text_height(draw, text, font),
                    "center": [x + word_width / 2, y + line_height / 2],
                }
            )
            x += word_width + space_width
        exported_lines.append(exported_words)

    return {
        "box": {
            "center": [WIDTH / 2, CAPTION_BASELINE_Y + 20],
            "size": [max(line_widths) if line_widths else 0, len(visible_lines) * line_height],
            "roundness": 0,
        },
        "lines": exported_lines,
    }


def build_export_data(words, chunks, duration):
    font = ImageFont.truetype(TEXT_FONT_PATH, CAPTION_FONT_SIZE)
    image = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    export_chunks = []
    for chunk_index, chunk in enumerate(chunks):
        layout = layout_chunk_for_export(draw, words, chunk, font)
        flat_layout_words = [item for line in layout["lines"] for item in line]
        chunk_words = []
        for offset, word_index in enumerate(range(chunk["start_index"], chunk["end_index"])):
            word = words[word_index]
            layout_word = flat_layout_words[offset]
            chunk_words.append(
                {
                    "index": word_index,
                    "text": layout_word["text"],
                    "start": word["start"],
                    "end": event_end(words, word_index, duration),
                    "chunkStart": chunk["start"],
                    "chunkEnd": chunk["end"],
                    "center": layout_word["center"],
                    "width": layout_word["width"],
                    "height": layout_word["height"],
                }
            )
        export_chunks.append(
            {
                "index": chunk_index,
                "start": chunk["start"],
                "end": chunk["end"],
                "emoji": chunk["emoji"],
                "emojiCenter": [EMOJI_CENTER[0], EMOJI_CENTER[1]],
                "box": layout["box"],
                "words": chunk_words,
            }
        )

    return {
        "width": WIDTH,
        "height": HEIGHT,
        "fps": FPS,
        "duration": duration,
        "baseVideoPath": str(BASE_OUTPUT),
        "sourceVideoPath": str(INPUT),
        "renderedVideoPath": str(OUTPUT),
        "projectPath": str(AE_PROJECT),
        "fontName": "Arial-Black",
        "highlightColor": [1, 0.592, 0.651],
        "stickerOutlineColor": [0.816, 1, 0.188],
        "emojiFontName": "AppleColorEmoji",
        "textFontSize": CAPTION_FONT_SIZE,
        "emojiFontSize": 155,
        "chunks": export_chunks,
    }


def ae_js_string(value):
    return json.dumps(value, ensure_ascii=True)


def write_after_effects_script(data):
    AE_DATA.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    script = f"""#target aftereffects
(function () {{
    var data = {ae_js_string(data)};

    function importFootage(path) {{
        var file = File(path);
        if (!file.exists) {{
            throw new Error("Missing footage: " + path);
        }}
        var options = new ImportOptions(file);
        return app.project.importFile(options);
    }}

    function setTextStyle(layer, size, color, strokeWidth, fontName) {{
        var textProp = layer.property("Source Text");
        var doc = textProp.value;
        doc.fontSize = size;
        doc.applyFill = true;
        doc.fillColor = color;
        doc.applyStroke = strokeWidth > 0;
        doc.strokeColor = [0, 0, 0];
        doc.strokeWidth = strokeWidth;
        doc.justification = ParagraphJustification.CENTER_JUSTIFY;
        try {{ doc.font = fontName; }} catch (err) {{}}
        textProp.setValue(doc);
    }}

    function addText(comp, name, value, size, color, position, inPoint, outPoint, fontName, strokeWidth) {{
        var layer = comp.layers.addText(value);
        layer.name = name;
        layer.inPoint = inPoint;
        layer.outPoint = outPoint;
        setTextStyle(layer, size, color, strokeWidth, fontName);
        layer.property("Transform").property("Anchor Point").expression =
            "var r = sourceRectAtTime(time, false); [r.left + r.width / 2, r.top + r.height / 2];";
        layer.property("Transform").property("Position").setValue(position);
        return layer;
    }}

    function addRoundedBox(comp, name, center, size, roundness, inPoint, outPoint, color, opacity) {{
        var layer = comp.layers.addShape();
        layer.name = name;
        layer.inPoint = inPoint;
        layer.outPoint = outPoint;
        var root = layer.property("ADBE Root Vectors Group");
        var group = root.addProperty("ADBE Vector Group");
        var vectors = group.property("ADBE Vectors Group");
        var rect = vectors.addProperty("ADBE Vector Shape - Rect");
        rect.property("ADBE Vector Rect Size").setValue(size);
        rect.property("ADBE Vector Rect Roundness").setValue(roundness);
        var fill = vectors.addProperty("ADBE Vector Graphic - Fill");
        fill.property("ADBE Vector Fill Color").setValue(color);
        fill.property("ADBE Vector Fill Opacity").setValue(opacity);
        var stroke = vectors.addProperty("ADBE Vector Graphic - Stroke");
        stroke.property("ADBE Vector Stroke Color").setValue([1, 1, 1]);
        stroke.property("ADBE Vector Stroke Opacity").setValue(18);
        stroke.property("ADBE Vector Stroke Width").setValue(2);
        layer.property("Transform").property("Position").setValue(center);
        return layer;
    }}

    function addShadowText(comp, name, value, size, position, inPoint, outPoint, fontName) {{
        var shadow = addText(comp, name + " shadow", value, size, [0, 0, 0], [position[0] + 2, position[1] + 3], inPoint, outPoint, fontName, 0);
        shadow.property("Transform").property("Opacity").setValue(35);
        return shadow;
    }}

    function parentPreserve(layer, parentLayer) {{
        try {{
            layer.setParentWithJump(parentLayer);
        }} catch (err) {{
            layer.parent = parentLayer;
        }}
    }}

    function animateEmojiLayer(layer, startTime, endTime, center, seed) {{
        var duration = Math.max(0.25, endTime - startTime);
        var transform = layer.property("Transform");
        var pos = transform.property("Position");
        var scale = transform.property("Scale");
        var rotation = transform.property("Rotation");
        pos.setValueAtTime(startTime, [center[0], center[1] + 70]);
        pos.setValueAtTime(startTime + Math.min(0.15, duration * 0.25), [center[0], center[1] - 22]);
        pos.setValueAtTime(startTime + Math.min(0.32, duration * 0.45), center);
        pos.setValueAtTime(endTime, [center[0], center[1]]);
        scale.setValueAtTime(startTime, [0, 0]);
        scale.setValueAtTime(startTime + Math.min(0.14, duration * 0.22), [126, 126]);
        scale.setValueAtTime(startTime + Math.min(0.30, duration * 0.42), [100, 100]);
        scale.setValueAtTime(endTime, [104, 104]);
        rotation.setValueAtTime(startTime, -12 + seed);
        rotation.setValueAtTime(startTime + duration * 0.35, 10 - seed);
        rotation.setValueAtTime(startTime + duration * 0.70, -7 + seed);
        rotation.setValueAtTime(endTime, 0);
    }}

    app.beginUndoGroup("Build editable reel subtitles");
    if (!app.project) {{
        app.newProject();
    }}

    var footage = importFootage(data.baseVideoPath);
    var comp = app.project.items.addComp("Editable Reel Subtitles", data.width, data.height, 1, data.duration, data.fps);
    var video = comp.layers.add(footage);
    video.name = "BASE VIDEO";
    video.inPoint = 0;
    video.outPoint = data.duration;
    video.property("Transform").property("Position").setValue([data.width / 2, data.height / 2]);
    video.moveToEnd();

    for (var c = 0; c < data.chunks.length; c++) {{
        var chunk = data.chunks[c];
        var label = ("0" + (c + 1)).slice(-2);
        var captionCtrl = comp.layers.addNull();
        captionCtrl.name = "Caption " + label + " CONTROL - move this block";
        captionCtrl.inPoint = chunk.start;
        captionCtrl.outPoint = chunk.end;
        captionCtrl.property("Transform").property("Position").setValue(chunk.box.center);

        for (var w = 0; w < chunk.words.length; w++) {{
            var word = chunk.words[w];
            var wordLabel = ("0" + (w + 1)).slice(-2);
            var shadow = addShadowText(
                comp,
                "Caption " + label + " word " + wordLabel + " - " + word.text,
                word.text,
                data.textFontSize,
                word.center,
                chunk.start,
                chunk.end,
                data.fontName
            );
            parentPreserve(shadow, captionCtrl);

            var baseWord = addText(
                comp,
                "Caption " + label + " word " + wordLabel + " white - " + word.text,
                word.text,
                data.textFontSize,
                [1, 1, 1],
                word.center,
                chunk.start,
                chunk.end,
                data.fontName,
                1
            );
            parentPreserve(baseWord, captionCtrl);

            var pill = addRoundedBox(
                comp,
                "Caption " + label + " word " + wordLabel + " pink pill - " + word.text,
                word.center,
                [word.width + 26, word.height + 12],
                8,
                word.start,
                word.end,
                data.highlightColor,
                100
            );
            parentPreserve(pill, captionCtrl);

            var highlight = addText(
                comp,
                "Caption " + label + " word " + wordLabel + " HIGHLIGHT - " + word.text,
                word.text,
                data.textFontSize,
                [1, 1, 1],
                word.center,
                word.start,
                word.end,
                data.fontName,
                1
            );
            parentPreserve(highlight, captionCtrl);
        }}

        var emojiCtrl = comp.layers.addNull();
        emojiCtrl.name = "Emoji " + label + " CONTROL - move this sticker";
        emojiCtrl.inPoint = chunk.start;
        emojiCtrl.outPoint = chunk.end;
        emojiCtrl.property("Transform").property("Position").setValue(chunk.emojiCenter);

        var emojiOutline = addText(
            comp,
            "Emoji " + label + " lime outline " + chunk.emoji,
            chunk.emoji,
            data.emojiFontSize,
            data.stickerOutlineColor,
            chunk.emojiCenter,
            chunk.start,
            chunk.end,
            data.emojiFontName,
            20
        );
        animateEmojiLayer(emojiOutline, chunk.start, chunk.end, chunk.emojiCenter, c % 5);
        parentPreserve(emojiOutline, emojiCtrl);

        var emoji = addText(
            comp,
            "Emoji " + label + " " + chunk.emoji,
            chunk.emoji,
            data.emojiFontSize,
            [1, 1, 1],
            chunk.emojiCenter,
            chunk.start,
            chunk.end,
            data.emojiFontName,
            0
        );
        animateEmojiLayer(emoji, chunk.start, chunk.end, chunk.emojiCenter, c % 5);
        parentPreserve(emoji, emojiCtrl);
    }}

    comp.openInViewer();
    app.project.save(File(data.projectPath));
    app.endUndoGroup();
    alert("Editable After Effects project saved:\\n" + data.projectPath);
}}());
"""
    AE_SCRIPT.write_text(script, encoding="utf-8")


def transcribe(force_transcript=False):
    if TRANSCRIPT.exists() and not force_transcript:
        existing = json.loads(TRANSCRIPT.read_text(encoding="utf-8"))
        if transcript_is_for_current_video(existing):
            return existing

    if not AUDIO.exists():
        sh([
            "ffmpeg",
            "-y",
            "-i",
            str(INPUT),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            str(AUDIO),
        ])

    model = WhisperModel(MODEL_NAME, device="cpu", compute_type="int8")
    segments, info = model.transcribe(
        str(AUDIO),
        beam_size=5,
        language=LANGUAGE,
        word_timestamps=True,
        vad_filter=True,
    )

    words = []
    text_parts = []
    for segment in segments:
        if segment.text:
            text_parts.append(segment.text.strip())
        for w in segment.words or []:
            word = clean_word(w.word)
            if not word:
                continue
            words.append(
                {
                    "word": word,
                    "start": float(w.start),
                    "end": float(w.end),
                    "probability": float(w.probability),
                }
            )

    payload = {
        "model": MODEL_NAME,
        "language": info.language,
        "language_probability": info.language_probability,
        "source": source_signature(),
        "duration": info.duration,
        "text": " ".join(text_parts),
        "words": words,
    }
    TRANSCRIPT.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload


def main():
    args = parse_args()
    configure_paths(args.video)

    payload = transcribe(force_transcript=args.force_transcript)
    words = normalize_words(payload["words"])
    if not words:
        raise SystemExit("No words were transcribed.")

    duration = max(payload.get("duration") or 0, words[-1]["end"] + 0.2)
    ass_content = build_ass(words, duration)
    ASS.write_text(ass_content, encoding="utf-8")
    FILTER_ASS.write_text(ass_content, encoding="utf-8")
    chunks = render_caption_frames(words, duration)
    render_base_video()
    write_after_effects_script(build_export_data(words, chunks, duration))

    video_filter = (
        "[1:v]scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920[base];"
        "[base][0:v]overlay=0:0:format=auto,format=yuv420p[v]"
    )
    sh([
        "ffmpeg",
        "-y",
        "-framerate",
        "30000/1001",
        "-i",
        str(FRAME_DIR / "frame_%05d.png"),
        "-i",
        str(INPUT),
        "-filter_complex",
        video_filter,
        "-map",
        "[v]",
        "-map",
        "1:a:0?",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-shortest",
        "-movflags",
        "+faststart",
        str(OUTPUT),
    ])

    print(
        json.dumps(
            {
                "input": str(INPUT),
                "output": str(OUTPUT),
                "base_video": str(BASE_OUTPUT),
                "after_effects_script": str(AE_SCRIPT),
                "transcript_file": str(TRANSCRIPT),
                "transcript": payload["text"],
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
