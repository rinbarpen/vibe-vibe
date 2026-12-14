#!/usr/bin/env python3
"""Locate a lesson scene or render its complete offline Mandarin narration."""
import argparse
import json
import os
from pathlib import Path
import re
import tempfile
import wave

DEFAULT_MODEL = Path(__file__).resolve().parents[1] / ".cache/tutor-tts/models/kokoro-multi-lang-v1_1"


def timestamp(ms):
    minutes, rest = divmod(ms, 60000)
    return f"{minutes:02}:{rest // 1000:02}.{rest % 1000:03}"


def parse_time(value):
    match = re.fullmatch(r"([0-9]+):([0-5][0-9])(?:\.([0-9]{1,3}))?", value)
    if not match:
        raise argparse.ArgumentTypeError("时间格式为 MM:SS 或 MM:SS.mmm")
    minute, second, decimal = match.groups()
    return (int(minute) * 60 + int(second)) * 1000 + int((decimal or "").ljust(3, "0"))


def read_scenes(path):
    rows = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("分镜应为非空数组")
    scenes = []
    start = 0
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) != {"end_ms", "topic", "speech"}:
            raise ValueError(f"第 {i} 段需要 end_ms、topic、speech")
        end = row["end_ms"]
        if type(end) is not int or end <= start:
            raise ValueError(f"第 {i} 段结束毫秒数必须是递增整数")
        for key in ("topic", "speech"):
            if not isinstance(row[key], str) or not row[key].strip():
                raise ValueError(f"第 {i} 段 {key} 为空")
        scenes.append((start, end, row["topic"].strip(), row["speech"].strip()))
        start = end
    return scenes


def describe(i, start, end, topic):
    return f"第 {i} 段  {timestamp(start)}–{timestamp(end)}  {topic}"


def load_voice(root, speaker, speed, threads):
    root = root.expanduser().resolve()
    lexicons = ["lexicon-us-en.txt", "lexicon-zh.txt"]
    rules = ["date-zh.fst", "number-zh.fst", "phone-zh.fst"]
    names = ["model.onnx", "voices.bin", "tokens.txt", *lexicons, *rules]
    missing = [name for name in names if not (root / name).is_file()]
    if missing:
        raise ValueError(f"本地模型缺少 {', '.join(missing)}；请检查 --model-dir：{root}")
    import numpy as np
    import sherpa_onnx as onnx

    kokoro = onnx.OfflineTtsKokoroModelConfig(
        model=str(root / "model.onnx"), voices=str(root / "voices.bin"),
        tokens=str(root / "tokens.txt"), lexicon=",".join(str(root / n) for n in lexicons),
    )
    config = onnx.OfflineTtsConfig(
        model=onnx.OfflineTtsModelConfig(kokoro=kokoro, num_threads=threads, provider="cpu"),
        rule_fsts=",".join(str(root / n) for n in rules), max_num_sentences=1,
    )
    if not config.validate():
        raise ValueError("本地语音配置无效")
    engine = onnx.OfflineTts(config)
    if not 0 <= speaker < engine.num_speakers:
        raise ValueError(f"音色编号范围：0–{engine.num_speakers - 1}")

    def synthesize(text):
        audio = engine.generate(text, sid=speaker, speed=speed)
        samples = np.asarray(audio.samples, dtype=np.float32)
        if (audio.sample_rate != engine.sample_rate or not samples.size
                or not np.isfinite(samples).all() or np.max(np.abs(samples)) < 0.001):
            raise ValueError("合成结果为空、静音或采样异常")
        return (np.clip(samples, -0.98, 0.98) * 32767).astype("<i2").tobytes()

    return engine.sample_rate, synthesize


def render(scenes, output, rate, synthesize):
    """Write mono PCM16, padding each scene to its absolute end. Never trim or overwrite."""
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=output.parent, suffix=".wav")
    try:
        with os.fdopen(fd, "wb") as stream, wave.open(stream, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(rate)
            for i, (start, end, topic, text) in enumerate(scenes, 1):
                size = end * rate // 1000 - start * rate // 1000
                if end * rate // 1000 > (2**32 - 37) // 2:
                    raise ValueError("超过 WAV 长度上限，请拆分视频")
                clip = synthesize(text)
                gap = size - len(clip) // 2
                if gap < 0:
                    raise ValueError(f"第 {i} 段超时 {-gap / rate:.3f} 秒，请精简旁白或延长画面")
                lead = min(gap // 2, rate * 15 // 100)
                wav.writeframesraw(bytes(lead * 2))
                wav.writeframesraw(clip)
                remaining = gap - lead
                while remaining:
                    n = min(rate, remaining)
                    wav.writeframesraw(bytes(n * 2))
                    remaining -= n
                print(describe(i, start, end, topic), f"语音 {len(clip) / (2 * rate):.3f} 秒")
        os.link(tmp, output)
    finally:
        Path(tmp).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenes", type=Path)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="只核对分镜结构和时间轴")
    action.add_argument("--at", type=parse_time, help="按 MM:SS[.mmm] 定位，不显示解答")
    action.add_argument("--output", type=Path, help="合成新 WAV，不覆盖已有文件")
    parser.add_argument("--model-dir", type=Path, default=os.environ.get("TUTOR_TTS_MODEL_DIR", DEFAULT_MODEL))
    parser.add_argument("--speaker", type=int, default=3)
    parser.add_argument("--speed", type=float, default=1.0)
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    try:
        scenes = read_scenes(args.scenes)
        if args.output is None:
            if args.at is not None and args.at >= scenes[-1][1]:
                parser.error("时间超出视频范围")
            for i, (start, end, topic, _) in enumerate(scenes, 1):
                if args.at is None or start <= args.at < end:
                    print(describe(i, start, end, topic))
            return
        if args.output.suffix.lower() != ".wav" or args.output.exists() or args.output.is_symlink():
            parser.error("请指定尚不存在的 .wav 文件")
        if not 0.5 <= args.speed <= 2 or args.threads < 1:
            parser.error("语速应为 0.5–2，线程数应为正整数")
        rate, synthesize = load_voice(args.model_dir, args.speaker, args.speed, args.threads)
        render(scenes, args.output, rate, synthesize)
        print(f"已保存：{args.output}，{rate} Hz")
    except (OSError, ValueError, RuntimeError, ImportError, wave.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
