import cv2
import numpy as np


class Clipper:
    def __init__(self, main, video_list, detection_data):
        self.main = main
        self.video_list = video_list
        self.detection_data = detection_data
        self.filtered_detections = []
        self.keyframes = []

        self.prev_length = 18
        self.prev_threshold = 0.8

        self.next_length = 70
        self.next_threshold = 0.3

        self.start_offset = 1.25
        self.end_offset = 0.4

        self.frame_count = 0

    def set_prev_length(self, value):
        self.prev_length = value

    def set_prev_threshold(self, value):
        self.prev_threshold = value

    def set_next_length(self, value):
        self.next_length = value

    def set_next_threshold(self, value):
        self.next_threshold = value

    def set_start_offset(self, value):
        self.start_offset = value

    def set_end_offset(self, value):
        self.end_offset = value

    def filter_detections(self):
        raw_detections = self.detection_data
        detection_frames = []

        lastcount = 0
        for i in range(len(raw_detections)):
            count = len(raw_detections[i])
            prev_count_average = 0
            next_count_average = 0

            lastcount_less = lastcount < count
            prev_average_less = False
            next_average_greater = False

            if lastcount_less:
                frames_to_check = max(min(self.prev_length, (i - 1)), 1)
                for j in range(frames_to_check):
                    prev_count_average += len(raw_detections[i - j - 1])

                prev_count_average /= frames_to_check
                prev_average_less = prev_count_average < count - self.prev_threshold

            if prev_average_less:
                remaining_frames = len(raw_detections) - (i + 1)
                frames_to_check = min(self.next_length, remaining_frames)
                if frames_to_check > 0:
                    for j in range(frames_to_check):
                        next_count_average += len(raw_detections[i + j + 1])

                    next_count_average /= frames_to_check

                next_average_greater = next_count_average > count - self.next_threshold

            if lastcount_less and prev_average_less and next_average_greater:
                detection_frames.append(i)

            lastcount = count

        self.filtered_detections = []

        template = cv2.imread(self.main.template_path)
        template_height, template_width = template.shape[:-1]
        margin = 50

        for frame in detection_frames:
            roi = self.main.roi
            right_side = roi.width

            contains_kill = False
            contains_death = False
            contains_weapon = False

            for detection_data in raw_detections[frame]:
                detection_x, detection_y = int(detection_data.x), int(detection_data.y)

                if detection_x < (right_side - template_width) - margin:
                    contains_kill = True

                if detection_x >= (right_side - template_width) - margin:
                    contains_death = True
                
                if detection_data.weapon == "ak107":
                    contains_weapon = True

            if not (contains_kill and contains_weapon and not contains_death):
                continue

            video = self.video_list.get_video(frame)

            if video is None:
                continue

            cap = video.cap
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame - video.start_frame)

            self.filtered_detections.append(frame)

    def assign_keyframes(self):
        self.keyframes = []
        lastkeyframe = None

        for i in range(len(self.filtered_detections)):
            frame = self.filtered_detections[i]

            video = self.video_list.get_video(frame)
            start = frame - (self.start_offset * video.fps)
            end = frame + (self.end_offset * video.fps)

            if lastkeyframe and start <= lastkeyframe["end"]:
                lastkeyframe["end"] = end
            else:
                new_keyframe = {"start": start, "end": end}

                self.keyframes.append(new_keyframe)
                lastkeyframe = new_keyframe

        self.frame_count = 0
        for keyframe in self.keyframes:
            self.frame_count += keyframe["end"] - keyframe["start"]
