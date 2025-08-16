import cv2
import numpy as np
import threading

import time

from scripts.detection import Detection
from scripts.roi import ROI


class VideoProcessor:
    def __init__(
        self,
        main,
        video_list,
        template_path,
        thread_count=1,
        roi=ROI(0, 0, 0, 0),
        match_threshold=0.8,
    ):
        self.main = main
        self.video_list = video_list.copy()
        self.template = cv2.imread(template_path)
        self.template_height, self.template_width = self.template.shape[:-1]
        self.thread_count = thread_count
        self.roi = roi
        self.match_threshold = match_threshold

        self.weapon_templates = {
            "870": cv2.imread("./weapons/870_1440.png"),
            "ak105": cv2.imread("./weapons/ak105_1440.png"),
            "ak107": cv2.imread("./weapons/ak107_1440.png"),
            "choke": cv2.imread("./weapons/choke_1440.png"),
            "m4": cv2.imread("./weapons/m4_1440.png"),
            "m16": cv2.imread("./weapons/m16_1440.png"),
            "m17": cv2.imread("./weapons/m17_1440.png"),
            "m24": cv2.imread("./weapons/m24_1440.png"),
            "m67": cv2.imread("./weapons/m67_1440.png"),
            "m249": cv2.imread("./weapons/m249_1440.png"),
            "rpg7": cv2.imread("./weapons/rpg7_1440.png"),
            "rpk": cv2.imread("./weapons/rpk_1440.png"),
            "scar": cv2.imread("./weapons/scar_1440.png"),
            "supernova": cv2.imread("./weapons/supernova_1440.png"),
            "sv98": cv2.imread("./weapons/sv98_1440.png"),
        }

        self.processed_frames = 0
        self.total_frames = 0

        for video in self.video_list.get():
            video.remaining_frames = video.frame_count
            self.total_frames += video.frame_count

        self.thread_images = []
        for _ in range(thread_count):
            self.thread_images.append(None)

        self.canceled = False

    def begin_processing(self):
        self.detections = []
        for _ in range(self.total_frames):
            self.detections.append([])

        self.dispatcher = threading.Thread(
            target=lambda: self.__thread_dispacher(self.thread_count)
        )
        self.dispatcher.start()

        return self.dispatcher

    def cancel_processing(self):
        self.canceled = True

    def get_thread_image(self, thread):
        return self.thread_images[thread]

    def get_progress(self):
        return self.progress

    def __thread_dispacher(self, thread_count):
        self.dispatched_threads_count = 0

        start_time = time.time()

        self.thread_indicies = []

        last_dispatched_frame = 0
        self.dispatched_threads = []
        while not self.canceled:
            progress = self.processed_frames / self.total_frames
            eta = (1 - progress) / max(progress / (time.time() - start_time), 0.0001)

            self.progress = progress
            self.eta = eta

            # print(
            #     str(round(self.processed_frames / self.total_frames * 100, 2)) + "%",
            #     round(eta, 2),
            # )

            t_count = len(self.dispatched_threads)
            for i in range(t_count - 1, 0, -1):
                if not self.dispatched_threads[i].is_alive():
                    del self.dispatched_threads[i]

            if self.processed_frames >= self.total_frames - 10:
                break

            if self.dispatched_threads_count >= thread_count:
                time.sleep(1)
                continue

            video = self.video_list.get_video(last_dispatched_frame)

            if video is None:
                print("Video is None!")
                time.sleep(1)
                continue

            path = video.path
            start_frame = last_dispatched_frame - video.start_frame
            frame_count = min(256, video.remaining_frames)

            thread_index = self.dispatched_threads_count
            if len(self.thread_indicies) > 0:
                thread_index = self.thread_indicies.pop()

            dispatched_thread = threading.Thread(
                target=lambda: self.__process_thread(
                    path, start_frame, frame_count, video.start_frame, thread_index
                )
            )
            dispatched_thread.start()
            self.dispatched_threads.insert(thread_index, dispatched_thread)

            video.remaining_frames -= frame_count
            last_dispatched_frame += frame_count
            self.dispatched_threads_count += 1

            time.sleep(0.1)

        for thread in self.dispatched_threads:
            thread.join()

        if not self.canceled:
            self.main.finish_processing()

    def __process_thread(
        self,
        video_path: str,
        start_frame: int,
        frame_count: int,
        data_start: int,
        thread_index: int,
    ):
        w, h = self.template_height, self.template_width
        cap = cv2.VideoCapture(video_path)
        cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)

        current_frame = 0
        while current_frame <= frame_count and not self.canceled:
            ret, frame = cap.read()

            if not ret:
                break

            roi = frame[
                self.roi.y : self.roi.y + self.roi.height,
                self.roi.x : self.roi.x + self.roi.width,
            ]

            res = cv2.matchTemplate(roi, self.template, cv2.TM_CCOEFF_NORMED)
            loc = np.where(res >= self.match_threshold)

            progress = current_frame / frame_count
            frame = cv2.rectangle(
                frame, (0, 1440), (int(progress * 2560), 1425), (0, 255, 0), -1
            )

            detections = []
            for pt in zip(*loc[::-1]):
                cv2.rectangle(
                    frame,
                    (pt[0] + self.roi.x, pt[1] + self.roi.y),
                    (pt[0] + h + self.roi.x, pt[1] + w + self.roi.y),
                    (0, 0, 255),
                    4,
                )

                weapon = self.check_for_weapons(frame, pt[0], pt[1])
                detections.append(Detection(pt[0], pt[1], weapon))

            self.detections[data_start + start_frame + current_frame] = detections

            self.thread_images[thread_index] = frame

            current_frame += 1
            self.processed_frames += 1

        self.thread_indicies.append(thread_index)
        self.dispatched_threads_count -= 1

    def check_for_weapons(self, frame, start_x, start_y):
        x = self.roi.x
        y = int(self.roi.y + start_y + self.template_height / 2)

        width = self.roi.width

        best_value = 0
        best_weapon = "None"

        for weapon in self.weapon_templates:
            weapon_height, weapon_width = self.weapon_templates[weapon].shape[:-1]

            roi_x1 = x
            roi_y1 = int(y - weapon_height / 2) - 5
            roi_x2 = x + width
            roi_y2 = int(y + weapon_height / 2) + 5

            weapon_roi = frame[
                roi_y1:roi_y2,
                roi_x1:roi_x2,
            ]

            # cv2.rectangle(
            #     frame,
            #     (roi_x1, roi_y1),
            #     (roi_x2, roi_y2),
            #     (0, 255, 0),
            #     1,
            # )

            res = cv2.matchTemplate(
                weapon_roi, self.weapon_templates[weapon], cv2.TM_CCOEFF_NORMED
            )
            min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res)

            if max_val >= best_value:
                best_value = max_val
                best_weapon = weapon

        return best_weapon
