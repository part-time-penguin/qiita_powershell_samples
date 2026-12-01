import requests
import json
import time

base_url = "http://127.0.0.1:8000/ms"


def printField(response):
    cells = response["cells"]
    width = response["width"]
    hight = response["height"]
    status = response["status"]

    print("[{}*{}]".format(width, hight))

    for i, cell in enumerate(cells):
        if i % width == 0 and i != 0:
            print("")  # 改行

        if cell["open"] == 0 and cell["flag"] == 1:
            print("F", end="")
        elif cell["open"] == 0 and cell["flag"] == 0:
            print("/", end="")
        elif cell["open"] == 1:
            if "mine" in cell and cell["mine"] == 1:
                print("*", end="")
            elif "number" in cell:
                print("{}".format(cell["number"]), end="")

    print("\nstatus={}\n".format(status))


def main():
    response = requests.post(
        base_url,
        json={
            "seed": int(time.time()),
            "width": 5,
            "hight": 6,
            "mine": 2,
        },
    )
    res_create = response.json()
    session_id = res_create["session"]

    session_url = "{}/{}".format(base_url, session_id)
    response = requests.get(session_url)
    printField(response.json())

    loop = True
    while loop:
        print("input [x y]")
        # "1 0"のようにスペースで区切ってxとyの座標を入力しEnterキー
        input_x, input_y = map(int, input().split())

        response = requests.post(session_url, json={"x": input_x, "y": input_y})
        res_open = response.json()
        printField(res_open)

        if res_open["status"] != "continue":
            loop = False


if __name__ == "__main__":
    main()
