"""Records the voices with acting cues (Chatterbox Turbo, MIT, on the CPU; its inaudible AI watermark stays on).
The voices are volunteers from Kyutai's Unmute Voice Donation Project (CC0, recorded for voice cloning): huggingface.co/kyutai/tts-voices
usage: record.py <chatterbox-turbo folder> <voice-donations folder> <outdir> <F or bros> <takes>"""
import sys, torch, librosa, numpy as np, soundfile as sf
_l, _r = librosa.load, librosa.resample      # the model wants 32-bit audio
librosa.load = lambda *a, **k: (lambda r: (r[0].astype(np.float32), r[1]))(_l(*a, **k)); librosa.resample = lambda *a, **k: _r(*a, **k).astype(np.float32)
from chatterbox.tts_turbo import ChatterboxTurboTTS
model, voices, out, part, takes = *sys.argv[1:5], int(sys.argv[5]); torch.set_num_threads(2); m = ChatterboxTurboTTS.from_local(model, "cpu")
WHO = {"F": "3973", "A": "ClassicWizard", "N": "7020"}      # narrator, astronaut, noodle bro
L = [
 ("ask",   "F", "Could a giant sandworm... be real?"),
 ("walk",  "N", "[fear] Bro, walk weird! It can feel us."),
 ("weird", "A", "Bro... I AM weird! [chuckle]"),
 ("legit", "F", "Okay, [chuckle] that part's actually legit. Some desert scorpions hunt by feeling vibrations in the sand."),
 ("fish",  "F", "And this little lizard? It literally swims through sand! Like a snake."),
 ("big",   "F", "But a giant worm has a problem. Make it ten times longer... and it gets a thousand times heavier!"),
 ("lungs", "F", "Worms don't have lungs. They breathe through their skin! And a giant just doesn't have enough of it."),
 ("heat",  "F", "And it would totally overheat! All that muscle makes heat, and it can't get out fast enough."),
 ("cook",  "A", "[gasp] Bro... are you cooking on him?"),
 ("perf",  "N", "[happy] Perfect noodles."),
 ("real",  "F", "The real giant lives in Australia. It can grow over two meters long!"),
 ("keep",  "A", "[happy] Can we keep him?"),
 ("stop",  "N", "[angry] Bro! Stop stomping!"),
]
for k in range(takes):
    for id, who, text in L:
        if (who == "F") == (part == "F"): torch.manual_seed(k*7+3); w = m.generate(text, audio_prompt_path=f"{voices}/{WHO[who]}_enhanced.wav", norm_loudness=False); sf.write(f"{out}/{id}{k}.wav", w.squeeze().numpy(), m.sr); print(id, k, flush=True)
