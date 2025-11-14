from transformers import AutoTokenizer, AutoModelForCausalLM
import torch
class GemagoEn2KoTranslator:
    def __init__(self, model_path):
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model = AutoModelForCausalLM.from_pretrained(model_path)
        try:
            self.compiled_model = torch.compile(self.model, mode="reduce-overhead", fullgraph=True)
        except:
            pass
    
    def _generate(self, text, max_length=4096):
        input_ids = self.tokenizer(text, return_tensors="pt")
        try:
            outputs = self.compiled_model.generate(**input_ids, max_length=max_length)
        except:
            outputs = self.model.generate(**input_ids, max_length=max_length)
        return self.tokenizer.decode(outputs[0])
    
    def translate(self, sentence, max_length=4096):
        input_text = f"English:\n{sentence}\n\nKorean:\n"
        return self._generate(input_text, max_length)

if __name__ == "__main__":
    model_path = "devworld/gemago-2b"
    translator = GemagoEn2KoTranslator(model_path=model_path)
    
    sentence = "Hello, how are you?"
    
    result = translator.translate(sentence)
    print(result)