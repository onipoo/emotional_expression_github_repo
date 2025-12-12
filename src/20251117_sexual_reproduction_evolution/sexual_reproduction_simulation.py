import random
import matplotlib.pyplot as plt
import numpy as np
from collections import Counter

# --- 基本設定 ---
INITIAL_POPULATION = 100
SIMULATION_ROUNDS = 300
MAX_LIFESPAN = 80
REPRODUCTION_COST = 20
ASEXUAL_REPRODUCTION_COST = 60 # 無性生殖のコストを別途設定
RESOURCE_THRESHOLD = 50
GATHER_AMOUNT = 4
ENERGY_COST_PER_TURN = 2
MUTATION_RATE = 0.05
GENETIC_SIGNATURE_RANGE = 500 # 遺伝的サインの多様性の範囲

# --- 繁殖様式関連 ---
# REPRODUCTION_MODE: 0 = Asexual, 1 = Sexual
INITIAL_SEXUAL_RATIO = 0.1 # 初期集団における有性生殖の割合
SEXUAL_REPRODUCTION_SUCCESS_RATE = 1.0 # パートナーを見つけても繁殖に成功する確率（性のコスト）

# --- 疫病関連 ---
PLAGUE_INTERVAL = 50 # 疫病が発生する間隔（ラウンド）
PLAGUE_MORTALITY_RATE = 0.95 # 疫病対象の遺伝子を持つ個体の死亡率

class Agent:
    """エージェントクラス"""
    def __init__(self, age=0, resource=50, reproduction_mode=None, genetic_signature=None):
        self.age = age
        self.resource = resource
        
        # 繁殖様式の遺伝子 (0: Asexual, 1: Sexual)
        if reproduction_mode is None:
            self.reproduction_mode = 1 if random.random() < INITIAL_SEXUAL_RATIO else 0
        else:
            self.reproduction_mode = reproduction_mode

        # 遺伝的サイン（疫病耐性の指標）
        if genetic_signature is None:
            self.genetic_signature = random.randint(0, GENETIC_SIGNATURE_RANGE)
        else:
            self.genetic_signature = genetic_signature

    def gather(self):
        self.resource += GATHER_AMOUNT

    def consume(self):
        self.resource -= ENERGY_COST_PER_TURN

    def is_alive(self):
        return self.resource > 0 and self.age < MAX_LIFESPAN

def run_sexual_evolution_simulation():
    """無性生殖と有性生殖の進化シミュレーションを実行する"""
    log_path = "log_sexual_evolution.txt"
    with open(log_path, "w", encoding="utf-8") as f:
        f.write("Sexual Evolution Simulation Log\n")

    agents = [Agent() for _ in range(INITIAL_POPULATION)]
    
    history = {
        "population": [],
        "sexual_ratio": [],
        "genetic_diversity": []
    }

    for r in range(SIMULATION_ROUNDS):
        # --- データ記録 ---
        population_count = len(agents)
        if population_count == 0:
            history["population"].append(0)
            history["sexual_ratio"].append(0)
            history["genetic_diversity"].append(0)
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(f"--- Round {r}: 人口が0になりました。 ---\n")
            break
        
        history["population"].append(population_count)
        sexual_agents = sum(1 for a in agents if a.reproduction_mode == 1)
        history["sexual_ratio"].append(sexual_agents / population_count)
        
        signatures = [a.genetic_signature for a in agents]
        history["genetic_diversity"].append(len(set(signatures)) / population_count)

        log_message = (f"--- Round {r} | Pop: {population_count} | "
                       f"Sexual Ratio: {history['sexual_ratio'][-1]:.2f} | "
                       f"Diversity: {history['genetic_diversity'][-1]:.2f} ---\n")
        print(log_message.strip()) # コンソールに進捗を表示
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(log_message)

        # --- ターン進行 ---
        for agent in agents:
            agent.gather()
            agent.consume()
            agent.age += 1

        # --- 疫病イベント ---
        if r > 0 and r % PLAGUE_INTERVAL == 0:
            # 最も一般的な遺伝的サインをターゲットにする
            if not agents: continue
            common_signature = Counter(a.genetic_signature for a in agents).most_common(1)[0][0]
            
            plague_survivors = []
            for agent in agents:
                if agent.genetic_signature == common_signature:
                    if random.random() > PLAGUE_MORTALITY_RATE:
                        plague_survivors.append(agent)
                else:
                    plague_survivors.append(agent)
            agents = plague_survivors
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(f"*** Plague Event! Target: {common_signature}. Survivors: {len(agents)} ***\n")

        # --- 繁殖 ---
        newborns = []
        reproducible_agents = [a for a in agents if a.is_alive() and a.resource > RESOURCE_THRESHOLD + REPRODUCTION_COST]
        
        # 有性生殖（ペアリングモデル）
        sexual_agents = [a for a in reproducible_agents if a.reproduction_mode == 1]
        random.shuffle(sexual_agents)
        
        for i in range(0, len(sexual_agents) - 1, 2):
            mother = sexual_agents[i]
            father = sexual_agents[i+1]

            if random.random() < SEXUAL_REPRODUCTION_SUCCESS_RATE:
                mother.resource -= REPRODUCTION_COST
                father.resource -= REPRODUCTION_COST # パートナーもコストを負担
                
                # 遺伝子の継承
                child_repro_mode = (mother.reproduction_mode + father.reproduction_mode) / 2
                if random.random() < MUTATION_RATE: # 繁殖様式の突然変異率を元に戻す
                    child_repro_mode = 1 - child_repro_mode # 突然変異で反転
                
                # 遺伝的サインの交差
                child_signature = random.choice([mother.genetic_signature, father.genetic_signature])
                if random.random() < MUTATION_RATE * 20: # 遺伝的サインの突然変異率を増加
                     child_signature = random.randint(0, GENETIC_SIGNATURE_RANGE)

                newborns.append(Agent(reproduction_mode=round(child_repro_mode), genetic_signature=child_signature))

        # 無性生殖
        asexual_agents = [a for a in reproducible_agents if a.reproduction_mode == 0]
        for parent in asexual_agents:
            parent.resource -= ASEXUAL_REPRODUCTION_COST # 無性生殖のコストを適用
            
            child_repro_mode = parent.reproduction_mode
            if random.random() < MUTATION_RATE: # 繁殖様式の突然変異率を元に戻す
                child_repro_mode = 1 - child_repro_mode

            child_signature = parent.genetic_signature
            if random.random() < MUTATION_RATE * 20: # 遺伝的サインの突然変異率を増加
                 child_signature = random.randint(0, GENETIC_SIGNATURE_RANGE)

            newborns.append(Agent(reproduction_mode=round(child_repro_mode), genetic_signature=child_signature))

        # --- 世代交代 ---
        survivors = [a for a in agents if a.is_alive()]
        agents = survivors + newborns

    return history

def plot_sexual_evolution_history(history):
    """結果をプロットする"""
    fig, ax1 = plt.subplots(figsize=(14, 7))
    
    rounds = range(len(history["population"]))

    # 人口
    ax1.set_xlabel('Rounds')
    ax1.set_ylabel('Population', color='tab:blue')
    ax1.plot(rounds, history["population"], color='tab:blue', label='Population')
    ax1.tick_params(axis='y', labelcolor='tab:blue')
    ax1.grid(True)

    # 遺伝子割合
    ax2 = ax1.twinx()
    ax2.set_ylabel('Ratio / Diversity', color='tab:red')
    ax2.plot(rounds, history["sexual_ratio"], color='tab:green', label='Sexual Reproduction Ratio')
    ax2.plot(rounds, history["genetic_diversity"], color='tab:orange', linestyle='--', label='Genetic Diversity')
    ax2.tick_params(axis='y', labelcolor='tab:red')
    ax2.set_ylim(0, 1.0)

    # 凡例
    lines, labels = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax2.legend(lines + lines2, labels + labels2, loc='upper left')

    fig.tight_layout()
    plt.title("Evolution of Sexual Reproduction")
    graph_path = "sexual_reproduction_history.png"
    plt.savefig(graph_path)
    print(f"グラフを {graph_path} として保存しました。")

if __name__ == "__main__":
    simulation_history = run_sexual_evolution_simulation()
    if simulation_history["population"]:
        plot_sexual_evolution_history(simulation_history)
