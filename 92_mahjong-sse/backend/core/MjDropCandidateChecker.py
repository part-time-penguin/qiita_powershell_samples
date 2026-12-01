from .MjAgariChecker import AgariChecker
from .MjHai import HAI, HAIColor
from .MjHaiUtils import HaiUtil
import itertools


class DropCandidateChecker(AgariChecker):
    def __init__(self, hais):
        super().__init__(hais)

    def get_scrap_rank(self):
        point_list = []

        if not self.scrap_list:
            rest_hais = self.hais
        else:
            rest_hais = self.scrap_list[0]

        for index, hai in enumerate(rest_hais):
            point = 0

            if hai.color() == HAIColor.DORAGON or hai.color() == HAIColor.WIND:
                if HaiUtil.find_count(rest_hais, hai) == 1:
                    point -= 100

            if HaiUtil.find_count(rest_hais, hai) == 2:
                point += 5

            if hai.next(1) != HAI.INVALID:
                if hai.next(1) in rest_hais:
                    point += 10
            else:
                point -= 1
            if hai.next(2) != HAI.INVALID:
                if hai.next(2) in rest_hais:
                    point += 5

            if hai.prev(1) != HAI.INVALID:
                if hai.prev(1) in rest_hais:
                    point += 10
            else:
                point -= 1
            if hai.prev(2) != HAI.INVALID:
                if hai.prev(2) in rest_hais:
                    point += 5

            point_list.append({"point": point, "value": hai})

        drop_candidate_list = sorted(point_list, key=lambda x: x["point"])

        result = []
        for item in drop_candidate_list:
            result.append(HAI(item["value"]))

        return result


if __name__ == "__main__":
    loop = 1000
    for _ in range(loop):
        hais = HaiUtil.hais_all()
        tehai = hais[:13]
        yama = hais[13:]
        for i, next_hai in enumerate(yama):
            tehai.append(next_hai)
            print("\r{} {}".format(i, sorted(tehai)), end="")

            obj = DropCandidateChecker(tehai)
            if obj.is_agari():
                print(" OK.")
                for agari in obj.agari_list:
                    print(" {}".format(sorted(agari)))
                break

            scraps = obj.get_scrap_rank()

            tehai.remove(scraps[0])
