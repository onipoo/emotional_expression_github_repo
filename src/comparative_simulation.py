import random
import matplotlib.pyplot as plt
import numpy as np

# --- 基本設定 ---
INITIAL_POPULATION = 100
SIMULATION_ROUNDS = 200
MAX_LIFESPAN = 100
MIN_REPRODUCTION_AGE = 16
MAX_REPRODUCTION_AGE = 50
REPRODUCTION_COST = 30
RESOURCE_THRESHOLD = 40
GATHER_AMOUNT = 3
ENERGY_COST_PER_TURN = 2
CHILD_SUPPORT_COST = 16 * ENERGY_COST_PER_TURN # 16歳までの養育費
MUTATION_RATE = 0.05 # 突然変異率

# --- 新しい定数（感情戦略と寛容さ関連） ---
EMOTIONAL_STRATEGY_COST = 2 # 感情戦略を使うコスト
AID_AMOUNT = 10 # 感情戦略が成功した際に男性から得られる資源
GENEROSITY_THRESHOLD = 0.5 # 男性が援助するかどうかの閾値 (gene_generosityがこれより高ければ援助)

import itertools
agent_id_counter = itertools.count()

class Agent:
    """単純化されたエージェント"""
    def __init__(self, sex, age=0, resource=50, gene_gather_skill=None,
                 gene_emotional_propensity=None, gene_generosity=None, mother=None):
        self.id = next(agent_id_counter)
        self.sex = sex
        self.age = age
        self.resource = resource
        self.mother = mother
        self.dependent_children = []
        self.postpartum_cooldown = 0
        
        # 遺伝子: 採集スキル (性別で初期値を差別化)
        if gene_gather_skill is None:
            if self.sex == 'male':
                self.gene_gather_skill = random.uniform(1.2, 1.6) # 男性は高め
            else:
                self.gene_gather_skill = random.uniform(0.8, 1.2) # 女性は低め
        else:
            self.gene_gather_skill = gene_gather_skill

        # 遺伝子: 感情戦略傾向 (女性のみ)
        if self.sex == 'female':
            if gene_emotional_propensity is None:
                self.gene_emotional_propensity = random.uniform(0.0, 1.0)
            else:
                self.gene_emotional_propensity = gene_emotional_propensity
        else:
            self.gene_emotional_propensity = None # 男性には適用しない

        # 遺伝子: 寛容さ (男性のみ)
        if self.sex == 'male':
            if gene_generosity is None:
                self.gene_generosity = random.uniform(0.0, 1.0)
            else:
                self.gene_generosity = gene_generosity
        else:
            self.gene_generosity = None # 女性には適用しない

    def gather(self):
        """資源を採集する"""
        if self.age >= MIN_REPRODUCTION_AGE:
            self.resource += GATHER_AMOUNT * self.gene_gather_skill # 遺伝子に応じて採集量が変わる

    def consume(self):
        """エネルギーを消費する"""
        self.resource -= ENERGY_COST_PER_TURN

    def is_alive(self):
        """生存しているか"""
        return self.resource > 0 and self.age < MAX_LIFESPAN

def run_comparative_simulation():
    """比較シミュレーションを実行する"""
    with open("log.txt", "w", encoding="utf-8") as f:
        f.write("")

    agents = [Agent(sex=random.choice(['male', 'female']), age=random.randint(0, 50)) for _ in range(INITIAL_POPULATION)]
    
    population_history = []
    gather_skill_history = []
    emotional_propensity_history = []
    generosity_history = []

    for r in range(SIMULATION_ROUNDS):
        population_history.append(len(agents))
        
        if agents:
            gather_skill_history.append(np.mean([a.gene_gather_skill for a in agents]))
            
            females_in_pop = [a for a in agents if a.sex == 'female' and a.gene_emotional_propensity is not None]
            if females_in_pop:
                emotional_propensity_history.append(np.mean([a.gene_emotional_propensity for a in females_in_pop]))
            else:
                emotional_propensity_history.append(0) # 女性がいない場合は0

            males_in_pop = [a for a in agents if a.sex == 'male' and a.gene_generosity is not None]
            if males_in_pop:
                generosity_history.append(np.mean([a.gene_generosity for a in males_in_pop]))
            else:
                generosity_history.append(0) # 男性がいない場合は0
        else:
            gather_skill_history.append(0)
            emotional_propensity_history.append(0)
            generosity_history.append(0)
        
        if not agents:
            print(f"--- Round {r}: 人口が0になりました。シミュレーションを終了します。 ---")
            with open("log.txt", "a", encoding="utf-8") as f:
                f.write(f"--- Round {r}: 人口が0になりました。シミュレーションを終了します。 ---\n")
            break

        # 進捗をコンソールに表示
        print(f"Round {r+1}/{SIMULATION_ROUNDS} | Population: {len(agents)}")

        with open("log.txt", "a", encoding="utf-8") as f:
            f.write(f"--- Round {r} / Population: {len(agents)} / Avg Gather Skill: {gather_skill_history[-1]:.3f} ---\n")
            if emotional_propensity_history and emotional_propensity_history[-1] > 0:
                f.write(f"    Avg Emotional Propensity (Female): {emotional_propensity_history[-1]:.3f}\n")
            if generosity_history and generosity_history[-1] > 0:
                f.write(f"    Avg Generosity (Male): {generosity_history[-1]:.3f}\n")

        # 1. 採集と消費
        for agent in agents:
            agent.gather()
            agent.consume()

        # 2. 育児 (母親から子供へリソースを渡す)
        for agent in agents:
            if agent.sex == 'female' and agent.dependent_children:
                surviving_children = []
                for child in agent.dependent_children:
                    if child.age < MIN_REPRODUCTION_AGE:
                        if agent.resource >= ENERGY_COST_PER_TURN:
                            agent.resource -= ENERGY_COST_PER_TURN
                            child.resource += ENERGY_COST_PER_TURN
                            surviving_children.append(child)
                        else:
                            child.resource = -1 # 母親がリソース不足なら子供は死亡
                    else:
                        child.mother = None # 16歳になったら独立
                agent.dependent_children = surviving_children

        # 3. 感情戦略によるインタラクション
        females = [a for a in agents if a.sex == 'female' and a.is_alive()]
        males = [a for a in agents if a.sex == 'male' and a.is_alive()]

        if females and males:
            for female in females:
                use_strategy_chance = female.gene_emotional_propensity
                if female.resource < RESOURCE_THRESHOLD:
                    use_strategy_chance = min(1.0, female.gene_emotional_propensity + (RESOURCE_THRESHOLD - female.resource) / RESOURCE_THRESHOLD)

                if random.random() < use_strategy_chance:
                    female.resource -= EMOTIONAL_STRATEGY_COST
                    if not female.is_alive(): continue

                    target_male = random.choice(males)
                    if target_male.gene_generosity > GENEROSITY_THRESHOLD:
                        target_male.resource -= AID_AMOUNT
                        female.resource += AID_AMOUNT
                        female.gene_emotional_propensity = min(1.0, female.gene_emotional_propensity + 0.01)
                        target_male.gene_generosity = min(1.0, target_male.gene_generosity + 0.01)
                    else:
                        female.gene_emotional_propensity = max(0.0, female.gene_emotional_propensity - 0.01)
                        target_male.gene_generosity = max(0.0, target_male.gene_generosity - 0.01)

        # 4. 繁殖
        newborns = []
        reproducible_females = [a for a in agents if a.sex == 'female' and MIN_REPRODUCTION_AGE <= a.age <= MAX_REPRODUCTION_AGE and a.postpartum_cooldown == 0 and a.resource > REPRODUCTION_COST]
        reproducible_males = [a for a in agents if a.sex == 'male' and a.age >= MIN_REPRODUCTION_AGE]

        if reproducible_females and reproducible_males:
            for mother in reproducible_females:
                # 養育費を払える男性候補を探す
                potential_fathers = [p for p in reproducible_males if p.resource > REPRODUCTION_COST + CHILD_SUPPORT_COST]
                if not potential_fathers:
                    continue

                father = random.choice(potential_fathers)
                
                # コスト支払いと養育費の受け渡し
                father.resource -= (REPRODUCTION_COST + CHILD_SUPPORT_COST)
                mother.resource -= REPRODUCTION_COST
                mother.resource += CHILD_SUPPORT_COST
                
                mother.postpartum_cooldown = 2 # 次のラウンドは繁殖不可 (ラウンド終了時に1減るため2に設定)

                # 遺伝子の継承
                child_gather_skill = (mother.gene_gather_skill + father.gene_gather_skill) / 2 + np.random.normal(0, MUTATION_RATE)
                child_gather_skill = max(0.5, min(2.0, child_gather_skill))
                child_emotional_propensity = mother.gene_emotional_propensity + np.random.normal(0, MUTATION_RATE)
                child_emotional_propensity = max(0.0, min(1.0, child_emotional_propensity))
                child_generosity = father.gene_generosity + np.random.normal(0, MUTATION_RATE)
                child_generosity = max(0.0, min(1.0, child_generosity))

                child_sex = random.choice(['male', 'female'])
                newborn = Agent(sex=child_sex,
                                gene_gather_skill=child_gather_skill,
                                gene_emotional_propensity=child_emotional_propensity if child_sex == 'female' else None,
                                gene_generosity=child_generosity if child_sex == 'male' else None,
                                mother=mother)
                
                mother.dependent_children.append(newborn)
                newborns.append(newborn)

        # 5. 老化と死亡
        survivors = []
        for agent in agents:
            agent.age += 1
            if agent.sex == 'female':
                agent.postpartum_cooldown = max(0, agent.postpartum_cooldown - 1)
            
            if agent.is_alive():
                survivors.append(agent)
        
        # 6. 新世代の追加
        agents = survivors + newborns

    return population_history, gather_skill_history, emotional_propensity_history, generosity_history

def plot_history(pop_history, skill_history, emotional_history, generosity_history):
    """人口、遺伝子、感情戦略、寛容さの推移をプロットする"""
    fig, ax1 = plt.subplots(figsize=(14, 7))

    # 人口のプロット
    ax1.set_xlabel('Rounds')
    ax1.set_ylabel('Population', color='tab:blue')
    ax1.plot(pop_history, color='tab:blue', label='Population')
    ax1.tick_params(axis='y', labelcolor='tab:blue')
    ax1.grid(True)

    # 採集スキルのプロット (右側のY軸)
    ax2 = ax1.twinx()
    ax2.set_ylabel('Average Gene Values', color='tab:red')
    ax2.plot(skill_history, color='tab:red', label='Avg Gather Skill')
    ax2.plot(emotional_history, color='tab:green', label='Avg Emotional Propensity (Female)')
    ax2.plot(generosity_history, color='tab:purple', label='Avg Generosity (Male)')
    ax2.tick_params(axis='y', labelcolor='tab:red')

    # 凡例をまとめて表示
    lines, labels = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax2.legend(lines + lines2, labels + labels2, loc='upper left')

    fig.tight_layout()
    plt.title("Population, Gather Skill, Emotional Propensity, and Generosity Evolution")
    plt.savefig("comparative_simulation_history.png")
    with open("log.txt", "a", encoding="utf-8") as f:
        f.write("グラフを comparative_simulation_history.png として保存しました。\n")

if __name__ == "__main__":
    pop_history, skill_history, emotional_history, generosity_history = run_comparative_simulation()
    if pop_history:
        plot_history(pop_history, skill_history, emotional_history, generosity_history)
