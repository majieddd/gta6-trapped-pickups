"""Build the online react clips from source videos you downloaded yourself.

Put each source video in one folder, named by its YouTube ID (any extension),
for example  sources/dckQ56Ro5_0.mp4. Then run:

    python3 cut_online.py sources

For every pickup in cutlist.json whose sources are all present, this writes
  react-online/<ID>_react_online_<slug>.mp4   1080p, for the shoot
  clips/<ID>.mp4                              540p, plays on the page
and adds the ID to clips/clips.json. Pickups with a missing source are listed and skipped.
Needs ffmpeg.
"""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)


def find_source(folder, vid):
    for name in os.listdir(folder):
        if os.path.splitext(name)[0] == vid:
            return os.path.join(folder, name)
    return None


def run(args):
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", *args], check=True)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    src_dir = sys.argv[1]
    cuts = json.load(open(os.path.join(HERE, "cutlist.json")))
    os.makedirs(os.path.join(SITE, "clips"), exist_ok=True)
    clips_json = os.path.join(SITE, "clips", "clips.json")
    have = json.load(open(clips_json)) if os.path.exists(clips_json) else []
    vf = "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p"
    for pid, item in cuts.items():
        srcs = [find_source(src_dir, s["video"]) for s in item["sections"]]
        missing = sorted({s["video"] for s, p in zip(item["sections"], srcs) if not p})
        if missing:
            print(f"skip {pid}: missing {', '.join(missing)}")
            continue
        with tempfile.TemporaryDirectory() as tmp:
            parts = []
            for i, (s, path) in enumerate(zip(item["sections"], srcs)):
                part = os.path.join(tmp, f"{i}.mp4")
                run(["-ss", str(s["start"]), "-to", str(s["end"]), "-i", path, "-vf", vf,
                     "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                     "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", part])
                parts.append(part)
            lst = os.path.join(tmp, "list.txt")
            with open(lst, "w") as f:
                f.writelines(f"file '{p}'\n" for p in parts)
            full = os.path.join(HERE, f"{pid}_react_online_{item['slug']}.mp4")
            run(["-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", full])
            run(["-i", full, "-vf", "scale=-2:540", "-c:v", "libx264", "-preset", "veryfast", "-crf", "29",
                 "-maxrate", "950k", "-bufsize", "1900k", "-c:a", "aac", "-b:a", "96k",
                 "-movflags", "+faststart", os.path.join(SITE, "clips", f"{pid}.mp4")])
        if pid not in have:
            have.append(pid)
        print(f"done {pid} -> {os.path.basename(full)}")
    json.dump(have, open(clips_json, "w"))


if __name__ == "__main__":
    main()
