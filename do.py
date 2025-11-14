import os
import json
import datetime

import zstandard as zstd

from tqdm import tqdm

from typing import List, Dict, Any

from exaone3_en2ko_translator import ExaOne3EnKoTranslator

def load_progress(progress_file="translation_progress.json"):
    """진행상황을 불러오는 함수"""
    if os.path.exists(progress_file):
        try:
            with open(progress_file, 'r', encoding='utf-8') as f:
                progress = json.load(f)
            print(f"📂 진행상황 불러옴: {progress_file}")
            return progress
        except Exception as e:
            print(f"⚠️ 진행상황 파일 읽기 오류: {e}")
    
    return {
        "completed_files": [],
        "partial_files": {},  # 부분적으로 완료된 파일들
        "current_chunk": None,
        "current_file": None,
        "current_line_index": 0
    }

def save_progress(progress, progress_file="translation_progress.json"):
    """진행상황을 저장하는 함수"""
    try:
        progress["last_updated"] = datetime.datetime.now().isoformat()
        with open(progress_file, 'w', encoding='utf-8') as f:
            json.dump(progress, f, ensure_ascii=False, indent=2)
        
        completed = len(progress['completed_files'])
        partial = len(progress.get('partial_files', {}))
        print(f"💾 진행상황 저장: 완료 {completed}개, 부분완료 {partial}개")
    except Exception as e:
        print(f"⚠️ 진행상황 저장 오류: {e}")

def is_file_completed(file_path, progress):
    """파일이 이미 완료되었는지 확인"""
    return file_path in progress.get("completed_files", [])

def get_partial_progress(file_path, progress):
    """파일의 부분 진행상황 반환"""
    return progress.get("partial_files", {}).get(file_path, {
        "completed_lines": 0,
        "total_lines": 0,
        "translated_data": []
    })

def update_partial_progress(file_path, line_index, total_lines, translated_data, progress):
    """파일의 부분 진행상황 업데이트"""
    if "partial_files" not in progress:
        progress["partial_files"] = {}
    
    progress["partial_files"][file_path] = {
        "completed_lines": line_index + 1,
        "total_lines": total_lines,
        "translated_data": translated_data,
        "last_updated": datetime.datetime.now().isoformat()
    }

def mark_file_completed(file_path, progress):
    """파일을 완료로 표시하고 부분 진행상황에서 제거"""
    if file_path not in progress["completed_files"]:
        progress["completed_files"].append(file_path)
    
    # 부분 진행상황에서 제거
    if file_path in progress.get("partial_files", {}):
        del progress["partial_files"][file_path]

def save_partial_translated_file(file_path, translated_data, original_file_path):
    """부분 번역된 데이터를 임시 파일로 저장"""
    temp_file = file_path + ".partial"
    try:
        write_jsonl_zst(
            jsonl_list=translated_data,
            new_jsonl_zst_path=temp_file,
            original_jsonl_zst_path=original_file_path
        )
        print(f"💾 부분 번역 파일 저장: {len(translated_data)}줄 완료")
        return True
    except Exception as e:
        print(f"⚠️ 부분 번역 파일 저장 오류: {e}")
        return False

def load_partial_translated_file(file_path):
    """부분 번역된 파일 로드"""
    temp_file = file_path + ".partial"
    if os.path.exists(temp_file):
        try:
            return get_jsonl_zst_data(temp_file)
        except Exception as e:
            print(f"⚠️ 부분 번역 파일 로드 오류: {e}")
    return []

def cleanup_partial_file(file_path):
    """부분 번역 임시 파일 삭제"""
    temp_file = file_path + ".partial"
    if os.path.exists(temp_file):
        try:
            os.remove(temp_file)
            print(f"🧹 임시 파일 삭제: {temp_file}")
        except Exception as e:
            print(f"⚠️ 임시 파일 삭제 오류: {e}")

def get_resume_position(chunks, files_in_chunk, progress):
    """어디서부터 재시작할지 결정"""
    current_chunk = progress.get("current_chunk")
    current_file = progress.get("current_file")
    
    if current_chunk and current_file:
        try:
            chunk_idx = chunks.index(current_chunk)
            file_idx = files_in_chunk.index(current_file)
            return chunk_idx, file_idx
        except ValueError:
            pass
    
    return 0, 0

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
    
    # 출력 디렉토리가 없으면 생성
    os.makedirs(os.path.dirname(new_jsonl_zst_path), exist_ok=True)
    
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

if __name__ == "__main__":

    root_path = ...
    dir_name = "train"
    
    # 테스트용 출력 경로 (현재 디렉토리)
    new_root = "./translated_output"
    
    # 진행상황 파일명
    progress_file = "translation_progress.json"
    
    # 주기적 저장 간격 (라인 수)
    SAVE_INTERVAL = 1

    model_path = "Translation-EnKo/exaone3-instrucTrans-v2-enko-7.8b"
    translator = ExaOne3EnKoTranslator(model_path=model_path)

    # 진행상황 불러오기
    progress = load_progress(progress_file)
    print(f"🔄 이전에 완료된 파일: {len(progress['completed_files'])}개")
    print(f"🔄 부분 완료된 파일: {len(progress.get('partial_files', {}))}개")

    chunks_path = os.path.join(root_path, dir_name)
    chunks = os.listdir(chunks_path)
    
    try:
        for chunk_idx, chunk in enumerate(chunks):
            print(f"\n📁 청크 처리 중 ({chunk_idx+1}/{len(chunks)}): {chunk}")
            
            files_path = os.path.join(root_path, dir_name, chunk)
            files = os.listdir(files_path)
            
            # 진행상황 업데이트
            progress["current_chunk"] = chunk

            for file_idx, file in enumerate(files):
                file_path = os.path.join(root_path, dir_name, chunk, file)
                
                # 이미 완료된 파일인지 확인
                if is_file_completed(file_path, progress):
                    print(f"⏭️  건너뜀 (이미 완료): {file}")
                    continue
                
                print(f"🔄 파일 처리 중 ({file_idx+1}/{len(files)}): {file}")
                
                # 진행상황 업데이트
                progress["current_file"] = file
                
                try:
                    lines = get_jsonl_zst_data(file_path=file_path)
                    total_lines = len(lines)
                    
                    # 부분 진행상황 확인
                    partial_info = get_partial_progress(file_path, progress)
                    start_line = partial_info.get("completed_lines", 0)
                    translated_lines = partial_info.get("translated_data", [])
                    
                    if start_line > 0:
                        print(f"🔄 부분 완료된 파일 이어서 진행: {start_line}/{total_lines} 라인부터 시작")
                        # 기존 번역 데이터 로드
                        if not translated_lines:
                            translated_lines = load_partial_translated_file(
                                os.path.join(new_root, chunk, os.path.basename(file_path))
                            )
                    else:
                        translated_lines = []
                    
                    # 출력 경로 생성 (청크 구조 유지)
                    output_chunk_dir = os.path.join(new_root, chunk)
                    new_jsonl_path = os.path.join(output_chunk_dir, os.path.basename(file_path))
                    
                    # 번역 진행
                    for idx in tqdm(range(start_line, total_lines), 
                                  desc=f"번역: {file}", 
                                  initial=start_line, 
                                  total=total_lines):
                        
                        line = lines[idx]
                        result = ""
                        sentences = line['text'].split("\n")
                        
                        for sidx, sentence in enumerate(sentences):
                            # 공백이거나 비어있는 문장 처리
                            if not sentence or sentence.strip() == "":
                                # 원래 문장(공백)을 그대로 추가
                                translated_sentence = sentence
                            else:
                                # 번역 수행
                                translated_sentence = translator.translate(sentence=sentence)
                            
                            result += translated_sentence
                            
                            # 마지막 문장이 아니면 줄바꿈 추가
                            if sidx < len(sentences) - 1:
                                result += "\n"
                        
                        # 번역된 라인 추가
                        translated_line = line.copy()
                        translated_line['text'] = result
                        
                        if idx < len(translated_lines):
                            translated_lines[idx] = translated_line
                        else:
                            translated_lines.append(translated_line)
                        
                        # 진행상황 업데이트
                        progress["current_line_index"] = idx
                        
                        # 주기적으로 부분 진행상황 저장
                        if (idx + 1) % SAVE_INTERVAL == 0:
                            update_partial_progress(file_path, idx, total_lines, translated_lines, progress)
                            save_progress(progress, progress_file)
                            save_partial_translated_file(new_jsonl_path, translated_lines, file_path)
                            print(f"💾 중간 저장: {idx + 1}/{total_lines} 라인 완료")

                    # 파일 번역 완료
                    write_jsonl_zst(jsonl_list=translated_lines,
                                    new_jsonl_zst_path=new_jsonl_path,
                                    original_jsonl_zst_path=file_path)
                    
                    # 완료된 파일로 표시하고 부분 진행상황에서 제거
                    mark_file_completed(file_path, progress)
                    cleanup_partial_file(new_jsonl_path)
                    save_progress(progress, progress_file)
                    
                    print(f"✅ 파일 완료: {file}")
                    
                except Exception as e:
                    print(f"❌ 파일 처리 오류 ({file}): {e}")
                    print("💾 진행상황을 저장하고 계속 진행합니다...")
                    
                    # 현재까지의 진행상황 저장
                    if 'idx' in locals():
                        update_partial_progress(file_path, idx, total_lines, translated_lines, progress)
                        output_chunk_dir = os.path.join(new_root, chunk)
                        new_jsonl_path = os.path.join(output_chunk_dir, os.path.basename(file_path))
                        save_partial_translated_file(new_jsonl_path, translated_lines, file_path)
                    
                    save_progress(progress, progress_file)
                    continue
                
                # 테스트용: 첫 번째 파일만 처리
                break
            # 테스트용: 첫 번째 청크만 처리        
            break
            
    except KeyboardInterrupt:
        print("\n⏸️  사용자에 의해 중단되었습니다.")
        print("💾 현재까지의 진행상황을 저장합니다...")
        
        # 현재 진행 중인 파일의 부분 진행상황 저장
        if 'file_path' in locals() and 'idx' in locals() and 'total_lines' in locals() and 'translated_lines' in locals():
            update_partial_progress(file_path, idx, total_lines, translated_lines, progress)
            output_chunk_dir = os.path.join(new_root, chunk)
            new_jsonl_path = os.path.join(output_chunk_dir, os.path.basename(file_path))
            save_partial_translated_file(new_jsonl_path, translated_lines, file_path)
        
        save_progress(progress, progress_file)
        print("🔄 다음에 실행하면 정확히 중단된 지점부터 이어서 진행됩니다.")
    except Exception as e:
        print(f"❌ 예상치 못한 오류: {e}")
        
        # 오류 발생 시에도 부분 진행상황 저장
        if 'file_path' in locals() and 'idx' in locals() and 'total_lines' in locals() and 'translated_lines' in locals():
            update_partial_progress(file_path, idx, total_lines, translated_lines, progress)
            output_chunk_dir = os.path.join(new_root, chunk)
            new_jsonl_path = os.path.join(output_chunk_dir, os.path.basename(file_path))
            save_partial_translated_file(new_jsonl_path, translated_lines, file_path)
        
        save_progress(progress, progress_file)
    else:
        print(f"\n🎉 모든 작업이 완료되었습니다!")
        print(f"📊 총 {len(progress['completed_files'])}개 파일 처리 완료")
        
        # 작업 완료 후 진행상황 파일 정리 (선택사항)
        # os.remove(progress_file)  # 주석 해제하면 완료 후 진행상황 파일 삭제