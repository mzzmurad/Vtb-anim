"""Records the voices with acting cues (Chatterbox Turbo, MIT, on the CPU; its inaudible AI watermark stays on).
The voices are volunteers from Kyutai's Unmute Voice Donation Project (CC0, recorded for voice cloning): huggingface.co/kyutai/tts-voices
The reference clips are first tightened and sped up, so the model itself talks fast (no effect on the result):
  ffmpeg -i X_enhanced.wav -af "silenceremove=stop_periods=-1:stop_duration=0.22:stop_threshold=-38dB,rubberband=tempo=1.35:formant=preserved" X.wav   (1.2 for ClassicWizard)
usage: record.py <chatterbox-turbo folder> <fast clips folder> <outdir> <F or bros> <takes>"""
import sys, torch, librosa, numpy as np, soundfile as sf
_l, _r = librosa.load, librosa.resample      # the model wants 32-bit audio
librosa.load = lambda *a, **k: (lambda r: (r[0].astype(np.float32), r[1]))(_l(*a, **k)); librosa.resample = lambda *a, **k: _r(*a, **k).astype(np.float32)
from chatterbox.tts_turbo import ChatterboxTurboTTS
model, voices, out, part, takes = *sys.argv[1:5], int(sys.argv[5]); torch.set_num_threads(3); m = ChatterboxTurboTTS.from_local(model, "cpu")
WHO = {"F": "3973", "A": "ClassicWizard", "N": "7020"}      # narrator, astronaut, noodle bro
L = [
 ("ask",   "F", "Could a giant sandworm from Dune be real?"),
 ("walk",  "N", "Bro, walk weird, it can feel us!"),
 ("weird", "A", "Bro, I AM weird! [chuckle]"),
 ("legit", "F", "Okay, that part's legit! Sand scorpions hunt by feeling vibrations in the sand."),
 ("fish",  "F", "And the sandfish lizard swims through sand, wiggling like a snake!"),
 ("size",  "F", "But Dune's worms grow over four hundred meters long. That's thirteen blue whales in a row!"),
 ("big",   "F", "And here's the problem: make a worm ten times longer, and it gets a thousand times heavier!"),
 ("mass",  "F", "At Dune size, that's around half a million tons. Like five aircraft carriers!"),
 ("lungs", "F", "Worms have no lungs, they breathe through their skin, so a giant would suffocate!"),
 ("heat",  "F", "And all that muscle makes heat it can't get rid of, so it would overheat!"),
 ("cook",  "A", "Bro, are you cooking on him?"),
 ("perf",  "N", "[happy] Perfect noodles!"),
 ("water", "F", "And in Dune, water kills the worms. Real worms are the opposite: if they dry out, they suffocate!"),
 ("old",   "F", "But monster worms did exist! Four hundred million years ago, this one grew over a meter long, with record-breaking jaws!"),
 ("bob",   "F", "And today, the Bobbit worm hides in the sand and snatches fish!"),
 ("keep",  "A", "[happy] Can we keep him?"),
 ("stop",  "N", "[angry] Bro! Stop stomping!"),
]
for k in range(takes):
    for id, who, text in L:
        if (who == "F") == (part == "F"): torch.manual_seed(k*7+3); w = m.generate(text, audio_prompt_path=f"{voices}/{WHO[who]}.wav", norm_loudness=False); sf.write(f"{out}/{id}{k}.wav", w.squeeze().numpy(), m.sr); print(id, k, flush=True)
