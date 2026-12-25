"""Uji offline dengan Python CORE. Tambahkan --render untuk encode demo empat detik."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / 'scripts'))
from render import timeline, stamp, onset
from transcribe import group
from unittest.mock import patch
from guard import resources

parser = argparse.ArgumentParser()
parser.add_argument('--render', action='store_true')
args = parser.parse_args()
assert not (root / 'SKILL.md').read_text(encoding='utf8').startswith('---')
assert 'name: motion_reels_studio' in (root / 'skill.yaml').read_text(encoding='utf8').splitlines()
with patch('guard.memory_sample', side_effect=PermissionError):
    assert resources() is None
assert stamp(3600.123) == '01:00:00,123'
words = [SimpleNamespace(word=t, start=i/2, end=(i+1)/2) for i, t in enumerate('Coba fokus. Matikan notifikasi.'.split())]
assert group(words, 2)['cues'] == [['Coba fokus.', [0, .5]], ['Matikan notifikasi.', [1, 1.5]]]
assert onset(31/30, 30) == 31 and onset(1.034, 30) == 32
for data in [{}, dict(duration=2, cues=[['A B C D', [0, .4, .8, 1.2]]]),
             dict(duration=2, cues=[['A B', [.01, .02]]]), dict(duration=2, cues=[['A', [1.999]]]),
             dict(duration=2, cues=[]), dict(duration=2, cues=[['apa itu', [0]]]),
             dict(duration=2, cues=[['apa itu', [1, 0]]]), dict(duration=2, cues=[['apa', [2]]]),
             dict(duration=2, cues=[['apa', [0]]], anchors=[0, float('nan')])]:
    try:
        timeline(data, None, 24)
    except SystemExit:
        continue
    raise AssertionError(data)

with tempfile.TemporaryDirectory() as tmp:
    temp = Path(tmp)

    def run(scene, source, name, *flags, reject=False):
        cmd = [sys.executable, '-B', root / 'scripts/render.py', '--scene', root / f'assets/{scene}.py',
               '--timeline', root / f'assets/{source}.json', '--out', temp / name, *flags]
        result = subprocess.run(cmd, cwd=temp, capture_output=True, text=True)
        assert (result.returncode != 0) == reject and 'Traceback' not in result.stderr, result.stderr

    run('starter', 'starter', 'a.png', '--still', '1', '--width', '360')
    first = (temp / 'a.png').read_bytes()
    run('starter', 'starter', 'a.png', '--still', '2', reject=True)
    assert first == (temp / 'a.png').read_bytes()
    run('kaizen', 'bian', 'b.png', '--still', '10', '--clean')
    run('starter', 'starter', 'x.mp4', '--fps', '31', reject=True)
    run('starter', 'starter', 'x.png', '--still', '4', reject=True)
    (temp / 'old.srt').write_text('keep')
    run('starter', 'starter', 'old.mp4', reject=True)
    assert (temp / 'old.srt').read_text() == 'keep' and not (temp / 'old.mp4').exists()
    if args.render:
        run('starter', 'starter', 'demo.mp4', '--sheet')
        qa = json.loads((temp / 'demo.qa.json').read_text())
        assert len(qa['sourceFrames']) == 12 and qa['sourceFrames'][0] == 0 and qa['sourceFrames'][-1] == 95
        assert (temp/'demo.sheet.jpg').stat().st_size > 0
        (temp/'reserved.sheet.jpg').write_bytes(b'keep')
        run('starter', 'starter', 'reserved.mp4', '--sheet', reject=True)
        assert (temp/'reserved.sheet.jpg').read_bytes() == b'keep' and not (temp/'reserved.mp4').exists()
        assert qa['frames'] == 96 and qa['size'] == [720, 1280] and qa['decoded'] and qa['audio'] is None
        assert '00:00:04,000' in (temp / 'demo.srt').read_text()
        print('OK: MP4 720p24, 96 frame, SRT dan QA')
print('OK: metadata, cue, anchors, pengelompokan kata, dua still, batas FPS dan proteksi output')
