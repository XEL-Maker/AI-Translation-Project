import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

class ExaOne3EnKoTranslator:
    def __init__(self, model_path):
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model = AutoModelForCausalLM.from_pretrained(
            model_path,
            device_map="auto",
            torch_dtype=torch.bfloat16
        )
        try:
            self.compiled_model = torch.compile(self.model, mode="reduce-overhead", fullgraph=True)
        except:
            pass
        
        self.system_prompt = "당신은 번역기 입니다. 영어를 한국어로 번역하세요."
    
    def translate(self, sentence, max_new_tokens=4096):
        conversation = [
            {'role': 'system', 'content': self.system_prompt},
            {'role': 'user', 'content': sentence}
        ]
        
        inputs = self.tokenizer.apply_chat_template(
            conversation,
            tokenize=True,
            add_generation_prompt=True,
            return_tensors='pt'
        ).to("cuda")

        try:
            outputs = self.compiled_model.generate(inputs, max_new_tokens=max_new_tokens)
        except:
            outputs = self.model.generate(inputs, max_new_tokens=max_new_tokens)

        result = self.tokenizer.decode(outputs[0][len(inputs[0]):], skip_special_tokens=True)
        return result

if __name__ == "__main__":
    model_path = "Translation-EnKo/exaone3-instrucTrans-v2-enko-7.8b"
    translator = ExaOne3EnKoTranslator(model_path=model_path)
    
    sentence = "The aerospace industry is a flower in the field of technology and science."
    
    result = translator.translate(sentence)
    print(result)