
import random
import matplotlib.pyplot as plt
import numpy as np

# --- 基本設定 ---
INITIAL_POPULATION = 100
SIMULATION_ROUNDS = 200
MAX_LIFESPAN = 80
REPRODUCTION_COST = 20
RESOURCE_THRESHOLD = 50
GATHER_AMOUNT = 4
ENERGY_COST_PER_TURN = 2
MUTATION_RATE = 0.05
ATTRACTIVENESS_MUTATION_STRENGTH = 2.0 # 魅力度の突然変異の強さ

# --- 配偶者選択関連 ---
CANDIDATE_POOL_SIZE = 5 # メスが評価するオスの候補数

class Agent:
    """エージェントクラス"""
    def __init__(self, age=0, resource=50, attractiveness=None):
        self.age = age
        self.resource = resource
        
        # 繁殖様式は有性生殖に固定
        self.reproduction_mode = 1

        # 魅力度（個体の質を示す遺伝子）
        if attractiveness is None:
            self.attractiveness = random.uniform(0, 50) # 初期値は0-50のランダム
        else:
            self.attractiveness = attractiveness

    def gather(self):
        self.resource += GATHER_AMOUNT

    def consume(self):
        self.resource -= ENERGY_COST_PER_TURN

    def is_alive(self):
        return self.resource > 0 and self.age < MAX_LIFESPAN

def run_mate_choice_simulation():
    """配偶者選択のシミュレーションを実行する"""
    log_path = "log_mate_choice.txt"
    with open(log_path, "w", encoding="utf-8") as f:
        f.write("Mate Choice Simulation Log\n")

    agents = [Agent() for _ in range(INITIAL_POPULATION)]
    
    history = {
        "population": [],
        "average_attractiveness": []
    }

    for r in range(SIMULATION_ROUNDS):
        # --- データ記録 ---
        population_count = len(agents)
        if population_count == 0:
            history["population"].append(0)
            history["average_attractiveness"].append(0)
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(f"--- Round {r}: 人口が0になりました。 ---\n")
            break
        
        history["population"].append(population_count)
        
        current_attractiveness = [a.attractiveness for a in agents]
        avg_attractiveness = np.mean(current_attractiveness) if current_attractiveness else 0
        history["average_attractiveness"].append(avg_attractiveness)

        log_message = (
            f"--- Round {r} | Pop: {population_count} | "
            f"Avg Attractiveness: {avg_attractiveness:.2f} ---\n"
        )
        print(log_message.strip())
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(log_message)

        # --- ターン進行 ---
        for agent in agents:
            agent.gather()
            agent.consume()
            agent.age += 1

        # --- 繁殖 ---
        newborns = []
        reproducible_agents = [a for a in agents if a.is_alive() and a.resource > RESOURCE_THRESHOLD + REPRODUCTION_COST]
        
        # 繁殖可能な個体をメスとオスに分ける（ここでは単純に半分）
        random.shuffle(reproducible_agents)
        females = reproducible_agents[:len(reproducible_agents)//2]
        males = reproducible_agents[len(reproducible_agents)//2:]

        if not females or not males:
            # 世代交代のみ実行
            survivors = [a for a in agents if a.is_alive()]
            agents = survivors
            continue

        for female in females:
            # オス候補をランダムに選出
            if len(males) < CANDIDATE_POOL_SIZE:
                candidates = males
            else:
                candidates = random.sample(males, CANDIDATE_POOL_SIZE)

            if not candidates:
                continue

            # 最も魅力的なオスを選ぶ
            best_male = max(candidates, key=lambda agent: agent.attractiveness)
            
            # 繁殖コストを支払う
            female.resource -= REPRODUCTION_COST
            best_male.resource -= REPRODUCTION_COST
            
            # 遺伝子の継承
            child_attractiveness = (female.attractiveness + best_male.attractiveness) / 2
            if random.random() < MUTATION_RATE:
                mutation = (random.random() - 0.5) * 2 * ATTRACTIVENESS_MUTATION_STRENGTH
                child_attractiveness += mutation
            
            # 魅力度は0未満にはならない
            child_attractiveness = max(0, child_attractiveness)

            newborns.append(Agent(attractiveness=child_attractiveness))

        # --- 世代交代 ---
        survivors = [a for a in agents if a.is_alive()]
        agents = survivors + newborns

    return history

def plot_mate_choice_history(history):
    """結果をプロットする"""
    fig, ax1 = plt.subplots(figsize=(14, 7))
    
    rounds = range(len(history["population"]))

    # 人口
    ax1.set_xlabel('Rounds')
    ax1.set_ylabel('Population', color='tab:blue')
    ax1.plot(rounds, history["population"], color='tab:blue', label='Population')
    ax1.tick_params(axis='y', labelcolor='tab:blue')
    ax1.grid(True)

    # 平均魅力度
    ax2 = ax1.twinx()
    ax2.set_ylabel('Average Attractiveness', color='tab:orange')
    ax2.plot(rounds, history["average_attractiveness"], color='tab:orange', label='Average Attractiveness')
    ax2.tick_params(axis='y', labelcolor='tab:orange')

    # 凡例
    lines, labels = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax2.legend(lines + lines2, labels + labels2, loc='upper left')

    fig.tight_layout()
    plt.title("Evolution with Mate Choice")
    graph_path = "mate_choice_history.png"
    plt.savefig(graph_path)
    print(f"グラフを {graph_path} として保存しました。")

if __name__ == "__main__":
    simulation_history = run_mate_choice_simulation()
    if simulation_history["population"]:
        plot_mate_choice_history(simulation_history)
