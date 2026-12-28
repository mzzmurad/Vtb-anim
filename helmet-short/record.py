"""Records the voices with acting directions (Qwen3-TTS 1.7B, Apache-2.0, on the CPU). Several takes each; the best ones go to audio/takes/.
usage: record.py narrator <VoiceDesign model folder> <outdir> <seed> <takes>  |  record.py bros <CustomVoice model folder> <outdir> <seed>…"""
import sys, torch, soundfile as sf
from qwen_tts import Qwen3TTSModel
mode, path, out = sys.argv[1:4]; m = Qwen3TTSModel.from_pretrained(path, device_map="cpu", dtype=torch.bfloat16)
DESC = "Adult woman with a deep, smooth contralto voice, American. Confident documentary storyteller, intrigued and amused, natural conversational delivery with expressive ups and downs, stressing the surprising words. Brisk pace."
TEXT = ("What if you took your helmet off, in space? Okay, first: you would not explode. You'd swell up, maybe to twice your size. But your skin is stretchy, and strong. "
    "And you would not freeze instantly. Space works like a giant thermos. Heat leaves slowly. But with no air pressure, water boils at body temperature. Even the spit on your tongue! "
    "And never, ever hold your breath. The air inside would expand, and hurt your lungs. No air... no sound. You'd have about ten to fifteen seconds, before you pass out. "
    "But get back to air within about ninety seconds, and you could survive! And it really happened. In nineteen sixty-six, a NASA suit tester lost pressure. He passed out... and lived!")
N, A = "ryan", "aiden"      # noodle bro, astronaut
L = [
 ("dont", N, "Bro... don't!", "Nervous, pleading with his best friend, voice rising on the second word. Natural and casual."),
 ("watch", A, "Bro... watch this!", "Cocky and excited, grinning, playful, about to do something very stupid."),
 ("what", N, "What?! I can't hear you!", "Shouting loudly to someone far away behind a window, confused and panicked."),
 ("save", N, "Oh no no no! Hold on, bro!", "Panicking, frantic yelling, fast, very emotional."),
 ("weird", A, "My tongue feels... weird.", "Dazed, sleepy and confused, slow, slightly slurred and funny."),
 ("eat", N, "Dude. Just eat your noodles.", "Tired and annoyed but caring, deadpan sigh, talking to a silly friend."),
 ("again", A, "One more time?", "Cheeky, hopeful, mischievous, pitch rising at the end like a kid asking for candy."),
 ("no", N, "BRO! No!", "Shocked, yelling in total disbelief."),
]
if mode == "narrator":
    torch.manual_seed(int(sys.argv[4])); n = int(sys.argv[5]); w, sr = m.generate_voice_design(text=[TEXT]*n, instruct=[DESC]*n, language=["English"]*n, max_new_tokens=800)
    for i, x in enumerate(w): sf.write(f"{out}/narrator{i}.wav", x, sr); print(i, len(x)/sr)
else:
    for seed in map(int, sys.argv[4:]):
        torch.manual_seed(seed); w, sr = m.generate_custom_voice(text=[l[2] for l in L], speaker=[l[1] for l in L], instruct=[l[3] for l in L], language=["English"]*len(L), max_new_tokens=80)
        for l, x in zip(L, w): sf.write(f"{out}/{l[0]}{seed}.wav", x, sr)
