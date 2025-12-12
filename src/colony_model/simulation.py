import random
import matplotlib.pyplot as plt
import numpy as np
import itertools
import os

# --- シミュレーション基本設定 ---
INITIAL_POPULATION = 100
SIMULATION_ROUNDS = 1000
MAX_LIFESPAN = 80
REPRODUCTION_COST = 20
INITIAL_RESOURCE = 20
RESOURCE_THRESHOLD_FOR_REPRODUCTION = 40 # 繁殖に必要な最低資源
ENERGY_COST_PER_TURN = 1
MUTATION_RATE = 0.01 # 突然変異率
HELP_NEEDED_THRESHOLD = 10 # この資源量を下回ると助けが必要と判断
SHARE_AMOUNT = 10 # 協力時に分け与える資源量
KIN_COOP_PROBABILITY = 0.9 # 血縁者を助ける確率
MOVEMENT_PROBABILITY = 0.2 # 各ターンでエージェントが移動する確率

# --- コロニーモデル設定 ---
NUM_COLONIES = 4 # ワールドに存在するコロニーの数
# 各コロニーのホームベース座標 (ワールドを4分割した中心付近に配置)
COLONY_HOME_BASES = [
    (WORLD_SIZE_X // 4, WORLD_SIZE_Y // 4),
    (WORLD_SIZE_X * 3 // 4, WORLD_SIZE_Y // 4),
    (WORLD_SIZE_X // 4, WORLD_SIZE_Y * 3 // 4),
    (WORLD_SIZE_X * 3 // 4, WORLD_SIZE_Y * 3 // 4),
]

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
                 has_fear_response=False, can_read_signal=False, 
                 cooperation_propensity=None, parent_id=None):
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
        if cooperation_propensity is None:
            self.cooperation_propensity = random.random()
        else:
            self.cooperation_propensity = cooperation_propensity
        
        self.memory = {} # 他のエージェントのIDをキーに、最後に協力的だったか(True/False)を記憶

    def update_memory(self, other_agent_id, was_helpful):
        """指定されたエージェントとの過去のやり取りを記憶する"""
        self.memory[other_agent_id] = was_helpful

    def get_memory(self, other_agent_id):
        """指定されたエージェントとの過去の記憶を参照する (デフォルトはNone)"""
        return self.memory.get(other_agent_id)


    def move(self):
        """ワールド内をランダムに1マス移動する（移動確率に基づく）"""
        if random.random() < MOVEMENT_PROBABILITY:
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

    def share_resource(self, target_agent):
        """対象のエージェントに資源を分け与える"""
        self.resource -= SHARE_AMOUNT
        target_agent.resource += SHARE_AMOUNT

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
        
        # 恐怖反応遺伝子の継承と突然変異 (このシミュレーションでは利用しない)
        child_has_fear = self.has_fear_response
        # if random.random() < MUTATION_RATE:
        #     child_has_fear = not child_has_fear
        
        # シグナル解読遺伝子の継承と突然変異 (このシミュレーションでは利用しない)
        child_can_read = self.can_read_signal
        # if random.random() < MUTATION_RATE:
        #     child_can_read = not child_can_read

        # 協力性遺伝子の継承と突然変異
        child_coop_prop = self.cooperation_propensity
        if random.random() < MUTATION_RATE:
            mutation_value = random.gauss(0, 0.1) # 平均0, 標準偏差0.1の正規分布
            child_coop_prop += mutation_value
            child_coop_prop = max(0, min(1, child_coop_prop)) # 0-1の範囲にクランプ

        return Agent(x=self.x, y=self.y, 
                     has_fear_response=child_has_fear,
                     can_read_signal=child_can_read,
                     cooperation_propensity=child_coop_prop,
                     parent_id=self.id)

    def is_kin(self, other_agent):
        """相手が血縁者（親子、兄弟）かどうかを判定する"""
        if self.id == other_agent.id:
            return False
        # 親子関係
        if self.parent_id == other_agent.id or self.id == other_agent.parent_id:
            return True
        # 兄弟関係
        if self.parent_id is not None and self.parent_id == other_agent.parent_id:
            return True
        return False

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
        self.grid = {} # (x, y) -> list of agents

    def spawn_resources(self):
        # 食料を生成
        for _ in range(int(WORLD_SIZE_X * WORLD_SIZE_Y * FOOD_SPAWN_RATE)):
            x, y = random.randint(0, WORLD_SIZE_X-1), random.randint(0, WORLD_SIZE_Y-1)
            self.food[(x, y)] = self.food.get((x, y), 0) + 10
        
        # 脅威を生成 (このシミュレーションでは使わないが、将来のため残す)
        self.threats = []
        # num_threats = int(len(self.agents) * THREAT_SPAWN_RATE)
        # for _ in range(num_threats):
        #      x, y = random.randint(0, WORLD_SIZE_X-1), random.randint(0, WORLD_SIZE_Y-1)
        #      self.threats.append(Threat(x, y))

class World:
    """シミュレーションの環境"""
    def __init__(self):
        self.agents = []
        self.food = {} # (x, y) -> amount
        self.threats = []
        self.grid = {} # (x, y) -> list of agents

    def spawn_resources(self):
        # 食料を生成
        for _ in range(int(WORLD_SIZE_X * WORLD_SIZE_Y * FOOD_SPAWN_RATE)):
            x, y = random.randint(0, WORLD_SIZE_X-1), random.randint(0, WORLD_SIZE_Y-1)
            self.food[(x, y)] = self.food.get((x, y), 0) + 10
        
        # 脅威を生成 (このシミュレーションでは使わないが、将来のため残す)
        self.threats = []
        # num_threats = int(len(self.agents) * THREAT_SPAWN_RATE)
        # for _ in range(num_threats):
        #      x, y = random.randint(0, WORLD_SIZE_X-1), random.randint(0, WORLD_SIZE_Y-1)
        #      self.threats.append(Threat(x, y))

def run_simulation(log_file):
    """シミュレーションを実行する"""
    
    world = World()
    # 初期個体生成
    for i in range(INITIAL_POPULATION):
        x, y = random.randint(0, WORLD_SIZE_X-1), random.randint(0, WORLD_SIZE_Y-1)
        world.agents.append(Agent(x, y))

    history = { "population": [], "avg_cooperation_propensity": [] }
    
    with open(log_file, "w", encoding="utf-8") as f:
        f.write("--- Simulation Step 6-B: Evolution of Reciprocal Altruism ---\n")

    for r in range(SIMULATION_ROUNDS):
        if not world.agents:
            log_message = f"--- Round {r+1}: Population is 0. Ending simulation. ---\n"
            print(log_message.strip())
            with open(log_file, "a", encoding="utf-8") as f: f.write(log_message)
            break
        
        pop = len(world.agents)
        avg_coop = np.mean([a.cooperation_propensity for a in world.agents]) if pop > 0 else 0
        history["population"].append(pop)
        history["avg_cooperation_propensity"].append(avg_coop)

        log_message = (f"Round {r+1}/{SIMULATION_ROUNDS} | Pop: {pop} | "
                       f"Avg Cooperation Propensity: {avg_coop:.3f}\n")
        if (r + 1) % 10 == 0: print(log_message.strip())
        with open(log_file, "a", encoding="utf-8") as f: f.write(log_message)

        world.grid.clear()
        for agent in world.agents:
            pos = (agent.x, agent.y)
            if pos not in world.grid: world.grid[pos] = []
            world.grid[pos].append(agent)

        world.spawn_resources()
        
        for agent in world.agents:
            agent.move()
            agent.gather(world)
            agent.consume()
            agent.age += 1

        # --- 協力行動 (互恵的利他主義ロジック) ---
        for helper in world.agents:
            if helper.resource <= SHARE_AMOUNT: continue

            helped_in_this_turn = False
            for dx in [-1, 0, 1]:
                if helped_in_this_turn: break
                for dy in [-1, 0, 1]:
                    if dx == 0 and dy == 0: continue
                    
                    neighbor_x = (helper.x + dx) % WORLD_SIZE_X
                    neighbor_y = (helper.y + dy) % WORLD_SIZE_Y
                    
                    if (neighbor_x, neighbor_y) in world.grid:
                        for target in world.grid[(neighbor_x, neighbor_y)]:
                            if helper.id == target.id: continue # 自分自身は助けない

                            if target.resource < HELP_NEEDED_THRESHOLD:
                                did_helper_cooperate_this_time = False
                                coop_chance = 0.0
                                
                                if helper.is_kin(target):
                                    coop_chance = KIN_COOP_PROBABILITY # 血縁者には高い確率で協力
                                else: # 非血縁者の場合、記憶に基づいて行動
                                    target_helped_helper_last_time = helper.get_memory(target.id) # targetが過去にhelperを助けたか

                                    if target_helped_helper_last_time is None: # 初めての遭遇、または記憶がない
                                        coop_chance = helper.cooperation_propensity # 基本的な協力傾向で判断
                                    elif target_helped_helper_last_time == True: # 相手は以前自分を助けてくれた
                                        coop_chance = 1.0 # 恩返しとして必ず助ける
                                    else: # target_helped_helper_last_time == False (相手は以前自分を助けてくれなかった)
                                        coop_chance = 0.0 # 懲罰として助けない
                                
                                if random.random() < coop_chance:
                                    helper.share_resource(target)
                                    did_helper_cooperate_this_time = True
                                
                                # 記憶の更新（両者の記憶を更新）
                                # targetはhelperがどう行動したかを記憶
                                target.update_memory(helper.id, did_helper_cooperate_this_time) 
                                # helperはtargetにどう行動したかを記憶（今回のTit-for-Tatでは不要だが、汎用のため残す）
                                helper.update_memory(target.id, did_helper_cooperate_this_time)


                                if did_helper_cooperate_this_time:
                                    helped_in_this_turn = True
                                    break
                        if helped_in_this_turn: break

        newborns, survivors = [], []
        for agent in world.agents:
            if agent.is_alive():
                survivors.append(agent)
                if agent.is_reproducible(): newborns.append(agent.reproduce())

        world.agents = survivors + newborns
    return history

def plot_history_step6a(history, graph_file):
    """シミュレーション結果をプロットする"""
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 12), sharex=True)
    fig.suptitle('Simulation Step 6-B: Evolution of Reciprocal Altruism', fontsize=16) # タイトル変更

    ax1.plot(history["population"], 'b-')
    ax1.set_ylabel('Population')
    ax1.grid(True)

    ax2.plot(history["avg_cooperation_propensity"], 'g-', label='Avg Cooperation Propensity') # ラベル変更
    ax2.set_xlabel('Rounds')
    ax2.set_ylabel('Cooperation Propensity')
    ax2.set_ylim(0, 1)
    ax2.legend()
    ax2.grid(True)

    plt.tight_layout(rect=[0, 0.03, 1, 0.95])
    plt.savefig(graph_file)

if __name__ == "__main__":
    # ファイル名とタイトルをステップ6-B用に変更
    LOG_FILE = os.path.join(script_dir, "log_reciprocal_altruism.txt")
    GRAPH_FILE = os.path.join(script_dir, "reciprocal_altruism_history.png")
    
    if os.path.exists(LOG_FILE): os.remove(LOG_FILE)
    
    print("--- シミュレーション ステップ6-B: 『互恵的利他主義』モデル ---")
    history = run_simulation(LOG_FILE)
    print("シミュレーション完了。")

    print("\n結果をプロットします...")
    plot_history_step6a(history, GRAPH_FILE)
    print(f"グラフを {GRAPH_FILE} として保存しました。")
    print(f"詳細は {LOG_FILE} を確認してください。")
