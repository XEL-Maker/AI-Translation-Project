import os
import json

import zstandard as zstd

from nllb_en2ko_translator import NLLBEn2KoTranslator
from tqdm import tqdm

from typing import List, Dict, Any

import asyncio
from googletrans import Translator

def get_jsonl_zst_data(file_path):

    decompressor = zstd.ZstdDecompressor()
    
    try:
        with open(file_path, 'rb') as f:
            reader = decompressor.stream_reader(f)
            text_data = reader.read().decode('utf-8')
            
            # 각 라인을 JSON 객체로 파싱
            json_objects = []
            for line in text_data.strip().split('\n'):
                if line.strip():  # 빈 라인 건너뛰기
                    try:
                        json_obj = json.loads(line)
                        json_objects.append(json_obj)
                    except json.JSONDecodeError:
                        continue  # 잘못된 JSON 라인은 건너뛰기
            
            return json_objects
            
    except Exception as e:
        print(f"파일 읽기 오류: {e}")
        return []

def write_jsonl_zst(
    jsonl_list: List[Dict[str, Any]], 
    new_jsonl_zst_path: str, 
    original_jsonl_zst_path: str
) -> None:
    """
    JSONL 데이터를 ZST 압축 파일로 저장하는 함수
    기존 파일의 압축 레벨을 참고하여 동일한 레벨로 압축
    
    Args:
        jsonl_list: 저장할 JSON 객체들의 리스트
        new_jsonl_zst_path: 새로 생성할 .jsonl.zst 파일 경로
        original_jsonl_zst_path: 압축 레벨을 참고할 기존 .jsonl.zst 파일 경로
    """
    
    # 기존 파일에서 압축 레벨 추출
    compression_level = 3  # 기본값
    try:
        with open(original_jsonl_zst_path, 'rb') as f:
            # 파일 헤더 읽기
            header = f.read(32)
            
            # ZST 매직 넘버 확인
            if header[:4] == b'\x28\xb5\x2f\xfd':
                # 압축 해제하면서 샘플 데이터 획득
                f.seek(0)
                dctx = zstd.ZstdDecompressor()
                with dctx.stream_reader(f) as reader:
                    sample_data = reader.read(1024)
                    if sample_data:
                        # 원본 파일 크기
                        original_size = os.path.getsize(original_jsonl_zst_path)
                        
                        # 다양한 압축 레벨로 테스트하여 가장 근사한 레벨 찾기
                        best_level = 3
                        min_size_diff = float('inf')
                        
                        for level in range(1, 23):
                            try:
                                cctx = zstd.ZstdCompressor(level=level)
                                compressed = cctx.compress(sample_data)
                                compression_ratio = len(compressed) / len(sample_data)
                                estimated_full_size = len(sample_data) * compression_ratio
                                
                                size_diff = abs(estimated_full_size - original_size)
                                if size_diff < min_size_diff:
                                    min_size_diff = size_diff
                                    best_level = level
                            except Exception:
                                continue
                        
                        compression_level = best_level
            else:
                print(f"⚠️  {original_jsonl_zst_path}는 유효한 ZST 파일이 아닙니다. 기본 압축 레벨 3을 사용합니다.")
                
    except Exception as e:
        print(f"⚠️  압축 레벨 추출 중 오류 발생: {e}")
        # print("🔧 기본 압축 레벨 3을 사용합니다.")
    
    # ZST 압축기 설정
    cctx = zstd.ZstdCompressor(level=compression_level)
    
    # 새 파일에 JSONL 데이터 압축하여 저장
    with open(new_jsonl_zst_path, 'wb') as f:
        with cctx.stream_writer(f) as writer:
            for json_obj in jsonl_list:
                # JSON 객체를 문자열로 변환하고 줄바꿈 추가
                json_line = json.dumps(json_obj, ensure_ascii=False) + '\n'
                writer.write(json_line.encode('utf-8'))
    
    print(f"✅ {len(jsonl_list)} 개의 JSON 객체가 {new_jsonl_zst_path}에 저장되었습니다.")
    # print(f"🔧 압축 레벨: {compression_level}")

async def translate_text(sentence):
    async with Translator() as translator:
        result = await translator.translate(sentence,src='en',dest='ko')
    return result.text
    


if __name__ == "__main__":

    # model_path  = 'nllb-200-3.3B'
    # model_path = 'nllb-200-distilled-1.3B'
    # model_path = 'nllb-200-distilled-600M'
    # translator = NLLBEn2KoTranslator(model_path=model_path)
    
    root_path = r"Z:\SlimPajama-627B"

    dir_name = "train"

    chunks_path = os.path.join(root_path,dir_name)
    chunks = os.listdir(chunks_path)

    for chunk in chunks:

        files_path = os.path.join(root_path,dir_name,chunk)
        files = os.listdir(files_path)

        for file in files:
            file_path = os.path.join(root_path,dir_name,chunk,file)

            lines = get_jsonl_zst_data(file_path=file_path)
            
            for idx, line in enumerate(tqdm(lines)):
                # print(line['text'])
                # print()
                result=""
                sentences = line['text'].split("\n")
                for sidx, sentence in enumerate(sentences):
                    # result = result + translator.translate(sentence=sentence)
                    result = result + asyncio.run(translate_text(sentence=sentence))

                    if sidx < len(sentences) - 1:
                        result = result + "\n" 
                
                lines[idx]['text'] = result

            new_root = ""
            new_jsonl_path = os.path.join(new_root, os.path.basename(file_path))

            write_jsonl_zst(jsonl_list=lines,
                            new_jsonl_zst_path=new_jsonl_path,
                            original_jsonl_zst_path=file_path) 
            break        
        break
    