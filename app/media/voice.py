"""Optional TTS generation and estimated subtitle timeline."""
from __future__ import annotations
import shutil,subprocess
from pathlib import Path
from typing import Any
async def synthesize_edge_tts(segments:list[str],output_dir:str|Path,voice:str="en-US-AriaNeural")->dict[str,Any]:
    try: import edge_tts
    except ImportError as exc: raise RuntimeError("edge-tts is not installed") from exc
    root=Path(output_dir); root.mkdir(parents=True,exist_ok=True); files=[]
    for index,text in enumerate(segments):
        if not text.strip(): continue
        path=root/f"segment_{index:03}.mp3"; await edge_tts.Communicate(text=text,voice=voice).save(str(path)); files.append(path)
    if not files: raise ValueError("No narration segments were supplied")
    if not shutil.which("ffmpeg"): raise RuntimeError("FFmpeg is required to concatenate TTS segments")
    concat=root/"concat.txt"; concat.write_text("".join(f"file '{p.as_posix()}'\n" for p in files),encoding="utf-8")
    audio=root/"narration.mp3"; subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(concat),"-c","copy",str(audio)],check=True,capture_output=True)
    cursor=0.0; srt=[]
    for i,text in enumerate(segments,1):
        duration=max(1.5,len(text.split())/2.7); start=cursor; end=cursor+duration; cursor=end
        stamp=lambda x:f"{int(x//3600):02}:{int(x%3600//60):02}:{int(x%60):02},{int((x%1)*1000):03}"
        srt += [str(i),f"{stamp(start)} --> {stamp(end)}",text,""]
    subtitle=root/"narration.srt"; subtitle.write_text("\n".join(srt),encoding="utf-8")
    return {"audio_path":str(audio),"subtitle_path":str(subtitle),"segments":len(files),"timing":"estimated_segment_level_not_word_aligned"}
