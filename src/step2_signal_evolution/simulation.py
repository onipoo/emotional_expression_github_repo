import random
import matplotlib.pyplot as plt
import numpy as np
import itertools
import os

# --- シミュレーション基本設定 ---
INITIAL_POPULATION = 100
SIMULATION_ROUNDS = 300
MAX_LIFESPAN = 80
REPRODUCTION_COST = 20
INITIAL_RESOURCE = 20
RESOURCE_THRESHOLD_FOR_REPRODUCTION = 40 # 繁殖に必要な最低資源
ENERGY_COST_PER_TURN = 1
MUTATION_RATE = 0.01 # 突然変異率

# --- 世界設定 ---
WORLD_SIZE_X = 50
WORLD_SIZE_Y = 50
FOOD_SPAWN_RATE = 0.1
THREAT_SPAWN_RATE = 0.05
THREAT_DETECTION_RANGE = 5

# --- 恐怖反応遺伝子設定 ---
FEAR_RESPONSE_ENERGY_COST_MULTIPLIER = 1.1 # エネルギー消費 1.1倍
FEAR_RESPONSE_EVASION_BONUS = 0.3 # 回避率 +30%

# --- シグナル解読遺伝子設定 ---
SIGNAL_READING_RANGE = 5
SIGNAL_READING_EVASION_BONUS = 0.15 # 回避率 +15%

# --- ファイルパス設定 ---
script_dir = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(script_dir, "log_simulation_step2.txt")
GRAPH_FILE = os.path.join(script_dir, "simulation_history_step2.png")

# --- エージェントIDカウンター ---
agent_id_counter = itertools.count()

class Agent:
    """恐怖反応遺伝子とシグナル解読遺伝子を持つエージェント"""
    def __init__(self, x, y, resource=INITIAL_RESOURCE, age=0, 
                 has_fear_response=False, can_read_signal=False, parent_id=None):
        self.id = next(agent_id_counter)
        self.parent_id = parent_id
        self.x = x
        self.y = y
        self.age = age
        self.resource = resource
        self.is_in_fear_response = False # 恐怖反応状態か（直接検知）
        self.is_alerted = False # 警戒状態か（シグナル解読）

        # 遺伝子
        self.has_fear_response = has_fear_response
        self.can_read_signal = can_read_signal

    def move(self):
        """ワールド内をランダムに1マス移動する"""
        self.x = (self.x + random.randint(-1, 1)) % WORLD_SIZE_X
        self.y = (self.y + random.randint(-1, 1)) % WORLD_SIZE_Y

    def detect_threat(self, world):
        """周囲の脅威を直接検知する"""
        self.is_in_fear_response = False
        if self.has_fear_response:
            for threat in world.threats:
                if world.get_distance(self.x, self.y, threat.x, threat.y) <= THREAT_DETECTION_RANGE:
                    self.is_in_fear_response = True
                    return

    def read_signal(self, world):
        """他者の恐怖反応を読み取る"""
        self.is_alerted = False
        if self.can_read_signal:
            for agent in world.agents:
                if agent.id != self.id and agent.is_in_fear_response:
                    if world.get_distance(self.x, self.y, agent.x, agent.y) <= SIGNAL_READING_RANGE:
                        self.is_alerted = True
                        return

    def consume(self):
        """エネルギーを消費する"""
        cost = ENERGY_COST_PER_TURN
        if self.is_in_fear_response:
            cost *= FEAR_RESPONSE_ENERGY_COST_MULTIPLIER
        self.resource -= cost

    def gather(self, world):
        """現在地の食料を食べる"""
        if (self.x, self.y) in world.food:
            self.resource += world.food.pop((self.x, self.y))

    def is_alive(self):
        """生存しているか"""
        return self.resource > 0 and self.age < MAX_LIFESPAN

    def is_reproducible(self):
        """繁殖可能か (無性生殖)"""
        return self.resource > RESOURCE_THRESHOLD_FOR_REPRODUCTION

    def reproduce(self):
        """子供を1体生む (無性生殖)"""
        self.resource -= REPRODUCTION_COST
        
        child_has_fear = self.has_fear_response
        if random.random() < MUTATION_RATE:
            child_has_fear = not child_has_fear
        
        child_can_read = self.can_read_signal
        if random.random() < MUTATION_RATE:
            child_can_read = not child_can_read

        return Agent(x=self.x, y=self.y, 
                     has_fear_response=child_has_fear,
                     can_read_signal=child_can_read,
                     parent_id=self.id)

class Threat:
    """エージェントを捕食する脅威"""
    def __init__(self, x, y):
        self.x = x
        self.y = y

class World:
    """シミュレーションの環境"""
    def __init__(self):
        self.agents = []
        self.food = {} # (x, y) -> amount
        self.threats = []

    def spawn_resources(self):
        # 食料を生成
        for _ in range(int(WORLD_SIZE_X * WORLD_SIZE_Y * FOOD_SPAWN_RATE)):
            x, y = random.randint(0, WORLD_SIZE_X-1), random.randint(0, WORLD_SIZE_Y-1)
            self.food[(x, y)] = self.food.get((x, y), 0) + 10
        
        # 脅威を生成
        self.threats = []
        num_threats = int(len(self.agents) * THREAT_SPAWN_RATE)
        for _ in range(num_threats):
             x, y = random.randint(0, WORLD_SIZE_X-1), random.randint(0, WORLD_SIZE_Y-1)
             self.threats.append(Threat(x, y))

    def get_distance(self, x1, y1, x2, y2):
        """2点間の距離を計算（トーラスワールド）"""
        dx = abs(x1 - x2)
        dy = abs(y1 - y2)
        return np.sqrt(min(dx, WORLD_SIZE_X - dx)**2 + min(dy, WORLD_SIZE_Y - dy)**2)

def run_simulation(log_file):
    """シミュレーションを実行する"""
    
    world = World()
    for i in range(INITIAL_POPULATION):
        x, y = random.randint(0, WORLD_SIZE_X-1), random.randint(0, WORLD_SIZE_Y-1)
        # 99%が恐怖反応遺伝子を持つ
        has_fear = random.random() < 0.99
        # 5%がシグナル解読遺伝子を持つ
        can_read = random.random() < 0.05
        world.agents.append(Agent(x, y, has_fear_response=has_fear, can_read_signal=can_read))

    history = { "population": [], "fear_response_ratio": [], "signal_reader_ratio": [] }
    
    with open(log_file, "w", encoding="utf-8") as f:
        f.write("--- Simulation Step 2: Evolution of Signal Reading ---\n")

    for r in range(SIMULATION_ROUNDS):
        if not world.agents:
            log_message = f"--- Round {r+1}: Population is 0. Ending simulation. ---\n"
            print(log_message.strip())
            with open(log_file, "a", encoding="utf-8") as f: f.write(log_message)
            break
        
        # --- データ記録 ---
        pop = len(world.agents)
        fear_ratio = sum(1 for a in world.agents if a.has_fear_response) / pop
        reader_ratio = sum(1 for a in world.agents if a.can_read_signal) / pop
        history["population"].append(pop)
        history["fear_response_ratio"].append(fear_ratio)
        history["signal_reader_ratio"].append(reader_ratio)

        log_message = (f"Round {r+1}/{SIMULATION_ROUNDS} | Pop: {pop} | "
                       f"Fear Gene: {fear_ratio:.2%} | Signal Reader Gene: {reader_ratio:.2%}\n")
        if (r + 1) % 10 == 0: print(log_message.strip())
        with open(log_file, "a", encoding="utf-8") as f: f.write(log_message)

        # --- 1. 環境と行動 ---
        world.spawn_resources()
        newborns, survivors = [], []
        
        # 全エージェントが脅威を直接検知
        for agent in world.agents: agent.detect_threat(world)
        # 全エージェントがシグナルを解読
        for agent in world.agents: agent.read_signal(world)

        for agent in world.agents:
            agent.move()
            agent.gather(world)
            agent.consume()
            agent.age += 1

            # --- 生存判定 ---
            is_caught = False
            for threat in world.threats:
                if agent.x == threat.x and agent.y == threat.y:
                    evasion_chance = 0.0
                    if agent.is_in_fear_response: evasion_chance += FEAR_RESPONSE_EVASION_BONUS
                    if agent.is_alerted: evasion_chance += SIGNAL_READING_EVASION_BONUS
                    if random.random() > evasion_chance:
                        is_caught = True
                        break
            
            if is_caught: continue

            if agent.is_alive():
                survivors.append(agent)
                if agent.is_reproducible(): newborns.append(agent.reproduce())

        world.agents = survivors + newborns
    return history

def plot_history_step2(history, graph_file):
    """シミュレーション結果をプロットする"""
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 12), sharex=True)
    fig.suptitle('Simulation Step 2: Evolution of Signal Reading', fontsize=16)

    ax1.plot(history["population"], 'b-')
    ax1.set_ylabel('Population')
    ax1.grid(True)

    ax2.plot(history["fear_response_ratio"], 'g-', label='Fear Response Gene')
    ax2.plot(history["signal_reader_ratio"], 'r-', label='Signal Reader Gene')
    ax2.set_xlabel('Rounds')
    ax2.set_ylabel('Gene Ratio')
    ax2.yaxis.set_major_formatter(plt.FuncFormatter('{:.0%}'.format))
    ax2.set_ylim(0, 1)
    ax2.legend()
    ax2.grid(True)

    plt.tight_layout(rect=[0, 0.03, 1, 0.95])
    plt.savefig(graph_file)

if __name__ == "__main__":
    if os.path.exists(LOG_FILE): os.remove(LOG_FILE)
    
    print("--- シミュレーション ステップ2: 『シグナル解読』能力の進化 ---")
    history = run_simulation(LOG_FILE)
    print("シミュレーション完了。")

    print("\n結果をプロットします...")
    plot_history_step2(history, GRAPH_FILE)
    print(f"グラフを {GRAPH_FILE} として保存しました。")
    print(f"詳細は {LOG_FILE} を確認してください。")
