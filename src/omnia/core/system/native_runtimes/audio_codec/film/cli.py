"""Film reader and cutter executed INSIDE the add-on-managed ``av`` venv (ADR-005, ADR-151).

Never imported by Anki's interpreter: it imports :mod:`av` (PyAV), a compiled wheel. Run by
:class:`~omnia.core.system.native_runtimes.audio_codec.film.tool.FilmTool` with one JSON job::

    python cli.py <job.json>

``job["do"]`` names the command; its result goes to the file ``job["out"]`` as JSON:

* ``probe``: what the film holds: its length, its picture, its sound and subtitle tracks;
* ``subtitle``: one text subtitle track, as ``[start, end, text]`` rows;
* ``sound``: for each item, the sound as a 16 kHz mono WAV and its level every 20 ms, whole and
  in the band speech lives in;
* ``cut``: each clip, as WebM (VP9, Opus) or MP3, with a still of it when one is asked for;
* ``stills``: small pictures of the film, evenly spread, and one of them large;
* ``waves``: how loud each file is, in a few bars.

Every time is in seconds from the film's own start. Progress is one JSON object a line on
stdout (``{"done": 3}``); anything else there is FFmpeg talking and is ignored.
"""

from __future__ import annotations

import itertools
import json
import math
import operator
import re
import sys
import wave
from array import array
from collections.abc import Iterator
from pathlib import Path
from typing import Any

#: Sound for a speech model and for the checks: what every recogniser takes.
_RATE = 16_000
#: One level per this many samples: 20 ms.
_STEP = 320
#: The band most of a voice's energy is in; a rumble or a cymbal is mostly outside it.
_SPEECH_BAND = (250, 3400)
_SILENCE_DB = -90
#: Subtitles that are pictures (DVD, Blu-ray): there is no text to read.
_PICTURES = {"dvd_subtitle", "hdmv_pgs_subtitle", "dvb_subtitle", "xsub"}
_ASS_TAGS = re.compile(r"\{[^}]*\}")
#: How wide a still is, in pixels: one of many side by side, a clip's own, the one large one.
_SMALL, _OF_CLIP, _LARGE = 240, 480, 960
#: JPEG's quality scale: lower is better, and bigger.
_JPEG_SCALE = 5
#: A picture under this much light (0 to 255) is a fade or a black frame: the next is looked at.
_DARK = 24
#: The frames looked at before a dark one is taken all the same.
_TRIES = 6


def _say(**event: Any) -> None:
    print(json.dumps(event), flush=True)


def _base(container: Any) -> float:
    """Where the container's clock starts (a broadcast recording's is hours in)."""
    return float(container.start_time or 0) / 1_000_000


def _probe(job: dict[str, Any]) -> dict[str, Any]:
    import av

    with av.open(job["film"]) as container:
        tracks = [
            {
                "index": stream.index,
                "kind": stream.type,
                "codec": stream.codec_context.name if stream.codec_context else "",
                "language": str(stream.metadata.get("language", "")),
                "title": str(stream.metadata.get("title", "")),
                "text": stream.type == "subtitle"
                and stream.codec_context is not None
                and stream.codec_context.name not in _PICTURES,
            }
            for stream in container.streams
            if stream.type in ("audio", "subtitle")
        ]
        # A cover picture is a video stream too, of one still frame.
        films = [
            s
            for s in container.streams.video
            if s.codec_context is not None
            and s.codec_context.name not in ("png", "mjpeg", "bmp", "gif", "webp")
        ]
        return {
            "duration": float(container.duration or 0) / 1_000_000,
            "width": films[0].codec_context.width if films else 0,
            "height": films[0].codec_context.height if films else 0,
            "video": films[0].index if films else -1,
            "tracks": tracks,
        }


def _subtitle(job: dict[str, Any]) -> list[list[Any]]:
    import av

    rows: list[list[Any]] = []
    with av.open(job["film"]) as container:
        stream, base = container.streams[job["track"]], _base(container)
        for packet in container.demux(stream):
            if packet.pts is None:
                continue
            start = float(packet.pts * packet.time_base) - base
            length = float((packet.duration or 0) * packet.time_base)
            for rect in _rects(packet):
                text = _plain(rect)
                if text:
                    rows.append([start, start + (length or 2.0), text])
    return rows


def _rects(packet: Any) -> Iterator[Any]:
    """A packet's subtitle pieces: PyAV hands them over directly or in sets, by version."""
    for item in packet.decode():
        try:
            yield from item
        except TypeError:
            yield item


def _plain(rect: Any) -> str:
    """One subtitle's words: FFmpeg turns every text format into an ASS event."""
    raw = getattr(rect, "ass", b"") or getattr(rect, "text", b"") or b""
    text = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else str(raw)
    # ReadOrder,Layer,Style,Name,MarginL,MarginR,MarginV,Effect,Text
    parts = text.split(",", 8)
    text = parts[8] if len(parts) == 9 and parts[0].strip().isdigit() else text
    return _ASS_TAGS.sub("", text).replace("\\N", "\n").replace("\\n", "\n").strip()


def _sound(job: dict[str, Any]) -> None:
    for number, item in enumerate(job["items"], 1):
        _sound_of(item)
        _say(done=number)


def _sound_of(item: dict[str, Any]) -> None:
    """One file's sound (or a part of it): the WAV, and its levels beside it as JSON."""
    import av

    begin, end = item.get("start") or 0.0, item.get("end")
    whole: list[int] = []
    speech: list[int] = []
    with av.open(item["film"]) as container, wave.open(item["wav"], "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(_RATE)
        streams = container.streams.audio
        if streams:
            wanted = item.get("track", -1)
            stream = container.streams[wanted] if wanted >= 0 else streams[0]
            base = _base(container)
            plain, band = _Resampled(stream), _Resampled(stream, _SPEECH_BAND)
            if begin:
                container.seek(int((begin + base) * 1_000_000))
            said = 0.0
            for frame in container.decode(stream):
                at = float(frame.time or 0) - base
                if at + frame.samples / frame.sample_rate <= begin:
                    continue
                if end is not None and at >= end:
                    break
                for data in plain.feed(frame):
                    writer.writeframes(data)
                    whole += _levels(data, plain.left)
                for data in band.feed(frame):
                    speech += _levels(data, band.left)
                if at - said >= 30:
                    said = at
                    _say(at=at)
            for data in plain.finish():
                writer.writeframes(data)
                whole += _levels(data, plain.left)
            for data in band.finish():
                speech += _levels(data, band.left)
    Path(item["levels"]).write_text(
        json.dumps({"step": _STEP / _RATE, "whole": whole, "speech": speech})
    )


class _Resampled:
    """One sound track as 16 kHz mono 16-bit samples, through a band when given one."""

    def __init__(self, stream: Any, band: tuple[int, int] | None = None) -> None:
        import av.filter

        self._graph = av.filter.Graph()
        chain = [self._graph.add_abuffer(template=stream)]
        if band:
            chain.append(self._graph.add("highpass", f"f={band[0]}:poles=2"))
            chain.append(self._graph.add("lowpass", f"f={band[1]}:poles=2"))
        chain.append(self._graph.add("aresample", str(_RATE)))
        chain.append(
            self._graph.add(
                "aformat",
                f"sample_fmts=s16:channel_layouts=mono:sample_rates={_RATE}",
            )
        )
        chain.append(self._graph.add("abuffersink"))
        for left, right in itertools.pairwise(chain):
            left.link_to(right)
        self._graph.configure()
        #: Samples not yet long enough for a level, kept for the next piece.
        self.left = array("h")

    def feed(self, frame: Any) -> Iterator[bytes]:
        self._graph.push(frame)
        yield from self._pull()

    def finish(self) -> Iterator[bytes]:
        self._graph.push(None)
        yield from self._pull()

    def _pull(self) -> Iterator[bytes]:
        import av

        while True:
            try:
                out: Any = self._graph.pull()
            except (av.error.BlockingIOError, av.error.EOFError):
                return
            yield bytes(out.planes[0])[: out.samples * 2]


def _levels(data: bytes, left: array[int]) -> list[int]:
    """The level (dBFS) of each whole 20 ms in ``left`` plus ``data``; the rest stays in it."""
    left.frombytes(data)
    whole = len(left) // _STEP
    levels = []
    for number in range(whole):
        piece = left[number * _STEP : (number + 1) * _STEP]
        power = sum(map(operator.mul, piece, piece)) / _STEP
        levels.append(
            max(_SILENCE_DB, round(10 * math.log10(power / 32768**2)))
            if power
            else _SILENCE_DB
        )
    del left[: whole * _STEP]
    return levels


def _cut(job: dict[str, Any]) -> None:
    import av

    with av.open(job["film"]) as container:
        for stream in container.streams.video:
            if stream.codec_context is not None:
                stream.codec_context.thread_type = "AUTO"
        for number, clip in enumerate(job["clips"], 1):
            _Clip(container, job, clip).write()
            _say(done=number)


def _stills(job: dict[str, Any]) -> None:
    """A still from the middle of each of ``job["outs"]``'s equal parts of the film, then the one
    with the most to see again, large, as ``job["large"]``.

    Only key frames are decoded: a still a second off is as good, and comes at once."""
    import av

    outs = job["outs"]
    best, most = None, -1.0
    with av.open(job["film"]) as container:
        stream, base = container.streams[job["video"]], _base(container)
        stream.codec_context.skip_frame = "NONKEY"
        each = float(container.duration or 0) / 1_000_000 / len(outs)
        for number, out in enumerate(outs):
            container.seek(int((each * (number + 0.5) + base) * 1_000_000))
            frame = _lit(container.decode(stream))
            if frame is None:
                continue
            Path(out).write_bytes(_jpeg(frame, stream, _SMALL))
            _say(done=number + 1)
            # The first part is mostly titles, and what comes late says how the film ends.
            seen = _to_see(frame) * (1 if 0 < number <= len(outs) // 2 else 0.1)
            if seen > most:
                best, most = frame, seen
        # While the film is open: the picture's shape is read from the stream.
        if best is not None:
            Path(job["large"]).write_bytes(_jpeg(best, stream, _LARGE))


def _lit(frames: Iterator[Any]) -> Any:
    """The first of ``frames`` that is not dark, or the last one looked at; None: there is none."""
    frame = None
    for frame in itertools.islice(frames, _TRIES):
        if _light(frame) >= _DARK:
            break
    return frame


def _plane(frame: Any, number: int) -> bytes:
    """One plane of a picture made tiny, without the padding at the end of its rows."""
    plane = frame.planes[number]
    data = bytes(plane)
    return b"".join(
        data[row * plane.line_size : row * plane.line_size + plane.width]
        for row in range(plane.height)
    )


def _light(frame: Any) -> float:
    """How light a picture is, 0 to 255."""
    tiny = _plane(frame.reformat(32, 18, "gray"), 0)
    return sum(tiny) / len(tiny)


def _to_see(frame: Any) -> float:
    """How much there is to see in a picture: how much its light varies, how light it is, and
    its colours, of which more than a few are worth no more (a wall of one green)."""
    tiny = frame.reformat(32, 18, "yuv444p")
    light, *colours = (_plane(tiny, number) for number in range(3))
    mean = sum(light) / len(light)
    varied = sum(abs(value - mean) for value in light) / len(light)
    coloured = sum(abs(v - 128) for plane in colours for v in plane) / len(light)
    return varied + min(coloured, 20) + min(mean, 100) / 5


def _jpeg(frame: Any, stream: Any, widest: int) -> bytes:
    """A picture of ``stream`` as a JPEG, at most ``widest`` pixels wide, in the shape it is
    shown in."""
    from fractions import Fraction

    import av

    ratio = float(stream.codec_context.sample_aspect_ratio or 1)
    width = min(widest, frame.width) // 2 * 2
    height = max(2, round(width * frame.height / (frame.width * ratio) / 2) * 2)
    shown = frame.reformat(width, height, "yuvj420p")
    shown.pts, shown.pict_type = 0, 0
    codec = av.CodecContext.create("mjpeg", "w")
    codec.width, codec.height, codec.pix_fmt = width, height, "yuvj420p"
    codec.time_base = Fraction(1, 25)
    codec.qmin = codec.qmax = _JPEG_SCALE
    return b"".join(bytes(p) for p in (*codec.encode(shown), *codec.encode(None)))


def _waves(job: dict[str, Any]) -> list[list[int]]:
    """How loud each of ``job["films"]`` is at ``job["bars"]`` moments, 0 to 100."""
    return [_wave_of(film, job["bars"]) for film in job["films"]]


def _wave_of(film: str, bars: int) -> list[int]:
    """Half a second is heard at each moment: the whole of an hour takes a second."""
    import av

    levels: list[int] = []
    with av.open(film) as container:
        if not container.streams.audio:
            return []
        stream, base = container.streams.audio[0], _base(container)
        each = float(container.duration or 0) / 1_000_000 / bars
        for number in range(bars):
            at = each * (number + 0.5)
            container.seek(int((at + base) * 1_000_000))
            plain, heard = av.AudioResampler("s16", "mono", _RATE), array("h")
            for frame in container.decode(stream):
                # A film is found by its key frames, which may lie long before.
                if float(frame.time or 0) - base < at - 0.1:
                    continue
                for piece in plain.resample(frame):
                    heard.frombytes(bytes(piece.planes[0])[: piece.samples * 2])
                if len(heard) >= _RATE // 2:
                    break
            power = sum(map(operator.mul, heard, heard)) / max(1, len(heard))
            loud = 10 * math.log10(power / 32768**2) if power else _SILENCE_DB
            # From -50 dB (nobody speaks) to -12 dB (somebody shouts).
            levels.append(max(0, min(100, round((loud + 50) / 38 * 100))))
    return levels


class _Clip:
    """One clip: decoded from the frame before its start, encoded from its start to its end."""

    def __init__(
        self, container: Any, job: dict[str, Any], clip: dict[str, Any]
    ) -> None:
        self._container = container
        self._picture = job.get("picture")
        self._video = (
            container.streams[job["video"]]
            if self._picture and job["video"] >= 0
            else None
        )
        self._audio = container.streams[job["track"]] if job["track"] >= 0 else None
        self._start, self._end, self._out = clip["start"], clip["end"], clip["out"]
        self._base = _base(container)
        #: Where its still goes, a third of the way in (None: none is wanted, or it is there).
        self._still: str | None = clip.get("still")
        self._looked = 0

    def write(self) -> None:
        import av

        kind = "webm" if self._video else "mp3"
        streams = [s for s in (self._video, self._audio) if s is not None]
        self._container.seek(
            int(max(0.0, self._start + self._base - 0.2) * 1_000_000), backward=True
        )
        with av.open(self._out, "w", format=kind) as output:
            picture = (
                self._add_video(output, self._video)
                if self._video is not None
                else None
            )
            sound = self._add_audio(output, kind) if self._audio is not None else None
            waiting = {s.index for s in streams}
            for packet in self._container.demux(*streams):
                if packet.stream.index not in waiting:
                    if not waiting:
                        break
                    continue
                for frame in packet.decode():
                    at = float(frame.time or 0) - self._base
                    if at >= self._end:
                        waiting.discard(packet.stream.index)
                        break
                    if packet.stream is self._video:
                        if at >= self._start and picture is not None:
                            self._keep_still(frame, at)
                            self._put_picture(output, picture, frame, at)
                    elif sound is not None:
                        length = frame.samples / frame.sample_rate
                        if at + length > self._start:
                            self._put_sound(output, sound, frame)
            self._finish(output, picture, sound)

    def _add_video(self, output: Any, film: Any) -> Any:
        source = film.codec_context
        wanted: dict[str, Any] = self._picture or {}
        # Never made bigger than the film; both sides even, as the 4:2:0 picture needs.
        width = min(int(wanted["width"]), source.width) // 2 * 2
        ratio = float(source.sample_aspect_ratio or 1)
        height = max(2, round(width * source.height / (source.width * ratio) / 2) * 2)
        stream = output.add_stream(
            "libvpx-vp9",
            rate=film.average_rate or 25,
            options={
                "crf": str(wanted["crf"]),
                "deadline": "good",
                "cpu-used": "5",
                "row-mt": "1",
            },
        )
        codec = stream.codec_context
        codec.width, codec.height, codec.pix_fmt = width, height, "yuv420p"
        codec.bit_rate = 0  # quality alone decides (CRF)
        codec.thread_count = 0
        self._size = (width, height)
        return stream

    def _add_audio(self, output: Any, kind: str) -> Any:
        import av

        codec, rate, bits = (
            ("libopus", 48_000, 48_000)
            if kind == "webm"
            else ("libmp3lame", 24_000, 40_000)
        )
        stream = output.add_stream(codec, rate=rate, layout="mono")
        stream.codec_context.bit_rate = bits
        self._rate = rate
        self._resampler = av.AudioResampler(
            format=stream.codec_context.format.name, layout="mono", rate=rate
        )
        #: Samples written so far; -1: none yet.
        self._sent = -1
        return stream

    def _keep_still(self, frame: Any, at: float) -> None:
        """Write the clip's still from the first light frame a third of the way in. A clip
        without one is as good a clip: whatever goes wrong here ends nothing."""
        if self._still is None or at < self._start + (self._end - self._start) / 3:
            return
        self._looked += 1
        try:
            if self._looked < _TRIES * 25 and _light(frame) < _DARK:
                return
            Path(self._still).write_bytes(_jpeg(frame, self._video, _OF_CLIP))
        except Exception as exc:
            sys.stderr.write(f"no still: {exc}\n")
        self._still = None

    def _put_picture(self, output: Any, stream: Any, frame: Any, at: float) -> None:
        from fractions import Fraction

        shown = frame.reformat(*self._size, "yuv420p")
        shown.time_base = Fraction(1, 90_000)
        shown.pts = round((at - self._start) * 90_000)
        shown.pict_type = 0
        output.mux(stream.encode(shown))

    def _put_sound(self, output: Any, stream: Any, frame: Any) -> None:
        if self._sent < 0:
            # Sound that starts after the clip's start keeps its place against the picture.
            late = float(frame.time or 0) - self._base - self._start
            self._sent = max(0, round(late * self._rate))
        frame.pts = None
        for piece in self._resampler.resample(frame):
            self._mux_sound(output, stream, piece)

    def _mux_sound(self, output: Any, stream: Any, piece: Any) -> None:
        from fractions import Fraction

        piece.time_base = Fraction(1, self._rate)
        piece.pts = self._sent
        self._sent += piece.samples
        output.mux(stream.encode(piece))

    def _finish(self, output: Any, picture: Any, sound: Any) -> None:
        if sound is not None:
            if self._sent >= 0:
                for piece in self._resampler.resample(None):
                    self._mux_sound(output, sound, piece)
            output.mux(sound.encode(None))
        if picture is not None:
            output.mux(picture.encode(None))


_COMMANDS = {
    "probe": _probe,
    "subtitle": _subtitle,
    "sound": _sound,
    "cut": _cut,
    "stills": _stills,
    "waves": _waves,
}


def main(argv: list[str]) -> int:
    """Run the job in ``argv[0]``. Returns the exit code (0: done, its result written)."""
    if len(argv) != 1:
        sys.stderr.write("usage: cli.py <job.json>\n")
        return 2
    try:
        job = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
        result = _COMMANDS[job["do"]](job)
        if "out" in job:
            Path(job["out"]).write_text(json.dumps(result), encoding="utf-8")
    except (
        Exception
    ) as exc:  # boundary: the parent only sees the exit code and this line
        _say(error=f"{type(exc).__name__}: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
