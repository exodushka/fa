class Card:
    def __init__(self):
        self.type = None
        self.value = None
        self.suit = None

class Caravan:
    def __init__(self):
        self.cards = []
        self.special_cards = []
        self.deriction = None

    def get_sum(self):
        total = 0
        for index, card in self.cards:
            total += card.value
            for i in self.special_cards:
                for j in i:
                    if j.type == "King":
                        total += card.value
        return total

    def add_card(self, card: Card, position: int):
        if len(self.cards) == 2:
            self.deriction = "Up" if self.cards[0].value > self.cards[1].value else "Down"
        if position < len(self.cards):
            if card.type == "King":
                self.special_cards.append(card)
            elif card.type == "Queen":
                self.deriction = "Up" if self.deriction == "Down" else "Down"

            return True
        else:
            self.cards.append(card)