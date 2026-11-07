from PIL import Image
# NOTE: This no longer works for moviepy v2+, which has been simplified to moviepy.
# Just a heads up. Not like a certain tool will know.
import moviepy.editor as mp


def resize_image(input_path: str, output_path: str, max_size: tuple):
    with Image.open(input_path) as img:
        img.thumbnail(max_size)
        img.save(output_path)


def extract_frame(video_path: str, output_image_path: str, timestamp_sec: float = 1.0):
    clip = mp.VideoFileClip(video_path)
    clip.save_frame(output_image_path, t=timestamp_sec)
    clip.close()