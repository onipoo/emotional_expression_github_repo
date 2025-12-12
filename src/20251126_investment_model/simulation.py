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
INITIAL_RESOURCE = 20 # 今回は初期リソースを変更して試行するので、ここでは20のまま
RESOURCE_THRESHOLD_FOR_REPRODUCTION = 40 # 繁殖に必要な最低資源
ENERGY_COST_PER_TURN = 1
MUTATION_RATE = 0.01 # 突然変異率
HELP_NEEDED_THRESHOLD = 10 # この資源量を下回ると助けが必要と判断
SHARE_AMOUNT = 10 # 協力時に分け与える資源量
KIN_COOP_PROBABILITY = 0.9 # 血縁者を助ける確率
MOVEMENT_PROBABILITY = 0.5 # 各ターンでエージェントが移動する確率（コロニー内での移動は活発に）

# --- 投資と利益分配モデル設定 ---
INVESTMENT_RETURN_RATE = 3.0 # 投資された資源が生み出すリターンの倍率
PROFIT_SHARE_RATE = 0.5    # 利益のうち、投資家に還元される割合


# --- 世界設定 ---
WORLD_SIZE_X = 100 # ワールドを広げる
WORLD_SIZE_Y = 100
FOOD_SPAWN_RATE = 0.1 # 食料の発生率

# --- コロニーモデル設定 ---
NUM_COLONIES = 4 # ワールドに存在するコロニーの数
COLONY_RADIUS = 15 # 各コロニーの縄張りの半径
REPUTATION_WEIGHT = 0.5 # 評判が協力確率に与える影響の重み (0~1)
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
    """コロニー（ねぐら）を表すクラス。評判システムも管理する。"""
    def __init__(self, home_x, home_y):
        self.id = next(colony_id_counter)
        self.home_x = home_x
        self.home_y = home_y
        self.radius = COLONY_RADIUS
        self.reputations = {} # {agent_id: score}

    def update_reputation(self, agent_id, change):
        """指定されたエージェントの評判スコアを更新する"""
        if agent_id in self.reputations:
            self.reputations[agent_id] += change

    def get_reputation_score(self, agent_id):
        """評判スコアを取得する（正規化済み）"""
        raw_score = self.reputations.get(agent_id, 0)
        # tanh関数でスコアを-1から1の範囲に変換し、さらに0から1の範囲に正規化
        normalized_score = (np.tanh(raw_score / 10.0) + 1) / 2.0
        return normalized_score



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
        
        # 個人の記憶
        self.memory = {} # {other_agent_id: was_helpful(True/False)}
        
        # コロニーの評判システムに自身を登録
        self.world.colonies[self.colony_id].reputations[self.id] = 0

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
    """評判システムを導入したコロニーモデルでシミュレーションを実行する"""
    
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

    history = { "population": [], "avg_cooperation_propensity": [], "avg_reputation": [] }
    
    with open(log_file, "w", encoding="utf-8") as f:
        f.write("--- Simulation: Evolution of Cooperation with Reputation ---\n")

    for r in range(SIMULATION_ROUNDS):
        if not world.agents:
            log_message = f"--- Round {r+1}: Population is 0. Ending simulation. ---\n"
            print(log_message.strip())
            with open(log_file, "a", encoding="utf-8") as f: f.write(log_message)
            break
        
        pop = len(world.agents)
        avg_coop = np.mean([a.cooperation_propensity for a in world.agents]) if pop > 0 else 0
        
        all_reputations = [score for col in world.colonies for score in col.reputations.values()]
        avg_rep = np.mean(all_reputations) if all_reputations else 0
        
        history["population"].append(pop)
        history["avg_cooperation_propensity"].append(avg_coop)
        history["avg_reputation"].append(avg_rep)

        log_message = (f"Round {r+1}/{SIMULATION_ROUNDS} | Pop: {pop} | "
                       f"Avg Coop: {avg_coop:.3f} | Avg Rep: {avg_rep:.3f}\n")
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

        # --- 協力行動 (評判システムを導入) ---
        random.shuffle(world.agents)
        for helper in world.agents:
            if helper.resource <= SHARE_AMOUNT: continue

            # Gridを利用した効率的な近傍探索
            goto_next_helper = False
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
                                
                                is_kin = helper.is_kin(target)
                                
                                if is_kin:
                                    coop_chance = KIN_COOP_PROBABILITY
                                else: # 非血縁者の場合
                                    memory = helper.get_memory(target.id)
                                    if memory is None: # 直接の記憶がない場合 -> 評判を参考にする
                                        target_colony = world.colonies[target.colony_id]
                                        target_reputation = target_colony.get_reputation_score(target.id)
                                        
                                        # 協力確率 = (本人の協力性 * (1-重み)) + (相手の評判 * 重み)
                                        coop_chance = (helper.cooperation_propensity * (1 - REPUTATION_WEIGHT)) + \
                                                      (target_reputation * REPUTATION_WEIGHT)
                                    elif memory is True:
                                        coop_chance = 1.0 # 恩返し
                                    else: # memory is False
                                        coop_chance = 0.0 # 懲罰
                                
                                if random.random() < coop_chance:
                                    # --- 投資と利益分配モデル ---
                                    investment_amount = SHARE_AMOUNT
                                    
                                    # ヘルパーが投資を実行
                                    helper.resource -= investment_amount
                                    
                                    # ターゲットが投資を受け、利益を生み出す
                                    generated_resource = investment_amount * INVESTMENT_RETURN_RATE
                                    
                                    # 利益と返済額を計算
                                    profit = generated_resource - investment_amount
                                    payback_to_helper = investment_amount + (profit * PROFIT_SHARE_RATE)
                                    
                                    # ターゲットは利益を得て、返済する
                                    target.resource += generated_resource
                                    target.resource -= payback_to_helper
                                    
                                    # ヘルパーは投資リターンを得る
                                    helper.resource += payback_to_helper
                                    
                                    did_cooperate = True
                                
                                # --- 評判と記憶の更新 ---
                                helper_colony = world.colonies[helper.colony_id]
                                if did_cooperate:
                                    # 助けたら、助けた側の評判が上がる
                                    helper_colony.update_reputation(helper.id, 1)

                                # 個人の記憶も更新
                                target.update_memory(helper.id, did_cooperate)
                                helper.update_memory(target.id, did_cooperate)
                                
                                if did_cooperate:
                                    goto_next_helper = True
                                    break
                        if goto_next_helper: break
                if goto_next_helper: break

        # --- 世代交代 ---
        survivors = []
        dead_agent_ids = []
        for agent in world.agents:
            if agent.is_alive():
                survivors.append(agent)
            else:
                dead_agent_ids.append((agent.id, agent.colony_id))

        # 死んだエージェントを評判辞書から削除
        for agent_id, colony_id in dead_agent_ids:
            colony = world.colonies[colony_id]
            if agent_id in colony.reputations:
                del colony.reputations[agent_id]
        
        newborns = []
        for agent in survivors:
            if agent.is_reproducible(): 
                newborns.append(agent.reproduce())

        world.agents = survivors + newborns
    return history

def plot_history(history, graph_file):
    """シミュレーション結果をプロットする"""
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(12, 15), sharex=True)
    fig.suptitle('Simulation: Evolution of Cooperation with Investment and Return', fontsize=16)

    # 人口推移
    ax1.plot(history["population"], 'b-')
    ax1.set_ylabel('Population')
    ax1.grid(True)
    ax1.set_title("Population over time")

    # 協力性遺伝子の推移
    ax2.plot(history["avg_cooperation_propensity"], 'g-', label='Avg Cooperation Propensity')
    ax2.set_ylabel('Cooperation Propensity')
    ax2.set_ylim(0, 1)
    ax2.legend()
    ax2.grid(True)
    ax2.set_title("Evolution of Innate Cooperation")
    
    # 平均評判スコアの推移
    ax3.plot(history["avg_reputation"], 'r-', label='Avg Reputation Score')
    ax3.set_xlabel('Rounds')
    ax3.set_ylabel('Reputation Score')
    ax3.grid(True)
    ax3.set_title("Evolution of Reputation")
    ax3.legend()

    plt.tight_layout(rect=[0, 0.03, 1, 0.95])
    plt.savefig(graph_file)

if __name__ == "__main__":
    LOG_FILE = os.path.join(script_dir, "log_simulation.txt")
    GRAPH_FILE = os.path.join(script_dir, "simulation_history.png")
    
    if os.path.exists(LOG_FILE): os.remove(LOG_FILE)
    
    print("--- シミュレーション: 『投資と利益分配』モデル ---")
    history = run_simulation(LOG_FILE)
    print("シミュレーション完了。")

    print("\n結果をプロットします...")
    plot_history(history, GRAPH_FILE)
    print(f"グラフを {GRAPH_FILE} として保存しました。")
    print(f"詳細は {LOG_FILE} を確認してください。")
