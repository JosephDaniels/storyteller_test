#!/usr/bin/env python3
import sys
import random
from dataclasses import dataclass, field
from typing import List, Dict, Optional

# ---------- Core Domain ----------

@dataclass
class Log:
    entries: List[str] = field(default_factory=list)
    file_path: Optional[str] = None

    def write(self, line: str):
        self.entries.append(line)
        if self.file_path:
            with open(self.file_path, "a", encoding="utf-8") as f:
                f.write(line + "\n")

    def show(self, n: int = 50) -> str:
        start = max(0, len(self.entries) - n)
        return "\n".join(self.entries[start:])

@dataclass
class Creature:
    name: str
    hunger: int = 50     # 0 = full, 100 = starving
    thirst: int = 50     # 0 = quenched, 100 = parched
    sleep: int = 50      # 0 = rested, 100 = exhausted
    morale: int = 70
    hp: int = 10

    def clamp(self):
        self.hunger = max(0, min(100, self.hunger))
        self.thirst = max(0, min(100, self.thirst))
        self.sleep  = max(0, min(100, self.sleep))
        self.morale = max(0, min(100, self.morale))
        self.hp     = max(0, self.hp)

class Player(Creature):
    pass

# ---------- Events & Effects ----------

class Event:
    """Simple event with string-based effects.
    Effects use the format 'stat:+/-N' or 'msg:Some text'.
    Valid stats: hunger, thirst, sleep, morale, hp
    """
    def __init__(self, name: str, description: str = "", effects: Optional[List[str]] = None):
        self.name = name
        self.description = description
        self.effects = effects or []

    def do_all_effects(self, player: Player, sim: 'Sim'):
        lines = []
        if self.description:
            lines.append(self.description)
        for eff in self.effects:
            res = self.parse_effect(eff, player, sim)
            if res:
                lines.append(res)
        return " ".join(lines).strip()

    def parse_effect(self, effect: str, player: Player, sim: 'Sim') -> Optional[str]:
        # Examples:
        #   hunger:-15
        #   thirst:+10
        #   msg:You find a comfy couch.
        if ":" not in effect:
            return None
        key, val = effect.split(":", 1)
        key = key.strip().lower()
        val = val.strip()

        if key == "msg":
            return val

        stat_targets = {
            "hunger": "hunger",
            "thirst": "thirst",
            "sleep":  "sleep",
            "morale": "morale",
            "hp":     "hp",
        }
        if key in stat_targets:
            try:
                delta = int(val)
            except ValueError:
                if val.startswith(("+", "-")) and val[1:].isdigit():
                    delta = int(val)
                else:
                    return None
            old = getattr(player, key)
            setattr(player, key, old + delta)
            player.clamp()
            return f"{key} {old}→{getattr(player, key)}"
        return None

# ---------- Simulation ----------

class Sim:
    def __init__(self, player_name: str = "Alex", seed: Optional[int] = None, log_file: Optional[str] = None):
        self.rng = random.Random(seed)
        self.minute = 8 * 60 + self.rng.randint(0, 60)  # start ~08:00-09:00
        self.player = Player(player_name)
        self.log = Log(file_path=log_file)
        self.running = True
        self.log.write(f"Welcome, {self.player.name}. A new cozy day begins. (seed={seed})")

    def clock(self) -> str:
        h = (self.minute // 60) % 24
        m = self.minute % 60
        return f"{h:02d}:{m:02d}"

    def tick_needs(self, minutes: int = 5):
        self.player.hunger = min(100, self.player.hunger + int(0.6 * minutes / 5))
        self.player.thirst = min(100, self.player.thirst + int(0.8 * minutes / 5))
        self.player.sleep  = min(100, self.player.sleep  + int(0.4 * minutes / 5))
        self.player.morale = max(0,   self.player.morale - int(0.1 * minutes / 5))
        self.player.clamp()

    def narrate(self, text: str):
        line = f"[{self.clock()}] {text}"
        self.log.write(line)

    # ---------- Player Actions ----------

    def do_eat(self):
        if self.player.hunger <= 5:
            self.narrate("You're already full, but you nibble anyway.")
        ev = Event("eat", "You fix a simple snack.", ["hunger:-25", "thirst:+5", "msg:Crunch."])
        msg = ev.do_all_effects(self.player, self)
        self.minute += 10
        self.narrate(f"(EAT) {msg}")

    def do_drink(self):
        ev = Event("drink", "You pour a glass of water.", ["thirst:-35", "sleep:-2"])
        msg = ev.do_all_effects(self.player, self)
        self.minute += 5
        self.narrate(f"(DRINK) {msg}")

    def do_sleep(self, minutes: int = 60):
        desc = "You curl up on the couch." if self.rng.random() < 0.5 else "You tuck into bed."
        ev = Event("sleep", desc, [f"sleep:-{minutes//3}", "hunger:+5", "thirst:+5", "morale:+2"])
        msg = ev.do_all_effects(self.player, self)
        self.minute += minutes
        self.narrate(f"(SLEEP {minutes}m) {msg}")

    def do_wait(self, minutes: int = 5):
        self.minute += minutes
        self.tick_needs(minutes)
        if self.rng.random() < 0.25:
            ambient = self.rng.choice([
                "The kettle whistles.",
                "Rain dots the window.",
                "A neighbor laughs in the hallway.",
                "A bus rumbles past.",
                "A cat meows somewhere." ])
            self.narrate(f"(WAIT {minutes}m) {ambient}")
        else:
            self.narrate(f"(WAIT {minutes}m) Time drifts pleasantly.")

    def do_status(self):
        p = self.player
        self.narrate(f"(STATUS) hunger={p.hunger} thirst={p.thirst} sleep={p.sleep} morale={p.morale} hp={p.hp}")

    def do_help(self):
        help_text = (
            "Commands:\n"
            "  eat                - have a snack (-hunger, slightly +thirst)\n"
            "  drink              - drink water (-thirst)\n"
            "  sleep [minutes]    - rest for N minutes (default 60)\n"
            "  wait [minutes]     - pass time (default 5)\n"
            "  status             - show current stats\n"
            "  log [n]            - show last n log lines (default 50)\n"
            "  help               - show this help\n"
            "  quit               - exit the sim\n"
        )
        for line in help_text.strip().splitlines():
            self.log.write(line)

    def step(self, raw: str):
        parts = raw.strip().split()
        if not parts:
            return
        cmd = parts[0].lower()
        arg = parts[1:]
        self.tick_needs(5)
        if cmd == "eat":
            self.do_eat()
        elif cmd == "drink":
            self.do_drink()
        elif cmd == "sleep":
            minutes = int(arg[0]) if arg and arg[0].isdigit() else 60
            self.do_sleep(minutes)
        elif cmd == "wait":
            minutes = int(arg[0]) if arg and arg[0].isdigit() else 5
            self.do_wait(minutes)
        elif cmd == "status":
            self.do_status()
        elif cmd == "help":
            self.do_help()
        elif cmd == "log":
            n = int(arg[0]) if arg and arg[0].isdigit() else 50
            print(self.log.show(n))
        elif cmd in ("quit", "exit"):
            self.narrate("You close your eyes and the day fades out.")
            self.running = False
        else:
            self.narrate(f"(?) Unrecognized command: {cmd}. Type 'help'.")

def main(argv: List[str]):
    seed = None
    log_file = None
    name = "Alex"
    it = iter(argv[1:])
    for tok in it:
        if tok == "--seed":
            try:
                seed = int(next(it))
            except StopIteration:
                pass
        elif tok == "--logfile":
            try:
                log_file = next(it)
            except StopIteration:
                pass
        elif tok == "--name":
            try:
                name = next(it)
            except StopIteration:
                pass

    sim = Sim(player_name=name, seed=seed, log_file=log_file)
    print("Text Cozy Sim. Type 'help' for commands.\n")
    while sim.running:
        try:
            raw = input("> ")
        except (EOFError, KeyboardInterrupt):
            print()
            sim.narrate("You close your eyes and the day fades out.")
            break
        sim.step(raw)

if __name__ == "__main__":
    main(sys.argv)
