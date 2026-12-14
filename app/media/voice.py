"""TTS generation, measured segment timing, subtitles and audio/video muxing."""
from __future__ import annotations
import json,shutil,subprocess
from pathlib import Path
from typing import Any

def _duration(path:Path)->float:
    if not shutil.which("ffprobe"): raise RuntimeError("ffprobe is required for measured audio timing")
    result=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(path)],capture_output=True,text=True,check=True)
    return float(result.stdout.strip())

def _stamp(value:float)->str:
    millis=round(value*1000); hours,millis=divmod(millis,3600000); minutes,millis=divmod(millis,60000); seconds,millis=divmod(millis,1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{millis:03}"

async def synthesize_edge_tts(segments:list[str],output_dir:str|Path,voice:str="en-US-AriaNeural")->dict[str,Any]:
    try: import edge_tts
    except ImportError as exc: raise RuntimeError("edge-tts is not installed") from exc
    root=Path(output_dir); root.mkdir(parents=True,exist_ok=True); files=[]; durations=[]
    for index,text in enumerate(segments):
        if not text.strip(): continue
        path=root/f"segment_{index:03}.mp3"
        await edge_tts.Communicate(text=text,voice=voice).save(str(path))
        files.append(path); durations.append(_duration(path))
    if not files: raise ValueError("No narration segments were supplied")
    if not shutil.which("ffmpeg"): raise RuntimeError("FFmpeg is required to concatenate TTS segments")
    concat=root/"concat.txt"; concat.write_text("".join(f"file '{p.as_posix()}'\n" for p in files),encoding="utf-8")
    audio=root/"narration.mp3"
    subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(concat),"-c","copy",str(audio)],check=True,capture_output=True)
    cursor=0.0; srt=[]
    for i,(text,duration) in enumerate(zip([s for s in segments if s.strip()],durations),1):
        start=cursor; cursor+=duration
        srt += [str(i),f"{_stamp(start)} --> {_stamp(cursor)}",text,""]
    subtitle=root/"narration.srt"; subtitle.write_text("\n".join(srt),encoding="utf-8")
    return {"audio_path":str(audio),"subtitle_path":str(subtitle),"segments":len(files),"segment_durations":durations,"total_duration_seconds":sum(durations),"timing_verified":True,"alignment":"measured_segment_level_not_word_level"}

def mux_audio_video(video_path:str|Path,audio_path:str|Path,output_path:str|Path)->str:
    if not shutil.which("ffmpeg"): raise RuntimeError("FFmpeg is required for audio/video composition")
    target=Path(output_path); target.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run(["ffmpeg","-y","-i",str(video_path),"-i",str(audio_path),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart",str(target)],check=True,capture_output=True)
    return str(target)
