"""Партия, проверка ходов и завершение игры."""
from dataclasses import dataclass

try:
    from .cards import Deck
    from .models import Player
    from .deck_builder import validate_deck
except ImportError:
    from cards import Deck
    from models import Player
    from deck_builder import validate_deck


@dataclass(frozen=True)
class Action:
    kind: str
    index: int = -1
    owner: int = -1
    port: int = -1
    target: int = -1


class Game:
    def __init__(self, rng=None, player_cards=None, opponent_cards=None):
        collections = (player_cards, opponent_cards)
        self.players = []
        for name, cards in zip(('Вы', 'Соперник'), collections):
            if cards is None:
                deck = Deck(rng=rng)
            else:
                deck = Deck(validate_deck(cards), rng=rng)
            self.players.append(Player(name, deck))
        for player in self.players:
            player.draw_to(8)
            # Подготовка без обменов требует трёх числовых карт.
            # Редкую неподходящую раздачу повторяем до начала партии.
            for _ in range(100):
                if sum(card.is_number for card in player.hand) >= 3:
                    break
                player.deck.put_back(player.hand)
                player.hand.clear()
                player.draw_to(8)
            else:
                raise ValueError('Не удалось получить три стартовые числовые карты')
        self.current = 0
        self.turn = 1
        self.winner = None
        self.finished = False
        self.draw = False
        self.discard = []
        self.passes = 0
        self.log = ['Сформируйте три каравана: по одной числовой карте в каждый.']

    @property
    def setup(self):
        return any(player.started < 3 for player in self.players)

    def leaders(self):
        result = []
        for port in range(3):
            values = [p.caravans[port].total() for p in self.players]
            valid = [v if 21 <= v <= 26 else 0 for v in values]
            result.append(None if valid[0] == valid[1] else int(valid[1] > valid[0]))
        return result

    def check_end(self):
        if self.setup:
            return
        leaders = self.leaders()
        if None not in leaders:
            self.winner = 0 if leaders.count(0) >= 2 else 1
            self.finished = True

    def legal_actions(self):
        if self.finished:
            return []
        side = self.current
        player = self.players[side]
        actions = []
        for index, card in enumerate(player.hand):
            if not self.setup and len(player.deck):
                actions.append(Action('replace', index))
            for owner, other in enumerate(self.players):
                if card.is_number and owner != side:
                    continue
                for port, caravan in enumerate(other.caravans):
                    if self.setup and (owner != side or not card.is_number or caravan.loads):
                        continue
                    for target in caravan.targets(card):
                        actions.append(Action('play', index, owner, port, target))
        if not self.setup:
            actions.extend(Action('dismantle', owner=side, port=port)
                           for port, caravan in enumerate(player.caravans) if caravan.loads)
        return actions or [Action('pass')]

    def apply(self, action):
        if action not in self.legal_actions():
            raise ValueError('Недопустимый ход или партия уже завершена')
        side = self.current
        player = self.players[side]
        was_setup = self.setup
        if action.kind == 'pass':
            message = 'нет доступных действий, пропуск'
            self.passes += 1
        else:
            self.passes = 0
            if action.kind == 'dismantle':
                caravan = player.caravans[action.port]
                cards = caravan.dismantle()
                player.deck.put_back(cards)
                message = f'снос каравана {action.port + 1}, в колоду возвращено {len(cards)} карт'
            else:
                card = player.hand.pop(action.index)
                if action.kind == 'replace':
                    self.discard.append(card)
                    player.hand.append(player.deck.draw())
                    message = f'замена {card}'
                else:
                    caravan = self.players[action.owner].caravans[action.port]
                    before = caravan.total()
                    self.discard.extend(caravan.play(card, action.target))
                    message = (f'{card}: {card.effect}, караван {action.port + 1} '
                               f'({self.players[action.owner].name}), {before} → {caravan.total()}')
                    if was_setup:
                        player.started += 1
                    else:
                        player.draw_to(5)
        self.log.append(f'{player.name}: {message}')
        self.log = self.log[-4:]
        self.check_end()
        if self.passes >= 2 and not self.finished:
            self.finished = self.draw = True
            self.log.append('Ничья: у обоих игроков нет доступных действий.')
        if not self.finished:
            other = 1 - side
            # Завершивший старт игрок ждёт, пока второй выложит три карты.
            self.current = side if self.setup and self.players[other].started == 3 else other
            self.turn += 1
        return self.log[-1]
