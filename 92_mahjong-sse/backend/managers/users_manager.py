import random

from player.cpu_player import CPUPlayer


class UsersManager:
    def __init__(self):
        self.players = []
        self.current_player_index = 0

    def initialize_web_player(self, web_player, shuffle: bool = True):
        self.players = [web_player] + [CPUPlayer(f"CPU {i}") for i in range(2, 5)]
        if shuffle:
            random.shuffle(self.players)
        self.current_player_index = 0

    def get_current_player(self):
        return self.players[self.current_player_index]

    def next_player(self):
        self.current_player_index = (self.current_player_index + 1) % len(self.players)
        return self.get_current_player()

    def set_current_player(self, player):
        for i, p in enumerate(self.players):
            if p == player:
                self.current_player_index = i
                break

    def get_players(self):
        return self.players

    def get_next_player_from(self, player):
        try:
            player_index = self.players.index(player)
            next_index = (player_index + 1) % len(self.players)
            return self.players[next_index]
        except ValueError:
            return None

    def get_kamicha_of(self, player):
        try:
            player_index = self.players.index(player)
            kamicha_index = (player_index - 1 + len(self.players)) % len(self.players)
            return self.players[kamicha_index]
        except ValueError:
            return None
