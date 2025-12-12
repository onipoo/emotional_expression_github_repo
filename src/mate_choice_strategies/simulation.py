import random
import matplotlib.pyplot as plt
import numpy as np
import itertools
import os

# --- シミュレーション基本設定 ---
INITIAL_POPULATION = 100
SIMULATION_ROUNDS = 200
MAX_LIFESPAN = 80
MIN_REPRODUCTION_AGE = 16
MAX_REPRODUCTION_AGE = 50
REPRODUCTION_COST = 20
RESOURCE_THRESHOLD_FOR_REPRODUCTION = 40 # 繁殖に必要な最低資源
GATHER_AMOUNT_BASE = 5
ENERGY_COST_PER_TURN = 1
MUTATION_RATE = 0.05
MUTATION_STRENGTH = 0.1
CANDIDATE_MALES_COUNT = 5 # メスが評価するオス候補の数

# --- ファイルパス設定 ---
LOG_FILE = "log_simulation.txt"
GRAPH_FILE = "simulation_history.png"

# --- エージェントIDカウンター ---
agent_id_counter = itertools.count()

class Agent:
    """遺伝的質と資源獲得能力を持つエージェント"""
    def __init__(self, sex, age=0, resource=20, gene_quality=None, gene_resourcefulness=None):
        self.id = next(agent_id_counter)
        self.sex = sex
        self.age = age
        self.resource = resource
        self.postpartum_cooldown = 0 # 産後の繁殖不可期間

        # 遺伝子: 遺伝的質 (生存ボーナスに影響)
        self.gene_quality = gene_quality if gene_quality is not None else random.uniform(0.0, 1.0)
        # 遺伝子: 資源獲得能力 (資源獲得量に影響)
        self.gene_resourcefulness = gene_resourcefulness if gene_resourcefulness is not None else random.uniform(0.0, 1.0)

    def gather(self):
        """資源を採集する。資源獲得能力が高いほど多く獲得する。"""
        if self.age > 10: # 子供時代は採集しない
            self.resource += GATHER_AMOUNT_BASE * (1 + self.gene_resourcefulness) # 能力に応じて獲得量増加

    def consume(self):
        """エネルギーを消費する。遺伝的質が高いほど消費が少ない（生存ボーナス）。"""
        cost = ENERGY_COST_PER_TURN * (1.0 - (self.gene_quality * 0.2)) # 最大20%のコスト削減
        self.resource -= cost

    def is_alive(self):
        """生存しているか"""
        return self.resource > 0 and self.age < MAX_LIFESPAN

    def is_reproducible(self):
        """繁殖可能か"""
        return (self.sex == 'female' and
                MIN_REPRODUCTION_AGE <= self.age <= MAX_REPRODUCTION_AGE and
                self.postpartum_cooldown == 0 and
                self.resource > RESOURCE_THRESHOLD_FOR_REPRODUCTION) or \
               (self.sex == 'male' and
                MIN_REPRODUCTION_AGE <= self.age <= MAX_REPRODUCTION_AGE and
                self.resource > REPRODUCTION_COST)


def run_single_scenario(scenario_name, log_file):
    """
    指定されたシナリオでシミュレーションを1回実行する。
    scenario_name: 'quality' または 'resourcefulness'
    """
    # エージェントの初期化
    agents = [Agent(sex=random.choice(['male', 'female']), age=random.randint(0, 50)) for _ in range(INITIAL_POPULATION)]

    # 履歴データ
    history = {
        "population": [],
        "avg_quality": [],
        "avg_resourcefulness": []
    }
    
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(f"--- Scenario: {scenario_name} ---\n")

    for r in range(SIMULATION_ROUNDS):
        # --- データ記録 ---
        if not agents:
            # 人口が0になったら残りのラウンドも0を記録
            for _ in range(SIMULATION_ROUNDS - r):
                history["population"].append(0)
                history["avg_quality"].append(0)
                history["avg_resourcefulness"].append(0)
            log_message = f"--- Round {r+1}: Population is 0. Ending scenario. ---\n"
            print(log_message.strip())
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(log_message)
            break

        history["population"].append(len(agents))
        history["avg_quality"].append(np.mean([a.gene_quality for a in agents]))
        history["avg_resourcefulness"].append(np.mean([a.gene_resourcefulness for a in agents]))

        log_message = (
            f"Round {r+1}/{SIMULATION_ROUNDS} | Pop: {len(agents)} | "
            f"Avg Quality: {history['avg_quality'][-1]:.3f} | "
            f"Avg Resourcefulness: {history['avg_resourcefulness'][-1]:.3f}\n"
        )
        if (r + 1) % 10 == 0: # 10ラウンドごとにログ表示
            print(log_message.strip())
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(log_message)

        # --- 1. 行動 (採集・消費) ---
        for agent in agents:
            agent.gather()
            agent.consume()

        # --- 2. 繁殖 ---
        newborns = []
        reproducible_females = [a for a in agents if a.is_reproducible() and a.sex == 'female']
        reproducible_males = [a for a in agents if a.is_reproducible() and a.sex == 'male']

        if reproducible_females and reproducible_males:
            for mother in reproducible_females:
                # オス候補をランダムに選出
                candidates = random.sample(reproducible_males, min(len(reproducible_males), CANDIDATE_MALES_COUNT))
                if not candidates: continue

                # --- シナリオに応じた配偶者選択 ---
                if scenario_name == 'quality':
                    father = max(candidates, key=lambda p: p.gene_quality)
                elif scenario_name == 'resourcefulness':
                    father = max(candidates, key=lambda p: p.gene_resourcefulness)
                else:
                    raise ValueError("Invalid scenario name")

                # コスト支払い
                mother.resource -= REPRODUCTION_COST
                father.resource -= REPRODUCTION_COST
                mother.postpartum_cooldown = 2

                # 遺伝子の継承と突然変異
                avg_quality = (mother.gene_quality + father.gene_quality) / 2
                child_quality = avg_quality + np.random.normal(0, MUTATION_STRENGTH) if random.random() < MUTATION_RATE else avg_quality
                child_quality = max(0.0, min(1.0, child_quality))
                
                avg_resource = (mother.gene_resourcefulness + father.gene_resourcefulness) / 2
                child_resource = avg_resource + np.random.normal(0, MUTATION_STRENGTH) if random.random() < MUTATION_RATE else avg_resource
                child_resource = max(0.0, min(1.0, child_resource))
                
                newborns.append(Agent(sex=random.choice(['male', 'female']),
                                      gene_quality=child_quality,
                                      gene_resourcefulness=child_resource))

        # --- 3. 老化と死亡 ---
        survivors = []
        for agent in agents:
            agent.age += 1
            if agent.sex == 'female':
                agent.postpartum_cooldown = max(0, agent.postpartum_cooldown - 1)
            
            if agent.is_alive():
                survivors.append(agent)
        
        # --- 4. 新世代の追加 ---
        agents = survivors + newborns

    return history


def plot_history(history_A, history_B, graph_file):
    """2つのシナリオの結果を比較プロットする"""
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(12, 18), sharex=True)

    # --- 1. 人口プロット ---
    ax1.plot(history_A["population"], 'b-', label='Scenario A: Select by Quality')
    ax1.plot(history_B["population"], 'r-', label='Scenario B: Select by Resourcefulness')
    ax1.set_ylabel('Population')
    ax1.legend()
    ax1.grid(True)
    ax1.set_title('Comparative Simulation of Mate Choice Strategies')

    # --- 2. 平均遺伝的質プロット ---
    ax2.plot(history_A["avg_quality"], 'b-', label='Scenario A (Select by Quality)')
    ax2.plot(history_B["avg_quality"], 'r-', label='Scenario B (Select by Resourcefulness)')
    ax2.set_ylabel('Average Genetic Quality')
    ax2.legend()
    ax2.grid(True)

    # --- 3. 平均資源獲得能力プロット ---
    ax3.plot(history_A["avg_resourcefulness"], 'b-', label='Scenario A (Select by Quality)')
    ax3.plot(history_B["avg_resourcefulness"], 'r-', label='Scenario B (Select by Resourcefulness)')
    ax3.set_xlabel('Rounds')
    ax3.set_ylabel('Average Resourcefulness')
    ax3.legend()
    ax3.grid(True)

    plt.tight_layout()
    plt.savefig(graph_file)

if __name__ == "__main__":
    # ログファイルのリセット
    if os.path.exists(LOG_FILE):
        os.remove(LOG_FILE)
    
    print("--- シナリオ A: 『遺伝的質』を基準に配偶者選択 ---")
    history_A = run_single_scenario('quality', LOG_FILE)
    print("シナリオ A 完了。")
    
    print("\n--- シナリオ B: 『資源獲得能力』を基準に配偶者選択 ---")
    history_B = run_single_scenario('resourcefulness', LOG_FILE)
    print("シナリオ B 完了。")

    print("\n両シナリオのシミュレーションが完了。結果をプロットします...")
    plot_history(history_A, history_B, GRAPH_FILE)
    print(f"グラフを {GRAPH_FILE} として保存しました。")
    print(f"詳細は {LOG_FILE} を確認してください。")
