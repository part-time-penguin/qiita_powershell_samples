from .MjHai import HAI, HAI_NUM, HAI_TYPE_NUM
from .MjHaiUtils import HaiUtil
import itertools


class AgariChecker:
    def __init__(self, hais):
        self.hais = sorted(hais)
        self.agari_list = []
        self.scrap_list = []

    def _is_kokusi(self):
        kokusi = [
            HAI.M1,
            HAI.M9,
            HAI.P1,
            HAI.P9,
            HAI.S1,
            HAI.S9,
            HAI.DW,
            HAI.DR,
            HAI.DG,
            HAI.WW,
            HAI.WS,
            HAI.WE,
            HAI.WN,
        ]

        rest_hais = list(self.hais)
        for hai in kokusi:
            if hai in rest_hais:
                rest_hais.remove(hai)
            else:
                break

        if len(rest_hais) == 1:
            if rest_hais[0] in kokusi:
                tokens = []
                tokens.append(list(self.hais))
                self.agari_list.append(tokens)
                return True
        return False

    def _is_seven_pairs(self):
        rest_hais = list(self.hais)
        tokens = []
        for index in range(7):
            pairs_itr = itertools.combinations(rest_hais, 2)
            for pairs_candidate in pairs_itr:
                if HaiUtil.is_pairs(pairs_candidate):
                    rest_hais = HaiUtil.remove_hais(rest_hais, pairs_candidate)
                    tokens.append(list(pairs_candidate))
                    break
                else:
                    return False

        self.agari_list.append(tokens)
        return True

    def _split_combinations(self, hais, tokens=[], commit_tokens=[]):
        results = list(commit_tokens)
        rest_hais = list(hais)

        token_size = 3
        if len(rest_hais) < 3:
            token_size = 2

        find_combinations = False

        itr = itertools.combinations(rest_hais, token_size)
        for candidate in itr:
            if HaiUtil.is_combinations(candidate):
                find_combinations = True
                next_hais = HaiUtil.remove_hais(rest_hais, candidate)
                next_tokens = list(tokens)
                next_tokens.append(candidate)
                if len(next_hais) > 0:
                    results = self._split_combinations(
                        next_hais, tokens=next_tokens, commit_tokens=results
                    )
                else:
                    next_tokens = sorted(next_tokens)
                    if not next_tokens in results:
                        results.append(next_tokens)

        if not find_combinations:
            self._set_scrap_list(hais)

        return results

    def _is_standerd(self):
        rest_hais = list(self.hais)
        self.agari_list.extend(self._split_combinations(rest_hais))

        if len(self.agari_list) > 0:
            return True
        return False

    def is_agari(self):
        return self._is_kokusi() or self._is_seven_pairs() or self._is_standerd()

    def is_tenpai(self):
        for hai_value in range(HAI_TYPE_NUM):
            temp_hais = list(self.hais)
            temp_hais.append(HAI(hai_value))
            temp_checker = AgariChecker(temp_hais)
            if temp_checker.is_agari():
                return True
        return False

    def _set_scrap_list(self, hais):
        if len(self.scrap_list) == 0:
            self.scrap_list.append(hais)
        else:
            if len(self.scrap_list[0]) > len(hais):
                self.scrap_list = []
                self.scrap_list.append(hais)
            elif len(self.scrap_list[0]) == len(hais):
                if not hais in self.scrap_list:
                    self.scrap_list.append(hais)


    @staticmethod
    def is_nine_gates_draw(hais_13):
        yao_chu_hais = [
            HAI.M1, HAI.M9,
            HAI.P1, HAI.P9,
            HAI.S1, HAI.S9,
            HAI.DW, HAI.DR, HAI.DG,
            HAI.WW, HAI.WS, HAI.WE, HAI.WN,
        ]

        unique_yao_chu_count = 0
        for hai in yao_chu_hais:
            if hai in hais_13:
                unique_yao_chu_count += 1

        return unique_yao_chu_count >= 9


if __name__ == "__main__":
    import random
    import time

    while True:
        hais = HaiUtil.hais_all()

        tehai = hais[:14]
        print("\r{}".format(sorted(tehai)), end="")

        obj = AgariChecker(tehai)
        if obj.is_agari():
            print("\n OK.")

            for n, agari in enumerate(obj.agari_list):
                print("{} {}".format(n, sorted(agari)))
            break
