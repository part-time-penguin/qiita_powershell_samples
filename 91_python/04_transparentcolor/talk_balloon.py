import tkinter
from PIL import Image, ImageTk
import random

# 辞書のキー定義
KEY_IMAGE = "image"
KEY_POSITION = "position"


class TransparentWindow:
    """透過画面"""

    FRAME_OFFSET = -2
    BG_COLOR = "white"

    def __init__(
        self,
        main,
        items,
        position=(0, 0),
        size=(0, 0),
        text_messages=None,
        text_position=(0, 0),
    ):
        """コンストラクタ"""

        self.main = main
        main.config(bg=self.BG_COLOR)
        self.items = items
        self.window_position = position
        self.window_size = size
        self.text_messages = text_messages
        self.text_position = text_position

        self.timre_id = None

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
        # 透過表示(くり抜き)色を指定
        self.main.wm_attributes("-transparentcolor", self.BG_COLOR)
        # ウィンドウ全体が透過される
        # self.main.wm_attributes("-alpha", 0.1)

        self.init_canvas(self.main)

        self.update_canvas()

    def init_canvas(self, frame):
        """canvas初期化"""

        self.photo_images = []

        # canvas作成
        self.canvas = tkinter.Canvas(
            frame,
            width=self.window_size[0],
            height=self.window_size[1],
            bg=self.BG_COLOR,
        )

        # 枠を消すためにマイナス値を指定
        self.canvas.place(x=self.FRAME_OFFSET, y=self.FRAME_OFFSET)
        # クリックイベント
        self.canvas.bind("<Button-1>", self.click_canvas_event)

    def click_canvas_event(self, event):
        """canvasクリックイベント"""

        print("click:(x:" + str(event.x) + ",y=" + str(event.y) + ")")

        if self.timre_id:
            self.main.after_cancel(self.timre_id)
            self.timre_id = None

        self.main.quit()

    def update_canvas(self):
        """canvas描画メソッド"""

        # canvasに画像を描画
        for item in self.items:
            photo_image = ImageTk.PhotoImage(image=item[KEY_IMAGE])
            self.photo_images.append(photo_image)

            self.canvas.create_image(
                item[KEY_POSITION][0], item[KEY_POSITION][1], image=photo_image
            )

        # canvasにテキストを描画
        if self.text_messages and len(self.text_messages) >= 1:
            index = random.randint(0, len(self.text_messages) - 1)
            self.canvas.create_text(
                self.text_position[0],
                self.text_position[1],
                text=self.text_messages[index],
            )

            # テキストが複数ある場合はタイマーで更新する
            self.timre_id = self.main.after(5000, self.update_canvas)


if __name__ == "__main__":

    # 画像ファイルを開く
    character = Image.open("./character.png")
    # サイズ調整 1/4
    character = character.resize(
        (int(character.width / 4), int(character.height / 4)), Image.HAMMING
    )

    balloon = Image.open("./balloon.png")
    # サイズ調整 1/2
    balloon = balloon.resize(
        (int(balloon.width / 2), int(balloon.height / 2)), Image.HAMMING
    )

    image_items = []
    image_items.append(
        {
            KEY_IMAGE: character,
            KEY_POSITION: (
                (character.width / 2) + (balloon.width),
                character.height / 2,
            ),
        }
    )
    image_items.append(
        {KEY_IMAGE: balloon, KEY_POSITION: (balloon.width / 2, character.height / 2)}
    )

    root = tkinter.Tk()

    window_size = (
        character.width + balloon.width,
        max(character.height, balloon.height),
    )

    window_position = (
        root.winfo_screenwidth() - window_size[0] - 100,
        root.winfo_screenheight() - window_size[1] - 50,
    )

    # 透過画面表示
    TransparentWindow(
        main=root,
        items=image_items,
        position=window_position,
        size=window_size,
        text_messages=["Hellow world", "こんにちは世界", "hoge", "ほげ"],
        text_position=(60, 75),
    )
    root.mainloop()
