import random
import matplotlib.pyplot as plt
import numpy as np

# --- 基本設定 ---
INITIAL_POPULATION = 100
SIMULATION_ROUNDS = 200
MAX_LIFESPAN = 100
MIN_REPRODUCTION_AGE = 16
MAX_REPRODUCTION_AGE = 55
REPRODUCTION_COST = 20
RESOURCE_THRESHOLD = 40
GATHER_AMOUNT = 5
ENERGY_COST_PER_TURN = 1
MUTATION_RATE = 0.05

# --- 戦略関連の定数 ---
EMOTIONAL_STRATEGY_COST = 2
AID_AMOUNT = 10
GENEROSITY_THRESHOLD = 0.5

# --- 新しい定数 (配偶者選択) ---
MALE_TOURNAMENT_SIZE = 3 # 女性が繁殖相手を選ぶ際の候補者数

class Agent:
    """エージェントクラス"""
    def __init__(self, sex, age=0, resource=50, gene_gather_skill=None,
                 gene_emotional_propensity=None, gene_generosity=None):
        self.sex = sex
        self.age = age
        self.resource = resource
        
        if gene_gather_skill is None:
            if self.sex == 'male':
                self.gene_gather_skill = random.uniform(1.2, 1.6)
            else:
                self.gene_gather_skill = random.uniform(0.8, 1.2)
        else:
            self.gene_gather_skill = gene_gather_skill

        if self.sex == 'female':
            if gene_emotional_propensity is None:
                self.gene_emotional_propensity = random.uniform(0.0, 1.0)
            else:
                self.gene_emotional_propensity = gene_emotional_propensity
            self.attractiveness = self.gene_emotional_propensity # Attractiveness is directly linked to emotional propensity
        else:
            self.gene_emotional_propensity = None
            self.attractiveness = None

        if self.sex == 'male':
            if gene_generosity is None:
                self.gene_generosity = random.uniform(0.0, 1.0)
            else:
                self.gene_generosity = gene_generosity
        else:
            self.gene_generosity = None

    def gather(self):
        if self.age >= MIN_REPRODUCTION_AGE:
            self.resource += GATHER_AMOUNT * self.gene_gather_skill

    def consume(self):
        self.resource -= ENERGY_COST_PER_TURN

    def is_alive(self):
        return self.resource > 0 and self.age < MAX_LIFESPAN

def run_attractiveness_appeal_simulation():
    """魅力アピールシミュレーション (シナリオ5) を実行する"""
    log_path = "log_attractiveness_appeal.txt"
    with open(log_path, "w", encoding="utf-8") as f:
        f.write("Attractiveness Appeal Simulation Log\n")

    agents = [Agent(sex=random.choice(['male', 'female']), age=random.randint(0, 50)) for _ in range(INITIAL_POPULATION)]
    
    population_history = []
    gather_skill_history = []
    emotional_propensity_history = []
    generosity_history = []

    for r in range(SIMULATION_ROUNDS):
        population_history.append(len(agents))
        
        if agents:
            gather_skill_history.append(np.mean([a.gene_gather_skill for a in agents]))
            females_in_pop = [a for a in agents if a.sex == 'female']
            emotional_propensity_history.append(np.mean([a.gene_emotional_propensity for a in females_in_pop]) if females_in_pop else 0)
            males_in_pop = [a for a in agents if a.sex == 'male']
            generosity_history.append(np.mean([a.gene_generosity for a in males_in_pop]) if males_in_pop else 0)
        else:
            gather_skill_history.append(0)
            emotional_propensity_history.append(0)
            generosity_history.append(0)
        
        if not agents:
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(f"--- Round {r}: 人口が0になりました。 ---\n")
            break

        with open(log_path, "a", encoding="utf-8") as f:
            log_message = (f"--- Round {r} | Pop: {len(agents)} | "
                           f"Avg Skill: {gather_skill_history[-1]:.2f} | "
                           f"Avg Emo: {emotional_propensity_history[-1]:.2f} | "
                           f"Avg Gen: {generosity_history[-1]:.2f} ---\n")
            f.write(log_message)

        for agent in agents:
            agent.gather()
            agent.consume()

        females = [a for a in agents if a.sex == 'female' and a.is_alive()]
        males = [a for a in agents if a.sex == 'male' and a.is_alive()]

        # --- 感情戦略の実行 (資源獲得ではなく魅力アピールとして) ---
        if females:
            for female in females:
                # 感情戦略はコストを伴うが、直接的な資源獲得はしない
                if random.random() < female.gene_emotional_propensity:
                    female.resource -= EMOTIONAL_STRATEGY_COST
                    # 感情戦略の成功/失敗による遺伝子調整は行わない (魅力アピールは常に魅力を高めるため)
                    # ただし、リソースが0になった場合は死亡
                    if not female.is_alive(): continue
        
        newborns = []
        females_for_reproduction = [a for a in agents if a.sex == 'female' and MIN_REPRODUCTION_AGE <= a.age <= MAX_REPRODUCTION_AGE and a.resource > REPRODUCTION_COST + RESOURCE_THRESHOLD]
        males_for_reproduction = [a for a in agents if a.sex == 'male' and MIN_REPRODUCTION_AGE <= a.age]

        # --- シナリオ5: 男性が女性を選ぶ (魅力アピールモデル) ---
        if males_for_reproduction and len(females_for_reproduction) >= MALE_TOURNAMENT_SIZE:
            for father in males_for_reproduction:
                # トーナメント方式で母親を選ぶ
                tournament_females = random.sample(females_for_reproduction, MALE_TOURNAMENT_SIZE)
                
                # 男性は女性の採集スキルと魅力度を総合的に評価
                # ここでは単純な合計を使用。必要に応じて重み付けを調整可能。
                mother = max(tournament_females, key=lambda female: female.gene_gather_skill + female.attractiveness)
                
                # 繁殖コストは母親が負担
                mother.resource -= REPRODUCTION_COST

                child_sex = random.choice(['male', 'female'])
                child_gather_skill = (mother.gene_gather_skill + father.gene_gather_skill) / 2 + np.random.normal(0, MUTATION_RATE)
                child_gather_skill = np.clip(child_gather_skill, 0.5, 2.0)

                child_emotional_propensity = mother.gene_emotional_propensity + np.random.normal(0, MUTATION_RATE)
                child_emotional_propensity = np.clip(child_emotional_propensity, 0.0, 1.0)

                child_generosity = father.gene_generosity + np.random.normal(0, MUTATION_RATE)
                child_generosity = np.clip(child_generosity, 0.0, 1.0)

                newborns.append(Agent(sex=child_sex,
                                      gene_gather_skill=child_gather_skill,
                                      gene_emotional_propensity=child_emotional_propensity if child_sex == 'female' else None,
                                      gene_generosity=child_generosity if child_sex == 'male' else None))

        survivors = []
        for agent in agents:
            agent.age += 1
            if agent.is_alive():
                survivors.append(agent)
        
        agents = survivors + newborns

    return population_history, gather_skill_history, emotional_propensity_history, generosity_history

def plot_history(pop_history, skill_history, emotional_history, generosity_history, filename="simulation_history.png", title="Simulation Results"):
    """結果をプロットする"""
    fig, ax1 = plt.subplots(figsize=(14, 7))

    ax1.set_xlabel('Rounds')
    ax1.set_ylabel('Population', color='tab:blue')
    ax1.plot(pop_history, color='tab:blue', label='Population')
    ax1.tick_params(axis='y', labelcolor='tab:blue')
    ax1.grid(True)

    ax2 = ax1.twinx()
    ax2.set_ylabel('Average Gene Values', color='tab:red')
    ax2.plot(skill_history, color='tab:red', label='Avg Gather Skill')
    ax2.plot(emotional_history, color='tab:green', label='Avg Emotional Propensity (Female)')
    ax2.plot(generosity_history, color='tab:purple', label='Avg Generosity (Male)')
    ax2.tick_params(axis='y', labelcolor='tab:red')

    lines, labels = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax2.legend(lines + lines2, labels + labels2, loc='upper left')

    fig.tight_layout()
    plt.title(title)
    plt.savefig(filename)
    with open(filename.replace(".png", ".txt"), "a", encoding="utf-8") as f: # Log to a text file with the same base name
        f.write(f"グラフを {filename} として保存しました。\n")

if __name__ == "__main__":
    # シナリオ5のシミュレーションを実行
    pop, skill, emo, gen = run_attractiveness_appeal_simulation()
    if pop:
        plot_history(pop, skill, emo, gen, filename="attractiveness_appeal_history.png", title="Attractiveness Appeal Simulation (Scenario 5)")
