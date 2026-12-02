"""Rebuild every animation in this repository.

Run from anywhere:  python scripts/generate_all.py
Each cycle script writes its GIF into the animations folder. If ffmpeg is installed, each GIF is also
converted to an MP4, which is what index.html plays so that students can pause, step and slow down.
"""
import shutil
import subprocess
import sys
from pathlib import Path

repository_folder = Path(__file__).resolve().parent.parent
scripts_folder = repository_folder / "scripts"
animations_folder = repository_folder / "animations"
cycle_names = ["otto", "diesel", "rankine", "refrigeration"]
frames_per_second = 15   # must match frames_per_second in the cycle scripts and FRAMES_PER_SECOND in index.html


def main():
    animations_folder.mkdir(exist_ok=True)
    requested_cycles = sys.argv[1:] or cycle_names
    ffmpeg_path = shutil.which("ffmpeg")
    for cycle_name in requested_cycles:
        if cycle_name not in cycle_names:
            sys.exit(f"Unknown cycle '{cycle_name}'. Choose from: {', '.join(cycle_names)}")
        script_path = scripts_folder / f"{cycle_name}_cycle_animation.py"
        print(f"Generating {cycle_name}_cycle.gif ...")
        subprocess.run([sys.executable, str(script_path)], cwd=animations_folder, check=True)
        if ffmpeg_path:
            gif_path = animations_folder / f"{cycle_name}_cycle.gif"
            video_path = animations_folder / f"{cycle_name}_cycle.mp4"
            subprocess.run(
                [ffmpeg_path, "-y", "-loglevel", "error", "-i", str(gif_path),
                 "-vf", f"setpts=N/({frames_per_second}*TB),scale=trunc(iw/2)*2:trunc(ih/2)*2",
                 "-r", str(frames_per_second), "-pix_fmt", "yuv420p",
                 "-movflags", "+faststart", "-crf", "18", "-g", str(frames_per_second), str(video_path)],
                check=True)
            print(f"  wrote {video_path.name}")
            # WebM copy for browsers that cannot play H.264 (skipped quietly if this ffmpeg lacks the VP9 encoder)
            webm_path = animations_folder / f"{cycle_name}_cycle.webm"
            webm_result = subprocess.run(
                [ffmpeg_path, "-y", "-loglevel", "error", "-i", str(gif_path),
                 "-vf", f"setpts=N/({frames_per_second}*TB),scale=trunc(iw/2)*2:trunc(ih/2)*2",
                 "-r", str(frames_per_second), "-pix_fmt", "yuv420p", "-c:v", "libvpx-vp9", "-crf", "30", "-b:v", "0",
                 "-g", str(frames_per_second), str(webm_path)])
            if webm_result.returncode == 0:
                print(f"  wrote {webm_path.name}")
    if not ffmpeg_path:
        print("ffmpeg was not found, so the MP4 videos were not rebuilt. index.html will still show the GIFs.")


if __name__ == "__main__":
    main()
