#!/usr/bin/env python3
"""
Generate Indian-accented voiceovers for every Glean HQ character (9 NPCs + Ask Glean kiosk = 38 lines)
using Google's Gemini Flash TTS API (defaulting to gemini-3.8-flash-tts or better).

Usage:
  python3 scripts/generate-glean-voiceovers.py --dry-run
  python3 scripts/generate-glean-voiceovers.py --api-key-file /path/to/key --only npc-0-0
  python3 scripts/generate-glean-voiceovers.py --api-key-file /path/to/key
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / 'packages' / 'client' / 'public' / 'audio' / 'glean'
MANIFEST_PATH = OUT_DIR / 'manifest.json'
LOCAL_NODE = ROOT / '.tools' / 'node_modules' / '.bin' / 'node'
TSX_CLI = ROOT / 'node_modules' / 'tsx' / 'dist' / 'cli.mjs'

# Ten distinct voices across the 9 Glean HQ characters + the Ask Glean kiosk.
CAST: dict[str, dict[str, str]] = {
    'npc-0': {
        'name': 'Priya',
        'role': 'Glean Sales',
        'voice': 'Kore',
        'fallback_voice': 'Callirrhoe',
        'style': 'warm, upbeat, polished Bengaluru tech sales representative, natural Indian English accent',
    },
    'npc-1': {
        'name': 'Arjun',
        'role': 'Glean Sales',
        'voice': 'Puck',
        'fallback_voice': 'Algenib',
        'style': 'smooth, energetic, persuasive Mumbai enterprise account executive, natural Indian English accent',
    },
    'npc-2': {
        'name': 'Meera',
        'role': 'Glean Sales (Solutions Engineering)',
        'voice': 'Aoede',
        'fallback_voice': 'Despina',
        'style': 'articulate, composed, dryly amused Indian solutions engineer, natural Indian English accent',
    },
    'npc-3': {
        'name': 'Rohan',
        'role': 'Glean Engineering',
        'voice': 'Fenrir',
        'fallback_voice': 'Zubenelgenubi',
        'style': 'brisk, caffeine-fueled software engineer walking through the courtyard, natural Indian English accent',
    },
    'npc-4': {
        'name': 'Ananya',
        'role': 'Glean Engineering',
        'voice': 'Leda',
        'fallback_voice': 'Erinome',
        'style': 'sharp, deadpan systems engineer with crisp comic timing, natural Indian English accent',
    },
    'npc-5': {
        'name': 'Dev',
        'role': 'Glean Engineering',
        'voice': 'Charon',
        'fallback_voice': 'Iapetus',
        'style': 'warm, laid-back deeper-voiced senior engineer relaxing by the fountain, natural Indian English accent',
    },
    'npc-6': {
        'name': 'Mr. Kapoor',
        'role': 'Glean Customer',
        'voice': 'Orus',
        'fallback_voice': 'Rasalgethi',
        'style': 'jovial, distinguished older Indian business executive, natural Indian English accent',
    },
    'npc-7': {
        'name': 'Lakshmi',
        'role': 'Glean Customer',
        'voice': 'Zephyr',
        'fallback_voice': 'Laomedeia',
        'style': 'clear, expressive, cheerfully amused team lead, natural Indian English accent',
    },
    'npc-8': {
        'name': 'Vikram',
        'role': 'Glean Customer',
        'voice': 'Enceladus',
        'fallback_voice': 'Umbriel',
        'style': 'wry, deadpan customer weary from endless meetings, natural Indian English accent',
    },
    'kiosk': {
        'name': 'Glean Assistant',
        'role': 'Ask Glean kiosk',
        'voice': 'Vindemiatrix',
        'fallback_voice': 'Sulafat',
        'style': 'crisp, friendly, helpful Indian-English digital kiosk voice assistant, natural Indian English accent',
    },
}


def load_glean_script() -> list[dict[str, str | int]]:
    node_bin = str(LOCAL_NODE) if LOCAL_NODE.exists() else 'node'
    code = (
        "import { NPCS, KIOSK_RESULTS, ROLE_TITLE } from './packages/shared/src/puzzles/glean-hq.ts'; "
        "console.log(JSON.stringify({ NPCS, KIOSK_RESULTS, ROLE_TITLE }));"
    )
    raw = subprocess.check_output(
        [node_bin, str(TSX_CLI), '--eval', code],
        cwd=str(ROOT),
        text=True,
    )
    data = json.loads(raw)
    clips: list[dict[str, str | int]] = []
    for k, npc in enumerate(data['NPCS']):
        cast = CAST[f'npc-{k}']
        for i, line in enumerate(npc['lines']):
            clips.append({
                'id': f'npc-{k}-{i}',
                'speakerKey': f'npc-{k}',
                'npc': k,
                'name': npc['name'],
                'role': data['ROLE_TITLE'][npc['role']],
                'voice': cast['voice'],
                'fallbackVoice': cast['fallback_voice'],
                'style': cast['style'],
                'text': line,
            })
    for i, line in enumerate(data['KIOSK_RESULTS']):
        cast = CAST['kiosk']
        clips.append({
            'id': f'kiosk-{i}',
            'speakerKey': 'kiosk',
            'npc': -1,
            'name': cast['name'],
            'role': cast['role'],
            'voice': cast['voice'],
            'fallbackVoice': cast['fallback_voice'],
            'style': cast['style'],
            'text': line,
        })
    return clips


def find_bin(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    for candidate in (Path.home() / 'miniconda3' / 'bin' / name, Path('/opt/homebrew/bin') / name, Path('/usr/local/bin') / name):
        if candidate.exists():
            return str(candidate)
    raise RuntimeError(f'Required binary `{name}` was not found on PATH.')


def rank_tts_model(model_name: str) -> tuple[int, int, int, int]:
    name = model_name.removeprefix('models/').lower()
    if 'tts' not in name:
        return (-1, -1, -1, -1)
    m = re.search(r'gemini-(\d+)(?:\.(\d+))?', name)
    major = int(m.group(1)) if m else 0
    minor = int(m.group(2) or 0) if m else 0
    tier = 3 if '-pro' in name else 2 if '-flash' in name and 'lite' not in name else 1 if 'lite' not in name else 0
    stable = 0 if 'preview' in name or 'exp' in name else 1
    return (major, minor, tier, stable)


CANDIDATE_TTS_MODELS = [
    'gemini-3.8-pro-tts',
    'gemini-3.8-flash-tts',
    'gemini-3.8-flash-preview-tts',
    'gemini-3.1-flash-tts-preview',
    'gemini-3.1-flash-tts',
    'gemini-2.5-pro-tts',
    'gemini-2.5-flash-tts',
    'gemini-2.5-pro-preview-tts',
    'gemini-2.5-flash-preview-tts',
]


def model_candidates(client, requested: str) -> list[str]:
    if requested != 'auto':
        return [requested]
    best_38: list[tuple[tuple[int, int, int, int], str]] = []
    other_tts: list[tuple[tuple[int, int, int, int], str]] = []
    try:
        for model in client.models.list():
            short = (getattr(model, 'name', '') or '').removeprefix('models/')
            short = re.sub(r'^publishers/[^/]+/models/', '', short)
            rank = rank_tts_model(short)
            if rank[0] < 0:
                continue
            if (rank[0], rank[1]) >= (3, 8) and rank[2] >= 2:
                best_38.append((rank, short))
            else:
                other_tts.append((rank, short))
    except Exception as exc:
        print(f'Note: models.list() unavailable ({exc.__class__.__name__}); probing newest TTS models directly.', file=sys.stderr)

    ordered: list[str] = []
    for _, name in sorted(best_38, reverse=True):
        if name not in ordered:
            ordered.append(name)
    for name in CANDIDATE_TTS_MODELS:
        if name not in ordered:
            ordered.append(name)
    for _, name in sorted(other_tts, reverse=True):
        if name not in ordered:
            ordered.append(name)
    return ordered


def build_tts_prompt(style: str, text: str) -> str:
    return text


def extract_audio_part(response) -> tuple[bytes, str]:
    for cand in getattr(response, 'candidates', []) or []:
        content = getattr(cand, 'content', None)
        for part in getattr(content, 'parts', []) or []:
            inline = getattr(part, 'inline_data', None)
            if inline and getattr(inline, 'data', None):
                data = inline.data
                if isinstance(data, str):
                    import base64
                    data = base64.b64decode(data)
                return bytes(data), (getattr(inline, 'mime_type', '') or 'audio/L16;codec=pcm;rate=24000')
    raise RuntimeError('Gemini TTS response contained no inline audio payload.')


def encode_mp3(raw_audio: bytes, mime_type: str, out_mp3: Path, ffmpeg_bin: str, ffprobe_bin: str) -> float:
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    mime = mime_type.lower()
    rate_match = re.search(r'rate=(\d+)', mime)
    sample_rate = int(rate_match.group(1)) if rate_match else 24000
    channels_match = re.search(r'channels=(\d+)', mime)
    channels = int(channels_match.group(1)) if channels_match else 1

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        if 'pcm' in mime or 'l16' in mime or mime == 'audio/raw':
            in_file = tmp_path / 'input.pcm'
            in_file.write_bytes(raw_audio)
            in_args = ['-f', 's16le', '-ar', str(sample_rate), '-ac', str(channels), '-i', str(in_file)]
        else:
            ext = '.wav' if 'wav' in mime else '.mp3' if 'mpeg' in mime or 'mp3' in mime else '.ogg' if 'ogg' in mime else '.bin'
            in_file = tmp_path / f'input{ext}'
            in_file.write_bytes(raw_audio)
            in_args = ['-i', str(in_file)]

        subprocess.run(
            [
                ffmpeg_bin, '-y', '-v', 'error',
                *in_args,
                '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11',
                '-ac', '1', '-ar', '24000', '-b:a', '64k',
                str(out_mp3),
            ],
            check=True,
        )
        dur_str = subprocess.check_output(
            [ffprobe_bin, '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nk=1:nw=1', str(out_mp3)],
            text=True,
        ).strip()
        return round(float(dur_str), 2)


def is_transient_error(msg: str) -> bool:
    low = msg.lower()
    return any(tok in low for tok in ('429', '500', '502', '503', '504', 'resource_exhausted', 'unavailable', 'timeout', 'timed out', 'connection', 'no inline audio'))


def synthesize_clip(
    client,
    types_mod,
    model: str,
    clip: dict[str, str | int],
    state: dict[str, bool],
    pure_text: bool = False,
) -> tuple[bytes, str, str]:
    voice = str(clip['voice'])
    for attempt in range(5):
        try:
            speech_kwargs: dict = {
                'voice_config': types_mod.VoiceConfig(
                    prebuilt_voice_config=types_mod.PrebuiltVoiceConfig(voice_name=voice)
                )
            }
            if state.get('use_language_code', True):
                speech_kwargs['language_code'] = 'en-IN'
            config_kwargs: dict = {
                'response_modalities': ['AUDIO'],
                'speech_config': types_mod.SpeechConfig(**speech_kwargs),
            }
            contents = str(clip['text']) if pure_text else build_tts_prompt(str(clip['style']), str(clip['text']))

            config = types_mod.GenerateContentConfig(**config_kwargs)
            resp = client.models.generate_content(
                model=model,
                contents=contents,
                config=config,
            )
            data, mime = extract_audio_part(resp)
            return data, mime, voice
        except Exception as exc:
            msg = str(exc)
            low = msg.lower()
            if state.get('use_language_code', True) and ('language' in low or 'en-in' in low) and ('400' in low or 'invalid' in low or 'unsupported' in low):
                state['use_language_code'] = False
                print('  Note: SpeechConfig.language_code unsupported on this endpoint/model; falling back.', file=sys.stderr)
                continue
            if 'voice' in low and ('400' in low or 'invalid' in low or 'unsupported' in low) and voice != clip['fallbackVoice']:
                voice = str(clip['fallbackVoice'])
                print(f"  Switching {clip['name']} to fallback voice {voice}...", file=sys.stderr)
                continue
            if not is_transient_error(msg) or attempt == 4:
                raise
            wait = 3.0 * (attempt + 1)
            short_msg = msg.replace('\n', ' ')[:100]
            print(f"  Retry {attempt + 1}/4 for {clip['id']} in {wait:.0f}s ({exc.__class__.__name__}: {short_msg})", file=sys.stderr)
            time.sleep(wait)
    raise RuntimeError(f"Failed to synthesize {clip['id']}")


def synthesize_with_probe(
    clients: list[tuple[str, object]],
    types_mod,
    requested_model: str,
    clip: dict[str, str | int],
    state: dict[str, bool],
) -> tuple[object, str, bytes, str, str]:
    last_exc: Exception | None = None
    for endpoint_label, client in clients:
        candidates = model_candidates(client, requested_model)
        for model in candidates:
            try:
                raw_audio, mime_type, used_voice = synthesize_clip(client, types_mod, model, clip, state)
                print(f'Selected endpoint={endpoint_label} model={model}')
                return client, model, raw_audio, mime_type, used_voice
            except Exception as exc:
                last_exc = exc
                msg = str(exc).replace('\n', ' ')[:160]
                print(f'  Probe skipped {endpoint_label}/{model}: {exc.__class__.__name__}: {msg}', file=sys.stderr)
    assert last_exc is not None
    raise last_exc


def main() -> int:
    parser = argparse.ArgumentParser(description='Generate Indian-accented Glean HQ NPC voiceovers.')
    parser.add_argument('--api-key-file', help='Path to file containing the Google API key')
    parser.add_argument('--model', default='auto', help='Gemini TTS model ID (default: auto, prefers >= gemini-3.8-flash-tts)')
    parser.add_argument('--only', help='Only generate one clip ID (e.g. npc-0-0 or kiosk-0)')
    parser.add_argument('--force', action='store_true', help='Regenerate even if the output mp3 already exists')
    parser.add_argument('--dry-run', action='store_true', help='Validate script extraction, cast, and ffmpeg without calling Google API')
    args = parser.parse_args()

    clips = load_glean_script()
    ffmpeg_bin = find_bin('ffmpeg')
    ffprobe_bin = find_bin('ffprobe')

    if args.only:
        selected = [c for c in clips if c['id'] == args.only]
        if not selected:
            print(f'Unknown clip id: {args.only}', file=sys.stderr)
            return 2
    else:
        selected = clips

    if args.dry_run:
        voices = {c['speakerKey']: c['voice'] for c in clips}
        print(f'DRY RUN OK: {len(clips)} lines across {len(voices)} speakers')
        print(f'ffmpeg={ffmpeg_bin} ffprobe={ffprobe_bin}')
        for spk, v in voices.items():
            name = next(c['name'] for c in clips if c['speakerKey'] == spk)
            count = sum(1 for c in clips if c['speakerKey'] == spk)
            print(f'  {spk:6s} | {name:16s} | voice={v:13s} | {count} lines')
        return 0

    api_key = None
    if args.api_key_file:
        api_key = Path(args.api_key_file).read_text(encoding='utf-8').strip()
    elif os.environ.get('GEMINI_API_KEY'):
        api_key = os.environ['GEMINI_API_KEY'].strip()
    elif os.environ.get('GOOGLE_API_KEY'):
        api_key = os.environ['GOOGLE_API_KEY'].strip()
    if not api_key:
        print('Missing API key (--api-key-file, GEMINI_API_KEY, or GOOGLE_API_KEY).', file=sys.stderr)
        return 1

    from google import genai
    from google.genai import types

    clients: list[tuple[str, object]] = [
        ('gemini-dev', genai.Client(api_key=api_key)),
        ('vertex-express', genai.Client(vertexai=True, api_key=api_key)),
    ]

    active_client = clients[0][1]
    model: str | None = None if args.model == 'auto' else args.model
    state = {'use_language_code': True, 'use_system_instruction': False}

    manifest: dict = {'model': model, 'generatedAt': None, 'cast': {}, 'clips': {}}
    if MANIFEST_PATH.exists():
        try:
            existing = json.loads(MANIFEST_PATH.read_text(encoding='utf-8'))
            if isinstance(existing, dict) and isinstance(existing.get('clips'), dict):
                manifest['clips'] = existing['clips']
                manifest['cast'] = existing.get('cast') or {}
                if args.model == 'auto' and isinstance(existing.get('model'), str) and existing['model']:
                    model = existing['model']
        except Exception:
            pass

    print(f'Generating up to {len(selected)} clip(s) (model={model or "auto-probe"})...')

    for i, clip in enumerate(selected, 1):
        clip_id = str(clip['id'])
        out_mp3 = OUT_DIR / f'{clip_id}.mp3'
        if out_mp3.exists() and out_mp3.stat().st_size > 1000 and not args.force and clip_id in manifest['clips']:
            print(f"[{i}/{len(selected)}] Skipping existing {clip_id}")
            continue

        max_expected = max(7.0, len(str(clip['text']).split()) * 0.68 + 3.0)
        duration = 0.0
        used_voice = str(clip['voice'])
        for rec_attempt in range(3):
            pure = rec_attempt > 0
            if model is None:
                active_client, model, raw_audio, mime_type, used_voice = synthesize_with_probe(
                    clients, types, args.model, clip, state
                )
                manifest['model'] = model
            else:
                try:
                    raw_audio, mime_type, used_voice = synthesize_clip(active_client, types, model, clip, state, pure_text=pure)
                except Exception:
                    if args.model == 'auto':
                        active_client, model, raw_audio, mime_type, used_voice = synthesize_with_probe(
                            clients, types, 'auto', clip, state
                        )
                        manifest['model'] = model
                    else:
                        raise

            duration = encode_mp3(raw_audio, mime_type, out_mp3, ffmpeg_bin, ffprobe_bin)
            if duration <= max_expected or rec_attempt == 2:
                break
            print(f"  Duration {duration:.2f}s > {max_expected:.2f}s for {clip_id} (possible spoken preamble); retrying verbatim...", file=sys.stderr)
        manifest['clips'][clip_id] = {
            'file': f'{clip_id}.mp3',
            'npc': clip['npc'],
            'name': clip['name'],
            'role': clip['role'],
            'voice': used_voice,
            'durationSec': duration,
            'bytes': out_mp3.stat().st_size,
        }
        manifest['cast'][str(clip['speakerKey'])] = {
            'name': clip['name'],
            'role': clip['role'],
            'voice': used_voice,
        }
        print(f"[{i}/{len(selected)}] Recorded {clip_id}.mp3 ({clip['name']}, {used_voice}, {duration:.2f}s, {out_mp3.stat().st_size} B)")
        if i < len(selected):
            time.sleep(0.5)

    manifest['model'] = model
    manifest['generatedAt'] = dt.datetime.now(dt.timezone.utc).isoformat()
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print(f"Manifest written: {MANIFEST_PATH} ({len(manifest['clips'])} clips total)")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
