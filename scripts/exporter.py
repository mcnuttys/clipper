import ffmpeg
import subprocess
import threading


class Exporter:
    def __init__(self, video_list, keyframes, output_name, width, height):
        select_args = {}

        self.frame_count = 0

        if len(keyframes) <= 0:
            print("NO KEYFRAMES CANCEL EXPORT")
            return

        for keyframe in keyframes:
            start = int(keyframe["start"])
            end = int(keyframe["end"])

            self.frame_count += end - start

            video = video_list.get_video(start)

            if video is None:
                continue

            start -= int(video.start_frame)
            end -= int(video.start_frame)

            if video.path not in select_args:
                select_args[video.path] = ""

            select_args[video.path] += (
                "between(t," + str(start / video.fps) + "," + str(end / video.fps) + ")+"
            )

        audio_streams = []
        video_streams = []

        for video in video_list.get():
            input = ffmpeg.input(video.path)

            if video.path not in select_args:
                continue

            video_stream = (
                ffmpeg.filter(input.video, "select", select_args[video.path][:-1])
                .filter("setpts", "N/FRAME_RATE/TB")
                .filter("scale", width, height)
            )

            video_streams.append(video_stream)

            audio_stream = ffmpeg.filter(
                input.audio, "aselect", select_args[video.path][:-1]
            ).filter("asetpts", "N/SR/TB")

            audio_streams.append(audio_stream)

        concat_audio = ffmpeg.concat(*audio_streams, v=0, a=1)
        concat_video = ffmpeg.concat(*video_streams)

        output_stream = ffmpeg.output(
            concat_audio,
            concat_video,
            output_name,
        )

        commands = output_stream.get_args()

        filter_index = -1
        map_indices = []

        for i in range(len(commands)):
            command = commands[i]

            if command == "-map":
                map_indices.append(commands[i + 1])

            if command == "-filter_complex":
                filter_index = i

        with open("complex_filter", "w") as file:
            file.write(commands[filter_index + 1])

        command = ["ffmpeg"]
        for video in video_list.get():
            if video.path not in select_args:
                continue

            command.append("-i")
            command.append(video.path)

        command.append("-filter_complex_script")
        command.append("complex_filter")

        for map in map_indices:
            command.append("-map")
            command.append(map)

        command.append("-progress")
        command.append("progress.log")
        # command.append("-loglevel")
        # command.append("quiet")
        command.append(output_name)
        command.append("-y")

        open("progress.log", "w").close()
        threading.Thread(target=lambda: subprocess.run(command)).start()
