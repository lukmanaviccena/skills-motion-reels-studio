import argparse
import importlib.util
import json
import math
import os
import subprocess
import tempfile
import time
from fractions import Fraction
from pathlib import Path

from guard import require, resources


def stamp(t):
    minutes, ms = divmod(round(t * 1000), 60000)
    return f'{minutes//60:02}:{minutes%60:02}:{ms//1000:02},{ms%1000:03}'


def probe(path):
    cmd = ['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', path.resolve()]
    return json.loads(subprocess.check_output(cmd))['streams']


def onset(t, fps):
    n = math.floor(t * fps)
    return n if n / fps >= t else n + 1

def timeline(data, audio, fps):
    def number(v):
        return type(v) in (float, int) and math.isfinite(v) and v >= 0

    require(isinstance(data, dict), 'Timeline harus objek JSON')
    dur, cues = data.get('duration'), data.get('cues')
    require(number(dur) and dur > 0 and isinstance(cues, list) and cues, 'Periksa duration dan cues')
    if audio:
        stream = next((s for s in probe(audio) if s['codec_type'] == 'audio'), None)
        require(stream and 'duration' in stream, 'Durasi stream VO tidak tersedia')
        actual = float(stream['duration'])
        require(abs(actual - dur) <= 1/fps, 'Selaraskan timeline dengan durasi VO')
        dur = actual
    last = -1
    starts = []
    for cue in cues:
        require(isinstance(cue, list) and len(cue) == 2, 'Format cue: [teks, daftar waktu]')
        text, times = cue
        require(isinstance(text, str) and text.strip() and '\n' not in text and '\r' not in text, 'Periksa teks cue')
        require(1 <= len(text.split()) <= 3, f'Gunakan 1–3 kata per cue: {text}')
        require(isinstance(times, list) and len(times) == len(text.split()), f'Jumlah timestamp: {text}')
        for t in times:
            require(number(t) and last < t < dur, f'Timestamp tidak urut atau di luar VO: {text}')
            require(last < 0 or onset(last, fps) < onset(t, fps), f'Kata tidak mendapat frame: {text}')
            last = t
        starts.append(times[0])
    require(onset(last, fps) < onset(dur, fps), 'Kata terakhir tidak mendapat frame')
    starts.append(dur)
    anchors = data.get('anchors', starts)
    require(isinstance(anchors, list) and len(starts) == len(anchors) and all(map(number, anchors))
            and all(b > a for a, b in zip(anchors, anchors[1:])), 'Periksa anchors')
    require(all(stamp(a) != stamp(b) for a, b in zip(starts, starts[1:])), 'Cue SRT terlalu pendek')
    return cues, starts, anchors


def verify(path, size, fps, frames, audio):
    streams = probe(path)
    require([s['codec_type'] for s in streams] == (['video', 'audio'] if audio else ['video']), 'Stream tidak sesuai')
    v = streams[0]
    require((v['width'], v['height']) == size and v['codec_name'] == 'h264' and v['pix_fmt'] == 'yuv420p'
            and int(v['nb_frames']) == frames and Fraction(v['avg_frame_rate']) == fps
            and abs(float(v['duration']) * fps - frames) <= .001 and abs(float(v['start_time'])) <= 1/fps
            and all(v.get(k) == 'bt709' for k in ('color_space', 'color_transfer', 'color_primaries')), 'Metadata video tidak sesuai')
    drift = None
    if audio:
        a = streams[1]
        drift = abs(float(a['duration']) - float(v['duration']))
        require(a['codec_name'] == 'aac' and a['channels'] == 2 and a['sample_rate'] == '48000'
                and drift <= 1/fps + 1e-6 and abs(float(a['start_time'])) <= 1/fps, 'Periksa format atau sinkronisasi audio')
    with path.open('rb') as f:
        first = f.read(64)
        require(b'moov' in first, 'FastStart tidak ditemukan')
    cmd = ['ffmpeg', '-nostdin', '-hide_banner', '-nostats', '-xerror', '-threads', '1', '-filter_threads', '1',
           '-i', path, '-vf', 'scale=270:-2,freezedetect=d=3,blackdetect=d=0.25']
    if audio:
        cmd += ['-af', 'loudnorm=I=-14:TP=-1.5:print_format=json']
    log = subprocess.run(cmd + ['-f', 'null', '-'], stderr=subprocess.PIPE, text=True, errors='replace', check=True).stderr
    events = [s for s in log.splitlines() if 'black_start:' in s or 'lavfi.freezedetect.' in s]
    level = peak = None
    if audio:
        loud = json.loads(log[log.rindex('{'):log.rindex('}')+1])
        level, peak = float(loud['input_i']), float(loud['input_tp'])
        require(math.isfinite(level) and math.isfinite(peak) and level > -65, 'VO senyap atau terlalu pendek untuk diukur')
    return dict(size=size, fps=fps, frames=frames, duration=float(v['duration']), drift=drift,
                audio='AAC stereo 48000' if audio else None, LUFS=level, dBTP=peak, review=events,
                video='H.264 yuv420p BT.709', faststart=True, decoded=True)


def main():
    p = argparse.ArgumentParser(description='Motion Reels Studio untuk Muse')
    p.add_argument('--timeline', type=Path, default=Path('timeline.json'))
    p.add_argument('--scene', type=Path, default=Path('scene.py'))
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--audio', type=Path)
    p.add_argument('--clean', action='store_true')
    p.add_argument('--sheet', action='store_true', help='Simpan 12 sampel frame sumber sebagai .sheet.jpg')
    p.add_argument('--width', type=int, choices=(360, 540, 720, 1080), default=720)
    p.add_argument('--fps', type=int, choices=range(1, 31), default=24)
    p.add_argument('--still', type=float, metavar='DETIK')
    args = p.parse_args()
    out, fps = args.out.absolute(), args.fps
    still = args.still is not None
    require(out.suffix.lower() == ('.png' if still else '.mp4'), 'Gunakan PNG untuk still, MP4 untuk video')
    targets = [out] if still else [out.with_suffix('.srt'), out.with_suffix('.qa.json'), out]
    if args.sheet:
        require(not still, '--sheet hanya untuk video')
        targets.insert(0, out.with_suffix('.sheet.jpg'))
    require(not any(os.path.lexists(x) for x in targets), 'Gunakan nama keluaran baru')
    out.parent.mkdir(parents=True, exist_ok=True)
    low = resources()
    data = json.loads(args.timeline.read_text(encoding='utf-8-sig'))
    cues, starts, anchors = timeline(data, args.audio, fps)
    dur = starts[-1]
    frames = onset(dur, fps)
    require(not still or 0 <= args.still < dur, 'Waktu still di luar timeline')
    require(args.scene.is_file() and args.scene.suffix == '.py', 'Gunakan scene.py lokal yang sudah diperiksa')
    os.environ['OPENBLAS_NUM_THREADS'] = '1'
    import visual
    if not args.clean:
        for text, _ in cues:
            visual.layout(text)
    spec = importlib.util.spec_from_file_location('project_scene', args.scene)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    size = (args.width, args.width * 16 // 9)

    def frame(t):
        clock = float(visual.np.interp(t, starts, anchors)) if anchors is not starts else t
        image = module.scene(clock)
        require(image.size == (1080, 1920) and image.mode == 'RGB', 'scene(t) harus RGB 1080×1920')
        if not args.clean:
            visual.caption(image, t, cues, starts)
        return image

    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        path = Path(tmp) / out.name
        if still:
            frame(args.still).resize(size, visual.Image.Resampling.LANCZOS).save(path)
            os.link(path, out)
            return
        cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-n', '-filter_threads', '1', '-threads', '1', '-f', 'rawvideo',
               '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(fps), '-i', 'pipe:0']
        if args.audio:
            cmd += ['-threads', '1', '-i', args.audio.resolve(), '-map', '0:v:0', '-map', '1:a:0',
                    '-c:a', 'aac', '-ar', '48000', '-ac', '2', '-b:a', '192k']
        cmd += ['-vf', f'scale={args.width}:-2:out_color_matrix=bt709:flags=bicubic,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709', '-colorspace', 'bt709',
                '-color_trc', 'bt709', '-color_primaries', 'bt709', '-c:v', 'libx264', '-threads:v', '1',
                '-x264-params', 'colorprim=bt709:transfer=bt709:colormatrix=bt709', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path]
        if args.sheet:
            samples = [i * (frames-1) // 11 for i in range(12)]
            sheet = visual.Image.new('RGB', (864, 1152))
        start = time.monotonic()
        next_check = start
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
            for n in range(frames):
                if time.monotonic() >= next_check:
                    next_check = time.monotonic() + 1
                    current = resources()
                    if current is not None:
                        low = min(low, current) if low is not None else current
                image = frame(n/fps)
                if args.sheet and n in samples:
                    thumb = image.resize((216, 384), visual.Image.Resampling.LANCZOS)
                    for i, sample in enumerate(samples):
                        if n == sample:
                            sheet.paste(thumb, (i%4*216, i//4*384))
                proc.stdin.write(image.tobytes())
        require(proc.returncode == 0, f'Encoding gagal: FFmpeg exit {proc.returncode}')
        seconds = time.monotonic() - start
        qa = verify(path, size, fps, frames, args.audio)
        if args.sheet:
            sheet.save(path.with_suffix('.sheet.jpg'), quality=92)
            qa['sourceFrames'] = samples
        qa.update(renderSeconds=round(seconds, 3), renderFPS=round(frames/seconds, 2), minAvailableMiB=low,
                  font=str(visual.A), embedded=not args.clean, cues=len(cues))
        srt = ''.join(f'{i+1}\n{stamp(starts[i])} --> {stamp(starts[i+1])}\n{text}\n\n' for i, (text, _) in enumerate(cues))
        path.with_suffix('.srt').write_text(srt, encoding='utf8')
        path.with_suffix('.qa.json').write_text(json.dumps(qa, indent=2), encoding='utf8')
        published = []
        try:
            for target in targets:
                os.link(Path(tmp) / target.name, target)
                published.append(target)
        except OSError:
            for target in published:
                if target.samefile(Path(tmp) / target.name):
                    target.unlink()
            raise
        print(json.dumps(qa))


if __name__ == '__main__':
    try:
        main()
    except (OSError, subprocess.SubprocessError, TypeError, ValueError, OverflowError, KeyError) as error:
        raise SystemExit(f'Gagal: {error}') from error
