"""Игроки и караваны; модуль не зависит от tkinter."""
from dataclasses import dataclass, field

try:
    from .cards import Card, Deck
except ImportError:
    from cards import Card, Deck


@dataclass
class Load:
    card: Card
    attachments: list = field(default_factory=list)

    @property
    def factor(self):
        return 2 ** sum(card.rank == 'K' for card in self.attachments)

    @property
    def value(self):
        return self.card.value * self.factor

    def all_cards(self):
        return [self.card] + self.attachments[:]

    def __str__(self):
        boost = f'×{self.factor}' if self.factor > 1 else ''
        queens = ' '.join(str(c) for c in self.attachments if c.rank == 'Q')
        return f'{self.card}{boost}' + (f' [{queens}]' if queens else '')


class Caravan:
    def __init__(self):
        self.loads = []

    def total(self):
        return sum(load.value for load in self.loads)

    @property
    def direction(self):
        if len(self.loads) < 2:
            return 0
        delta = self.loads[-1].card.value - self.loads[-2].card.value
        direction = 1 if delta > 0 else -1
        queens = sum(c.rank == 'Q' for c in self.loads[-1].attachments)
        return direction * (-1 if queens % 2 else 1)

    @property
    def suit(self):
        if not self.loads:
            return ''
        last = self.loads[-1]
        queens = [c for c in last.attachments if c.rank == 'Q']
        return queens[-1].suit if queens else last.card.suit

    def can_add(self, card):
        if not card.is_number:
            return False
        if not self.loads:
            return True
        delta = card.value - self.loads[-1].card.value
        return delta != 0 and (delta * self.direction >= 0 or card.suit == self.suit)

    def targets(self, card):
        if card.is_number:
            return [len(self.loads)] if self.can_add(card) else []
        if card.rank == 'Q':
            return [len(self.loads) - 1] if self.loads else []
        return list(range(len(self.loads)))

    def add(self, card):
        if not self.can_add(card):
            raise ValueError('Недопустимая числовая карта')
        self.loads.append(Load(card))

    def attach(self, card, index):
        if card.rank not in ('Q', 'K') or index not in self.targets(card):
            raise ValueError('Недопустимая цель фигуры')
        self.loads[index].attachments.append(card)

    def remove(self, index):
        if not 0 <= index < len(self.loads):
            raise ValueError('Нет карты для удаления')
        return self.loads.pop(index).all_cards()

    def play(self, card, index):
        if index not in self.targets(card):
            raise ValueError('Недопустимая цель')
        return card.apply(self, index)

    def dismantle(self):
        cards = [card for load in self.loads for card in load.all_cards()]
        self.loads.clear()
        return cards


class Player:
    def __init__(self, name, deck=None):
        self.name = name
        self.deck = deck if deck is not None else Deck()
        self.hand = []
        self.caravans = [Caravan() for _ in range(3)]
        self.started = 0

    def draw_to(self, limit):
        while len(self.hand) < limit:
            card = self.deck.draw()
            if card is None:
                break
            self.hand.append(card)
