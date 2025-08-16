import cv2


class Video:
    def __init__(self, path):
        self.path = path

        cap = cv2.VideoCapture(path)
        self.fps = cap.get(cv2.CAP_PROP_FPS)
        self.delay = int(1000 / self.fps)
        self.frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.width = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
        self.height = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
        self.cap = cap

        self.start_frame = 0
        self.end_frame = 0


class VideoList:
    def __init__(self, paths):
        self.__paths = paths
        self.__videos = []

        self.total_frames = 0
        for path in paths:
            newVideo = Video(path)

            newVideo.start_frame = self.total_frames
            newVideo.end_frame = newVideo.start_frame + newVideo.frame_count

            self.__videos.append(newVideo)
            self.total_frames += newVideo.frame_count

    def get_video(self, frame: int):
        for video in self.__videos:
            if frame >= video.start_frame and frame < video.end_frame:
                return video

        return None

    def get(self):
        return self.__videos

    def copy(self):
        return VideoList(self.__paths)
