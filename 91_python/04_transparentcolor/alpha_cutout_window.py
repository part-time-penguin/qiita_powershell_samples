import tkinter
from PIL import Image, ImageTk


class TransparentWindow:
    """透過画面(アルファ値くり抜き)"""

    FRAME_OFFSET = -2
    # くり抜き色は画像に含まれない色を選ぶ
    KEY_COLOR = "#ff00ff"
    KEY_RGBA = (255, 0, 255, 255)
    # このアルファ値未満をくり抜き対象にする
    ALPHA_THRESHOLD = 128

    def __init__(self, main, image, position=(0, 0), size=(0, 0)):
        """コンストラクタ"""

        self.main = main
        main.config(bg=self.KEY_COLOR)
        self.image = image.convert("RGBA")
        self.window_position = position
        self.window_size = size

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

        self.init_canvas(self.main, self.build_display_image())

    def build_display_image(self):
        """アルファ値を見て表示用画像を作る"""

        # アルファ値が閾値未満のピクセルだけを塗りつぶすマスク
        cut_mask = self.image.getchannel("A").point(
            lambda value: 255 if value < self.ALPHA_THRESHOLD else 0
        )

        composed = self.image.convert("RGB")

        # 透明部分はくり抜き色で塗りつぶす
        composed.paste(self.key_image, mask=cut_mask)

        return composed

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
        self.canvas.bind("<Button-1>", self.click_canvas_event)

        # PIL.Image から PhotoImage 生成
        self.photo_image = ImageTk.PhotoImage(image=image)

        # canvasに画像を表示
        self.canvas.create_image(
            self.photo_image.width() / 2,
            self.photo_image.height() / 2,
            image=self.photo_image,
        )

    def click_canvas_event(self, event):
        """canvasクリックイベント"""

        print("click:(x:" + str(event.x) + ",y=" + str(event.y) + ")")

        self.main.quit()


if __name__ == "__main__":

    # 画像ファイルを開く
    pil_image = Image.open("./character.png")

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
