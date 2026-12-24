import argparse
import json
import math
import os
from pathlib import Path

from guard import preflight, require
from render import probe, timeline


def group(words, duration):
    cues = []
    last = -1
    end = 0
    for item in words:
        text = item.word.strip()
        start, stop = round(item.start, 3), round(item.end, 3)
        require(len(text.split()) == 1 and 0 <= start < duration and last < start < stop <= duration + .001 and math.isfinite(stop),
                f'Koreksi kata atau timestamp: {text!r} pada {start}s')
        if not cues or len(cues[-1][1]) == 3 or start-end > .45 or cues[-1][0].endswith(('.', '!', '?', ',')):
            cues.append([text, [start]])
        else:
            cues[-1][0] += ' ' + text
            cues[-1][1].append(start)
        last, end = start, stop
    require(cues, 'Tidak ada kata terdeteksi')
    return {'duration': duration, 'cues': cues}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Buat draf timeline dari VO lokal')
    parser.add_argument('audio', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--lang', default='id')
    parser.add_argument('--fps', type=int, choices=range(1, 31), default=24)
    args = parser.parse_args()
    model = Path(os.environ.get('P', Path.home() / 'workspace/production-video')) / 'models/faster-whisper-tiny'
    require(model.is_dir() and args.audio.is_file(), 'Periksa model Tiny CORE dan rekaman lokal')
    require(not os.path.lexists(args.output) and args.output.suffix == '.json', 'Pilih nama JSON baru')
    preflight(args.output.parent, 1024)
    stream = next((s for s in probe(args.audio) if s['codec_type'] == 'audio'), None)
    require(stream and 'duration' in stream, 'VO tanpa durasi, gunakan WAV PCM')
    from faster_whisper import WhisperModel
    whisper = WhisperModel(str(model), device='cpu', compute_type='int8', cpu_threads=1, num_workers=1, local_files_only=True)
    segments, _ = whisper.transcribe(str(args.audio), language=args.lang, word_timestamps=True, beam_size=1)
    data = group((word for segment in segments for word in segment.words or []), float(stream['duration']))
    timeline(data, None, args.fps)
    with args.output.open('x', encoding='utf8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
