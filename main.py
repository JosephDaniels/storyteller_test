def test():
    print("Hello world!")
    char = Character(name="fucker")
    print(char.name)

class Event(object):
    def __init__(self,name):
        self.name = name
        self.description = ""
        self.effects = []
    def do_all_effects(self):
        for effect in self.effects:
            parse_effect(effect)

    def parse_effect(self, effect):
        effect_string = effect
        
class Player(Creature):
    def __init__(self, name):
        self.name = name
        self.hunger = 100
        self.thirst = 100
        self.sleep = 100
        self.morale = 100
        self.hp = 10


if __name__ == "__main__":
    test()
