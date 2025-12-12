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
MOVEMENT_PROBABILITY = 0.5 # 各ターンでエージェントが移動する確率（コロニー内での移動は活発に）

# --- 世界設定 ---
WORLD_SIZE_X = 100 # ワールドを広げる
WORLD_SIZE_Y = 100
FOOD_SPAWN_RATE = 0.1 # 食料の発生率

# --- コロニーモデル設定 ---
NUM_COLONIES = 4 # ワールドに存在するコロニーの数
COLONY_RADIUS = 15 # 各コロニーの縄張りの半径
# 各コロニーのホームベース座標 (ワールドを4分割した中心付近に配置)
COLONY_HOME_BASES = [
    (WORLD_SIZE_X // 4, WORLD_SIZE_Y // 4),
    (WORLD_SIZE_X * 3 // 4, WORLD_SIZE_Y // 4),
    (WORLD_SIZE_X // 4, WORLD_SIZE_Y * 3 // 4),
    (WORLD_SIZE_X * 3 // 4, WORLD_SIZE_Y * 3 // 4),
]

# --- 恐怖反応遺伝子設定 (今回は利用しない) ---
FEAR_RESPONSE_ENERGY_COST_MULTIPLIER = 1.1 
FEAR_RESPONSE_EVASION_BONUS = 0.3

# --- シグナル解読遺伝子設定 (今回は利用しない) ---
SIGNAL_READING_RANGE = 5
SIGNAL_READING_EVASION_BONUS = 0.15

# --- ファイルパス設定 ---
script_dir = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(script_dir, "log_simulation.txt")
GRAPH_FILE = os.path.join(script_dir, "simulation_history.png")

# --- IDカウンター ---
agent_id_counter = itertools.count()
colony_id_counter = itertools.count()

class Colony:
    """コロニー（ねぐら）を表すクラス"""
    def __init__(self, home_x, home_y):
        self.id = next(colony_id_counter)
        self.home_x = home_x
        self.home_y = home_y
        self.radius = COLONY_RADIUS


class Agent:
    """コロニーに所属し、その中で活動するエージェント"""
    def __init__(self, x, y, colony_id, world, resource=INITIAL_RESOURCE, age=0, 
                 cooperation_propensity=None, parent_id=None):
        self.id = next(agent_id_counter)
        self.parent_id = parent_id
        self.colony_id = colony_id
        self.world = world
        self.x = x
        self.y = y
        self.age = age
        self.resource = resource
        self.is_in_fear_response = False # consumeメソッドで参照されるため残す
        
        # 遺伝子
        self.cooperation_propensity = random.random() if cooperation_propensity is None else cooperation_propensity
        
        self.memory = {} # 他のエージェントのIDをキーに、最後に協力的だったか(True/False)を記憶

    def update_memory(self, other_agent_id, was_helpful):
        self.memory[other_agent_id] = was_helpful

    def get_memory(self, other_agent_id):
        return self.memory.get(other_agent_id)

    def move(self):
        """所属コロニーの範囲内をランダムに移動する"""
        if random.random() < MOVEMENT_PROBABILITY:
            colony = self.world.colonies[self.colony_id]
            
            # コロニーの中心からの現在の距離を計算
            dist_from_home = np.sqrt((self.x - colony.home_x)**2 + (self.y - colony.home_y)**2)
            
            # コロニーの範囲外に出そうな場合は、中心に戻る方向に移動させる
            if dist_from_home > colony.radius:
                move_x = np.sign(colony.home_x - self.x)
                move_y = np.sign(colony.home_y - self.y)
            else: # 範囲内の場合はランダムに移動
                move_x = random.randint(-1, 1)
                move_y = random.randint(-1, 1)

            self.x = (self.x + move_x) % WORLD_SIZE_X
            self.y = (self.y + move_y) % WORLD_SIZE_Y

    def consume(self):
        """エネルギーを消費する"""
        cost = ENERGY_COST_PER_TURN
        # is_in_fear_response は常にFalseなので、実質的にこの分岐は機能しないが、
        # コードの安定性のために残す。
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
        
        # 協力性遺伝子の継承と突然変異
        child_coop_prop = self.cooperation_propensity
        if random.random() < MUTATION_RATE:
            mutation_value = random.gauss(0, 0.1) # 平均0, 標準偏差0.1の正規分布
            child_coop_prop += mutation_value
            child_coop_prop = max(0, min(1, child_coop_prop)) # 0-1の範囲にクランプ

        return Agent(x=self.x, y=self.y, 
                     colony_id=self.colony_id, # 親と同じコロニーに所属
                     world=self.world,
                     cooperation_propensity=child_coop_prop,
                     parent_id=self.id)

    def is_kin(self, other_agent):
        """相手が血縁者（親子、兄弟）かどうかを判定する"""
        if self.id == other_agent.id: return False
        if self.parent_id == other_agent.id or self.id == other_agent.parent_id: return True
        if self.parent_id is not None and self.parent_id == other_agent.parent_id: return True
        return False

class World:
    """シミュレーションの環境"""
    def __init__(self):
        self.agents = []
        self.colonies = []
        self.food = {} # (x, y) -> amount
        self.grid = {} # (x, y) -> list of agents

    def spawn_resources(self):
        # 食料を生成
        for _ in range(int(WORLD_SIZE_X * WORLD_SIZE_Y * FOOD_SPAWN_RATE * 2)): # ワールドが広がった分、食料も増やす
            x, y = random.randint(0, WORLD_SIZE_X-1), random.randint(0, WORLD_SIZE_Y-1)
            self.food[(x, y)] = self.food.get((x, y), 0) + 10



def run_simulation(log_file):
    """コロニーモデルでシミュレーションを実行する"""
    
    world = World()
    
    # コロニーを生成
    for home_base in COLONY_HOME_BASES:
        world.colonies.append(Colony(home_x=home_base[0], home_y=home_base[1]))

    # 初期個体を各コロニーに生成
    for i in range(INITIAL_POPULATION):
        colony_id = i % NUM_COLONIES
        colony = world.colonies[colony_id]
        x = colony.home_x + random.randint(-colony.radius, colony.radius)
        y = colony.home_y + random.randint(-colony.radius, colony.radius)
        x = max(0, min(WORLD_SIZE_X - 1, x))
        y = max(0, min(WORLD_SIZE_Y - 1, y))
        
        world.agents.append(Agent(x, y, colony_id, world))

    history = { "population": [], "avg_cooperation_propensity": [] }
    
    with open(log_file, "w", encoding="utf-8") as f:
        f.write("--- Simulation: Evolution of Structured Reciprocity ---\n")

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
        
        random.shuffle(world.agents)
        for agent in world.agents:
            agent.move()
            agent.gather(world)
            agent.consume()
            agent.age += 1

        # --- 協力行動 (互恵的利他主義ロジック) ---
        random.shuffle(world.agents)
        for helper in world.agents:
            if helper.resource <= SHARE_AMOUNT: continue

            # Gridを利用した効率的な近傍探索
            for dx in [-1, 0, 1]:
                for dy in [-1, 0, 1]:
                    if dx == 0 and dy == 0: continue
                    
                    neighbor_x = (helper.x + dx)
                    neighbor_y = (helper.y + dy)
                    
                    if (neighbor_x, neighbor_y) in world.grid:
                        for target in world.grid[(neighbor_x, neighbor_y)]:
                            if helper.id == target.id: continue

                            if target.resource < HELP_NEEDED_THRESHOLD:
                                did_cooperate = False
                                coop_chance = 0.0
                                
                                # 血縁者かどうか、および同じコロニーにいるか
                                is_kin = helper.is_kin(target)
                                in_same_colony = helper.colony_id == target.colony_id

                                # 同じコロニーのメンバー、または血縁者でなければ協力しない
                                if not in_same_colony and not is_kin:
                                    continue

                                if is_kin:
                                    coop_chance = KIN_COOP_PROBABILITY
                                else: # 同じコロニーの非血縁者
                                    memory = helper.get_memory(target.id)
                                    if memory is None:
                                        coop_chance = helper.cooperation_propensity
                                    elif memory is True:
                                        coop_chance = 1.0
                                    else: # memory is False
                                        coop_chance = 0.0
                                
                                if random.random() < coop_chance:
                                    helper.share_resource(target)
                                    did_cooperate = True
                                
                                target.update_memory(helper.id, did_cooperate)
                                # helper側の記憶も更新（Tit-for-Tatでは不要だが、将来的な拡張のため）
                                helper.update_memory(target.id, did_cooperate)
                                
                                if did_cooperate:
                                    # 1ターンに1回協力したら次のエージェントへ
                                    goto_next_helper = True
                                    break
                        if 'goto_next_helper' in locals() and goto_next_helper: break
                if 'goto_next_helper' in locals() and goto_next_helper: break

        newborns, survivors = [], []
        for agent in world.agents:
            if agent.is_alive():
                survivors.append(agent)
                if agent.is_reproducible(): newborns.append(agent.reproduce())

        world.agents = survivors + newborns
    return history

def plot_history(history, graph_file):
    """シミュレーション結果をプロットする"""
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 12), sharex=True)
    fig.suptitle('Simulation: Evolution of Structured Reciprocity', fontsize=16)

    ax1.plot(history["population"], 'b-')
    ax1.set_ylabel('Population')
    ax1.grid(True)
    ax1.set_title("Population over time")

    ax2.plot(history["avg_cooperation_propensity"], 'g-', label='Avg Cooperation Propensity')
    ax2.set_xlabel('Rounds')
    ax2.set_ylabel('Cooperation Propensity')
    ax2.set_ylim(0, 1)
    ax2.legend()
    ax2.grid(True)
    ax2.set_title("Evolution of Cooperation")

    plt.tight_layout(rect=[0, 0.03, 1, 0.95])
    plt.savefig(graph_file)

if __name__ == "__main__":
    LOG_FILE = os.path.join(script_dir, "log_simulation.txt")
    GRAPH_FILE = os.path.join(script_dir, "simulation_history.png")
    
    if os.path.exists(LOG_FILE): os.remove(LOG_FILE)
    
    print("--- シミュレーション: 『構造化された互恵主義』モデル ---")
    history = run_simulation(LOG_FILE)
    print("シミュレーション完了。")

    print("\n結果をプロットします...")
    plot_history(history, GRAPH_FILE)
    print(f"グラフを {GRAPH_FILE} として保存しました。")
    print(f"詳細は {LOG_FILE} を確認してください。")
