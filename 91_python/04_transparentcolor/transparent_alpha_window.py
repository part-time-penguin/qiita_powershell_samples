import ctypes
from ctypes import wintypes
import tkinter
from PIL import Image, ImageGrab, ImageTk

user32 = ctypes.windll.user32
user32.GetParent.restype = wintypes.HWND
user32.GetParent.argtypes = [wintypes.HWND]
user32.SetWindowDisplayAffinity.restype = wintypes.BOOL
user32.SetWindowDisplayAffinity.argtypes = [wintypes.HWND, wintypes.DWORD]

# 自ウィンドウを画面キャプチャの対象外にする(Windows 10 2004以降)
WDA_EXCLUDEFROMCAPTURE = 0x00000011


class TransparentWindow:
    """透過画面(アルファ合成)"""

    FRAME_OFFSET = -2
    # くり抜き色は画像に含まれない色を選ぶ
    KEY_COLOR = "#ff00ff"
    KEY_RGBA = (255, 0, 255, 255)
    # このアルファ値未満をくり抜き対象にする
    ALPHA_THRESHOLD = 8
    # 背景の再取得間隔(ミリ秒)
    REFRESH_MS = 500

    def __init__(self, main, image, position=(0, 0), size=(0, 0)):
        """コンストラクタ"""

        self.main = main
        main.config(bg=self.KEY_COLOR)
        self.image = image.convert("RGBA")
        self.window_position = position
        self.window_size = size

        self.timer_id = None
        self.drag_offset = (0, 0)
        self.photo_image = None

        # アルファ値が小さいピクセルだけを塗りつぶすマスク
        self.cut_mask = self.image.getchannel("A").point(
            lambda value: 255 if value < self.ALPHA_THRESHOLD else 0
        )
        self.key_image = Image.new("RGBA", self.image.size, self.KEY_RGBA)

        self.main.geometry(
            str(self.window_size[0])
            + "x"
            + str(self.window_size[1])
            + "+"
            + str(self.window_position[0])
            + "+"
            + str(self.window_position[1])
        )

        self.main.wm_overrideredirect(True)
        self.main.wm_attributes("-topmost", True)
        # 透過表示(くり抜き)色を指定
        self.main.wm_attributes("-transparentcolor", self.KEY_COLOR)

        self.init_canvas(self.main, self.image)

        # 背景取得前にウィンドウ位置を確定させる
        self.main.update()

        self.exclude_from_capture()

        self.refresh()

    def exclude_from_capture(self):
        """自ウィンドウを背景取得に写り込ませない"""

        # winfo_id()はTk内部の子ウィンドウなので親を取得する
        hwnd = user32.GetParent(self.main.winfo_id())

        if not user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE):
            print("warning: 自ウィンドウのキャプチャ除外に失敗しました")

    def init_canvas(self, frame, image):
        """canvas初期化"""

        # canvas作成
        self.canvas = tkinter.Canvas(
            frame,
            width=image.width,
            height=image.height,
            bg=self.KEY_COLOR,
            bd=0,
            highlightthickness=0,
        )

        # 枠を消すためにマイナス値を指定
        self.canvas.place(x=self.FRAME_OFFSET, y=self.FRAME_OFFSET)

        # クリックイベント
        self.canvas.bind("<Button-1>", self.press_canvas_event)
        self.canvas.bind("<B1-Motion>", self.drag_canvas_event)
        self.canvas.bind("<Double-Button-1>", self.close_canvas_event)

        # 合成画像は再描画で差し替えるので入れ物だけ作る
        self.image_id = self.canvas.create_image(image.width / 2, image.height / 2)

    def capture_background(self):
        """canvasの背後にある画面を取得"""

        self.main.update_idletasks()

        left = self.canvas.winfo_rootx()
        top = self.canvas.winfo_rooty()
        width, height = self.image.size

        return ImageGrab.grab(
            bbox=(left, top, left + width, top + height), all_screens=True
        )

    def compose(self):
        """背景と画像をアルファ合成"""

        background = self.capture_background().convert("RGBA")
        composed = Image.alpha_composite(background, self.image)

        # 透明部分はくり抜き色で塗りつぶす
        composed.paste(self.key_image, mask=self.cut_mask)

        return composed.convert("RGB")

    def redraw(self):
        """canvas再描画メソッド"""

        self.photo_image = ImageTk.PhotoImage(image=self.compose())
        self.canvas.itemconfigure(self.image_id, image=self.photo_image)

    def refresh(self):
        """一定時間ごとに背景を取り直す"""

        self.redraw()
        self.timer_id = self.main.after(self.REFRESH_MS, self.refresh)

    def press_canvas_event(self, event):
        """canvasクリックイベント"""

        print("click:(x:" + str(event.x) + ",y=" + str(event.y) + ")")

        self.drag_offset = (
            event.x_root - self.main.winfo_rootx(),
            event.y_root - self.main.winfo_rooty(),
        )

    def drag_canvas_event(self, event):
        """canvasドラッグイベント"""

        self.main.geometry(
            "+"
            + str(event.x_root - self.drag_offset[0])
            + "+"
            + str(event.y_root - self.drag_offset[1])
        )

        self.redraw()

    def close_canvas_event(self, event):
        """canvasダブルクリックイベント"""

        if self.timer_id:
            self.main.after_cancel(self.timer_id)
            self.timer_id = None

        self.main.quit()


if __name__ == "__main__":

    # 表示倍率が100%以外でも座標がずれないようにする
    ctypes.windll.shcore.SetProcessDpiAwareness(2)

    # 画像ファイルを開く
    pil_image = Image.open("./character.png")
    # サイズ調整 1/4
    # pil_image = pil_image.resize(
    #     (int(pil_image.width / 4),
    #      int(pil_image.height / 4)),
    #     Image.LANCZOS)

    # 透過画面表示
    root = tkinter.Tk()

    window_position = (
        root.winfo_screenwidth() - pil_image.width - 100,
        root.winfo_screenheight() - pil_image.height - 50,
    )

    TransparentWindow(
        main=root,
        image=pil_image,
        position=window_position,
        size=(pil_image.width, pil_image.height),
    )
    root.mainloop()
