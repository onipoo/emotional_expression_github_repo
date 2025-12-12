import random
import matplotlib.pyplot as plt
import numpy as np
import os

# --- シナリオ5：魅力アピールモデル ---

# --- 基本設定 ---
INITIAL_POPULATION = 100
SIMULATION_ROUNDS = 300  # ラウンド数を延長して長期的な傾向を観察
MAX_LIFESPAN = 100
MIN_REPRODUCTION_AGE = 16
MAX_REPRODUCTION_AGE = 55
REPRODUCTION_COST = 30  # コストを少し上げて環境を厳しくする
RESOURCE_THRESHOLD = 50 # 繁殖可能な最低資源量
GATHER_AMOUNT = 4       # 採集量も少し下げる
ENERGY_COST_PER_TURN = 2
MUTATION_RATE = 0.05

# --- 戦略関連の定数 ---
# 感情戦略は直接的なコストではなく、魅力度計算の遺伝子としてのみ機能する
# EMOTIONAL_STRATEGY_COST = 2 # 不要なため削除

# --- 配偶者選択の定数 (シナリオ5) ---
FEMALE_TOURNAMENT_SIZE = 5 # 男性が繁殖相手を選ぶ際の候補者数
ATTRACTIVENESS_WEIGHT = 0.5 # 男性が女性を選ぶ際の「魅力」の重視度 (0.0 ~ 1.0)

class Agent:
    """エージェントクラス"""
    def __init__(self, sex, age=0, resource=50, gene_gather_skill=None,
                 gene_emotional_propensity=None):
        self.sex = sex
        self.age = age
        self.resource = resource
        
        # 採集スキル遺伝子
        if gene_gather_skill is None:
            self.gene_gather_skill = random.uniform(0.8, 1.2)
        else:
            self.gene_gather_skill = gene_gather_skill

        # 女性は「感情戦略傾向」遺伝子を持つ
        if self.sex == 'female':
            if gene_emotional_propensity is None:
                self.gene_emotional_propensity = random.uniform(0.0, 1.0)
            else:
                self.gene_emotional_propensity = gene_emotional_propensity
            # 魅力度。繁殖フェーズの前に計算される
            self.attractiveness = 0
        else:
            self.gene_emotional_propensity = None

    def gather(self):
        if self.age >= MIN_REPRODUCTION_AGE:
            self.resource += GATHER_AMOUNT * self.gene_gather_skill

    def consume(self):
        self.resource -= ENERGY_COST_PER_TURN

    def is_alive(self):
        return self.resource > 0 and self.age < MAX_LIFESPAN

def run_attractiveness_appeal_simulation():
    """魅力アピール戦略のシミュレーションを実行する"""
    log_path = "log_attractiveness_appeal.txt"
    with open(log_path, "w", encoding="utf-8") as f:
        f.write("Attractiveness Appeal Simulation Log\n")
        f.write(f"ATTRACTIVENESS_WEIGHT: {ATTRACTIVENESS_WEIGHT}\n")

    agents = [Agent(sex=random.choice(['male', 'female']), age=random.randint(0, 50)) for _ in range(INITIAL_POPULATION)]
    
    population_history = []
    gather_skill_history = []
    emotional_propensity_history = []

    for r in range(SIMULATION_ROUNDS):
        # --- ログ記録 ---
        population_history.append(len(agents))
        if agents:
            gather_skill_history.append(np.mean([a.gene_gather_skill for a in agents]))
            females_in_pop = [a for a in agents if a.sex == 'female']
            emotional_propensity_history.append(np.mean([a.gene_emotional_propensity for a in females_in_pop]) if females_in_pop else 0)
        else:
            gather_skill_history.append(0)
            emotional_propensity_history.append(0)
        
        if not agents:
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(f"--- Round {r}: 人口が0になりました。 ---\n")
            break

        log_message = (
            f"--- Round {r} | Pop: {len(agents)} | "
            f"Avg Skill: {gather_skill_history[-1]:.2f} | "
            f"Avg Emo-Propensity: {emotional_propensity_history[-1]:.2f} ---\n"
        )
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(log_message)

        # --- エージェントの行動 ---
        for agent in agents:
            agent.gather()
            agent.consume()

        # --- 繁殖フェーズ ---
        newborns = []
        females_for_reproduction = [a for a in agents if a.sex == 'female' and MIN_REPRODUCTION_AGE <= a.age <= MAX_REPRODUCTION_AGE and a.resource > REPRODUCTION_COST + RESOURCE_THRESHOLD]
        males_for_reproduction = [a for a in agents if a.sex == 'male' and MIN_REPRODUCTION_AGE <= a.age <= MAX_REPRODUCTION_AGE and a.resource > REPRODUCTION_COST + RESOURCE_THRESHOLD]

        # --- ここからがシナリオ5の核心的な変更点 ---
        if females_for_reproduction and males_for_reproduction:
            # 1. 全ての女性の「魅力度」を計算
            for mother in females_for_reproduction:
                # 感情戦略遺伝子がそのまま魅力度となる
                mother.attractiveness = mother.gene_emotional_propensity

            # 2. 各男性がパートナーを選ぶ
            for father in males_for_reproduction:
                if len(females_for_reproduction) < FEMALE_TOURNAMENT_SIZE:
                    continue # 候補者が足りなければスキップ

                # トーナメント方式で母親を選ぶ
                tournament_females = random.sample(females_for_reproduction, FEMALE_TOURNAMENT_SIZE)
                
                # 評価関数: 採集スキルと魅力度を重み付けして評価
                def evaluate_female(female):
                    skill_score = female.gene_gather_skill
                    attractiveness_score = female.attractiveness
                    # スコアを正規化（任意だが、重みの効果を安定させるため）
                    # ここでは単純な加重平均を使用
                    return (1 - ATTRACTIVENESS_WEIGHT) * skill_score + ATTRACTIVENESS_WEIGHT * attractiveness_score

                mother = max(tournament_females, key=evaluate_female)
                
                # 親は繁殖コストを支払う
                mother.resource -= REPRODUCTION_COST
                father.resource -= REPRODUCTION_COST

                # 子を生成
                child_sex = random.choice(['male', 'female'])
                
                # 遺伝
                child_gather_skill = (mother.gene_gather_skill + father.gene_gather_skill) / 2 + np.random.normal(0, MUTATION_RATE)
                child_gather_skill = np.clip(child_gather_skill, 0.5, 2.5) # 上限を少し上げる

                child_emotional_propensity = mother.gene_emotional_propensity + np.random.normal(0, MUTATION_RATE)
                child_emotional_propensity = np.clip(child_emotional_propensity, 0.0, 1.0)

                newborns.append(Agent(sex=child_sex,
                                      gene_gather_skill=child_gather_skill,
                                      gene_emotional_propensity=child_emotional_propensity if child_sex == 'female' else None))
        
        # --- 世代交代 ---
        survivors = []
        for agent in agents:
            agent.age += 1
            if agent.is_alive():
                survivors.append(agent)
        
        agents = survivors + newborns

    return population_history, gather_skill_history, emotional_propensity_history

def plot_history(pop_history, skill_history, emotional_history):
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
    ax2.tick_params(axis='y', labelcolor='tab:red')

    lines, labels = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax2.legend(lines + lines2, labels + labels2, loc='upper left')

    fig.tight_layout()
    plt.title("Scenario 5: Attractiveness Appeal Simulation")
    graph_path = "attractiveness_appeal_history.png"
    plt.savefig(graph_path)
    with open("log_attractiveness_appeal.txt", "a", encoding="utf-8") as f:
        f.write(f"グラフを {graph_path} として保存しました。\n")

if __name__ == "__main__":
    # 実行前にカレントディレクトリを変更
    # os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    pop, skill, emo = run_attractiveness_appeal_simulation()
    if pop:
        plot_history(pop, skill, emo)
    print("シミュレーションが完了しました。結果は log_attractiveness_appeal.txt と attractiveness_appeal_history.png を確認してください。")
