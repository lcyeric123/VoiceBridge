from transformers import MarianMTModel, MarianTokenizer
name = "Helsinki-NLP/opus-mt-en-zh"
tok = MarianTokenizer.from_pretrained(name)
model = MarianMTModel.from_pretrained(name)
lines = ["After your mom is killed by a car, you build a time machine and travel back to save her.",
"creating an impossible paradox, meaning she just has to die."]
for line in lines:
    ids = tok([line], return_tensors="pt", padding=True)
    out = model.generate(**ids, max_length=128)
    print(tok.decode(out[0], skip_special_tokens=True), flush=True)
