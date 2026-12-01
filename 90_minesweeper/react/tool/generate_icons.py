from PIL import Image, ImageDraw, ImageFont

w = 24
h = 24
lineWidth = 2
font_path = "C:/WINDOWS/Fonts/impact.ttf"  # for Windows 太目のフォント
font_size = 20
font_y_offset = -2  # 計算で中央に配置してもいまいちなので微調整
OpenBgColor = (220, 220, 220)
OpenLineColor = (255, 255, 255)

param = [
    {
        "filename": "1.png",
        "text": "1",
        "textColor": (0, 0, 255),
        "bgColor": OpenBgColor,
        "lineColor": OpenLineColor,
    },
    {
        "filename": "2.png",
        "text": "2",
        "textColor": (0, 100, 0),
        "bgColor": OpenBgColor,
        "lineColor": OpenLineColor,
    },
    {
        "filename": "3.png",
        "text": "3",
        "textColor": (255, 0, 0),
        "bgColor": OpenBgColor,
        "lineColor": OpenLineColor,
    },
    {
        "filename": "4.png",
        "text": "4",
        "textColor": (0, 0, 100),
        "bgColor": OpenBgColor,
        "lineColor": OpenLineColor,
    },
    {
        "filename": "5.png",
        "text": "5",
        "textColor": (100, 25, 25),
        "bgColor": OpenBgColor,
        "lineColor": OpenLineColor,
    },
    {
        "filename": "6.png",
        "text": "6",
        "textColor": (0, 100, 100),
        "bgColor": OpenBgColor,
        "lineColor": OpenLineColor,
    },
    {
        "filename": "7.png",
        "text": "7",
        "textColor": (0, 0, 0),
        "bgColor": OpenBgColor,
        "lineColor": OpenLineColor,
    },
    {
        "filename": "8.png",
        "text": "8",
        "textColor": (100, 100, 100),
        "bgColor": OpenBgColor,
        "lineColor": OpenLineColor,
    },
    {
        "filename": "open.png",
        "text": "",  # 0の場合は数字表示しない
        "textColor": (0, 0, 0),
        "bgColor": OpenBgColor,
        "lineColor": OpenLineColor,
    },
    {
        "filename": "mine.png",
        "text": "",
        "textColor": (0, 0, 0),
        "bgColor": (255, 0, 0),
        "lineColor": OpenLineColor,
    },
    # 開く前のはLineの色が違う
    {
        "filename": "close.png",
        "text": "",
        "textColor": (0, 0, 0),
        "bgColor": (128, 128, 128),
        "lineColor": (64, 64, 64),
    },
    {
        "filename": "flag.png",
        "text": "",  # TODO 旗のデザインにしたいが単色
        "textColor": (0, 0, 0),
        "bgColor": (0, 0, 255),
        "lineColor": (64, 64, 64),
    },
]

font = ImageFont.truetype(font_path, font_size)

for item in param:
    image = Image.new("RGB", (w, h), item["bgColor"])
    draw = ImageDraw.Draw(image)

    if item["text"]:
        text_w, text_h = draw.textsize(item["text"], font=font)
        draw.text(
            ((w - text_w) / 2, (h - text_h) / 2 + font_y_offset),
            item["text"],
            item["textColor"],
            font=font,
        )

    draw.line(
        ((0, h - lineWidth), (w, h - lineWidth)), item["lineColor"], width=lineWidth
    )
    draw.line(
        ((w - lineWidth, 0), (w - lineWidth, h)), item["lineColor"], width=lineWidth
    )

    image.save(item["filename"])
