from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

class NLLBEn2KoTranslator:
    def __init__(self, model_path):
        # self.model = AutoModelForSeq2SeqLM.from_pretrained(model_path, forced_bos_token_id=256098)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(model_path, forced_bos_token_id=256098,device_map="cuda")
        # self.tokenizer = AutoTokenizer.from_pretrained(model_path, src_lang='eng_Latn', tgt_lang='kor_Hang')
        self.tokenizer = AutoTokenizer.from_pretrained(model_path, src_lang='eng_Latn', tgt_lang='kor_Hang',device_map="cuda")
    
    def translate(self,sentence):
        inputs = self.tokenizer(sentence, return_tensors="pt")
        inputs.to("cuda")
        output = self.model.generate(**inputs)
        output = self.tokenizer.decode(token_ids=output[0], skip_special_tokens=True)
        return output

if __name__ == "__main__":
    model_path  = 'nllb-200-3.3B'
    translator = NLLBEn2KoTranslator(model_path=model_path)

    sentence = "This is test sentence"

    result = translator.translate(sentence)

    print(result)