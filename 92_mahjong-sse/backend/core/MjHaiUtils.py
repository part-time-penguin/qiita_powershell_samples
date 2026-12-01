from .MjHai import HAI, HAI_NUM, HAI_TYPE_NUM, HAIColor
import random


class HaiUtil:
    @staticmethod
    def find_count(hais, hai):
        count = 0
        for temp in hais:
            if temp is hai:
                count = count + 1
        return count

    @staticmethod
    def is_pairs(candidate):
        if len(candidate) == 2:
            if candidate[0] == candidate[1]:
                return True
        return False

    @staticmethod
    def is_triplets(candidate):
        if len(candidate) == 3:
            if candidate[0] == candidate[1] and candidate[0] == candidate[2]:
                return True
        return False

    @staticmethod
    def is_straight(candidate):
        if len(candidate) == 3:
            sorted_list = sorted(candidate)
            if (
                sorted_list[0].next(1) == sorted_list[1]
                and sorted_list[0].next(2) == sorted_list[2]
            ):
                return True
        return False

    @staticmethod
    def is_combinations(candidate):
        if len(candidate) == 3:
            if HaiUtil.is_triplets(candidate):
                return True
            elif HaiUtil.is_straight(candidate):
                return True
            return False
        elif len(candidate) == 2:
            return HaiUtil.is_pairs(candidate)
        return False

    @staticmethod
    def remove_hais(org_hais, remove_hais):
        temp_hais = list(org_hais)
        for hai in remove_hais:
            temp_hais.remove(hai)
        return temp_hais

    @staticmethod
    def hais_all():
        hais = []
        for i in range(HAI_NUM):
            hais.append(HAI(i % HAI_TYPE_NUM))
        random.shuffle(hais)
        return hais

    @staticmethod
    def is_valid_hai_value(value: int) -> bool:
        return 0 <= value < HAI_TYPE_NUM

    @staticmethod
    def get_hai_color(value: int) -> HAIColor:
        return HAI(value).color()
