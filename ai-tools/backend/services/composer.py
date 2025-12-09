import subprocess
import os

class ComposerService:
    def create_clip(self, image_path: str, audio_path: str, subtitle_path: str, duration: float, output_path: str):
        """
        Combines image, audio and subtitles into a video clip with Ken Burns effect.
        """
        frames = int(duration * 25) + 50 # buffer
        
        # FFmpeg filter:
        # 1. Scale and Zoompan (Ken Burns)
        # 2. Subtitles (burn-in). Note: subtitles filter requires escaping path.
        #    For simplicity, we assume relative path or safe absolute path.
        #    On Windows this might need extra escaping.
        
        # Convert subtitle path to style compatible with ffmpeg
        # Replacing backslashes if any, escaping colon for filter graph
        # MUST use absolute path for subtitles filter
        abs_sub_path = os.path.abspath(subtitle_path)
        safe_sub_path = abs_sub_path.replace("\\", "/").replace(":", "\\:")

        # SRT style - 优化字幕样式：更小的字体，更精致的背景
        # FontSize: 18 (更小更精致)
        # PrimaryColour: &H00FFFFFF (白色文字，更清晰)
        # BackColour: &H80101010 (半透明深灰色背景，更柔和精致，不是纯黑)
        # BorderStyle: 3 (带背景框)
        # Outline: 2 (更明显的描边，增强可读性)
        # Shadow: 1 (轻微阴影，增加层次感)
        # MarginV: 40 (底部边距，避免贴底)
        # Bold: 1 (加粗，增强可读性)
        # 背景色格式: &HAABBGGRR (AA=透明度, BB=蓝, GG=绿, RR=红)
        # &H80101010 = 半透明深灰色，比纯黑更柔和
        sub_style = "force_style='FontSize=18,PrimaryColour=&H00FFFFFF,BackColour=&H80101010,BorderStyle=3,Outline=2,Shadow=1,MarginV=40,Bold=1'"
        
        cmd = [
            "ffmpeg", "-y",
            "-loop", "1", "-i", image_path,
            "-i", audio_path,
            "-t", str(duration),
            "-vf", f"scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,zoompan=z='min(zoom+0.0015,1.5)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)',subtitles={safe_sub_path}:{sub_style}",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-shortest",
            output_path
        ]
        
        # print("Running FFmpeg:", " ".join(cmd))
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        return output_path

    def concat_clips(self, clip_paths: list[str], output_path: str):
        """
        Concatenates multiple video clips into one.
        """
        list_file = "list.txt"
        with open(list_file, "w") as f:
            for path in clip_paths:
                abs_path = os.path.abspath(path)
                f.write(f"file '{abs_path}'\n")
        
        cmd = [
            "ffmpeg", "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", list_file,
            "-c", "copy",
            output_path
        ]
        
        subprocess.run(cmd, check=True)
        os.remove(list_file)
        return output_path
