import random
import numpy as np
import matplotlib.pyplot as plt

# --- シミュレーション基本設定 ---
INITIAL_POPULATION = 100  # 初期個体数
SIMULATION_GENERATIONS = 500  # 世代数
DEATH_AGE = 20  # 最大寿命
BREEDABLE_AGE_MIN = 5  # 繁殖可能年齢（最小）
BREEDABLE_AGE_MAX = 15 # 繁殖可能年齢（最大）
MATE_SELECTION_CANDIDATES = 3 # 配偶者選択時のオス候補数
TOTAL_FOOD_SUPPLY = INITIAL_POPULATION * 5 # 環境が供給する食料の総量

# --- コスト設定 ---
BASE_ENERGY_COST = 1  # 毎世代消費する基礎エネルギー
MALE_COMPETITION_COST = 1 # オスが順位争いで消費する追加エネルギー
FEMALE_BREEDING_COST = 5 # メスが出産・育児で消費するエネルギー

# --- 感情インタラクション設定 ---
HELP_REQUEST_THRESHOLD = 8  # エネルギーがこの値を下回ると助けを求める
EMOTIONAL_SIGNAL_COST = 0.5 # 感情表現のコスト
HELPING_ENERGY_TRANSFER = 4   # 援助で移動するエネルギー
# HELPING_BASE_PROBABILITY = 0.5 # オスが助ける基本確率 (援助性向遺伝子に置き換え)

# --- 評判システム設定 ---
REPUTATION_GAIN = 0.4  # 援助行動で得られる評判ポイント
REPUTATION_DECAY = 0.95 # 毎世代の評判の減衰率
MATE_CHOICE_RANK_WEIGHT = 0.2 # 配偶者選択時の社会順位の重み
MATE_CHOICE_REPUTATION_WEIGHT = 0.8 # 配偶者選択時の評判の重み


# --- エージェント（サル）クラスの定義 ---
class Agent:
    def __init__(self, agent_id, sex, mother=None, father=None):
        self.id = agent_id
        self.sex = sex
        self.age = 0
        self.energy = 10
        self.is_alive = True
        self.mother_id = mother.id if mother else -1
        
        # === 評判 ===
        self.reputation = 0
        self.helpfulness = np.random.rand() if self.sex == 'male' else 0.5 # 創始世代のオスのみランダム、メスは初期値0.5

        # === 遺伝する能力 ===
        if mother and father:
            # 両親の平均値に突然変異を加えて遺伝
            self.strength = np.mean([mother.strength, father.strength]) + (np.random.rand() - 0.5) * 0.1
            self.emotional_expressiveness = np.mean([mother.emotional_expressiveness, father.emotional_expressiveness]) + (np.random.rand() - 0.5) * 0.1
            if self.sex == 'male': # オスのみ援助性向を遺伝
                self.helpfulness = np.mean([mother.helpfulness, father.helpfulness]) + (np.random.rand() - 0.5) * 0.1 # helpfulnessも両親から遺伝
                self.helpfulness = np.clip(self.helpfulness, 0, 1)
            else:
                self.helpfulness = 0.5 # メスは援助性向に選択圧がかからないので中間値
        else:
            # 創始世代はランダム
            self.strength = np.random.rand()
            self.emotional_expressiveness = np.random.rand()
        
        # 値が0-1の範囲に収まるようにクリップ
        self.strength = np.clip(self.strength, 0, 1)
        self.emotional_expressiveness = np.clip(self.emotional_expressiveness, 0, 1)

        # === 社会的な地位 ===
        # 母系社会を反映した「家柄」ランク (メスのみ)
        self.lineage_rank = 0
        if self.sex == 'female':
            if mother:
                # 母親の家柄を少しだけ変動させて受け継ぐ
                self.lineage_rank = mother.lineage_rank + (np.random.rand() - 0.5) * 0.1
                self.lineage_rank = np.clip(self.lineage_rank, 0, 1)
            else:
                self.lineage_rank = np.random.rand() # 創始世代のメス

        # 個体の現在の社会順位（腕力や家柄で毎世代決定される）
        self.current_social_rank = 0

    def aging(self):
        """年齢を1つ加算し、基礎コストを消費し、死亡判定を行う"""
        if not self.is_alive:
            return

        self.age += 1
        self.energy -= BASE_ENERGY_COST
        self.reputation *= REPUTATION_DECAY # 評判の減衰

        if self.age > DEATH_AGE or self.energy <= 0:
            self.is_alive = False

# --- シミュレーションメイン処理 ---
def run_simulation():
    """シミュレーション全体を管理・実行する"""

    def determine_social_rank(agents):
        """各エージェントの社会順位を決定する"""
        for agent in agents:
            if agent.sex == 'male':
                # オスは腕力が順位に直結
                agent.current_social_rank = agent.strength + np.random.rand() * 0.05
                agent.energy -= MALE_COMPETITION_COST
            else:
                # メスは家柄が主で、腕力も少し影響
                agent.current_social_rank = agent.lineage_rank * 0.8 + agent.strength * 0.2 + np.random.rand() * 0.05

    def emotional_interaction(agents):
        """感情表現によるインタラクション"""
        females_needing_help = [p for p in agents if p.sex == 'female' and p.is_alive and p.energy < HELP_REQUEST_THRESHOLD]
        males = [p for p in agents if p.sex == 'male' and p.is_alive and p.energy > HELPING_ENERGY_TRANSFER]

        if not males:
            return

        for female in females_needing_help:
            # 感情表現レベルに応じて、助けを求めるシグナルを発信
            if random.random() < female.emotional_expressiveness:
                female.energy -= EMOTIONAL_SIGNAL_COST
                
                # 近くにいるオスが援助を検討（簡単のためランダムに1匹選ぶ）
                if not males: continue
                helper_male = random.choice(males)

                # オスが助けるかどうかを決定 (援助性向遺伝子に依存)
                if random.random() < helper_male.helpfulness: # HELPING_BASE_PROBABILITY ではなく helpfulness を使用
                    helper_male.energy -= HELPING_ENERGY_TRANSFER
                    female.energy += HELPING_ENERGY_TRANSFER
                    # 援助したオスは評判が上がる (感情表現レベルに応じて増幅)
                    helper_male.reputation += REPUTATION_GAIN * (1 + helper_male.emotional_expressiveness)


    def reproduce(agents, next_id):
        """繁殖処理"""
        newborns = []
        
        breedable_females = [p for p in agents if p.sex == 'female' and p.is_alive and BREEDABLE_AGE_MIN <= p.age <= BREEDABLE_AGE_MAX and p.energy > FEMALE_BREEDING_COST]
        breedable_males = [p for p in agents if p.sex == 'male' and p.is_alive and p.age >= BREEDABLE_AGE_MIN]

        if not breedable_males:
            return [], next_id

        for mother in breedable_females:
            # オス候補をランダムに選出
            candidates = random.sample(breedable_males, min(len(breedable_males), MATE_SELECTION_CANDIDATES))
            if not candidates:
                continue
            
            # 「社会順位」と「評判」を考慮してオスを評価し、パートナーを選ぶ
            father = max(candidates, key=lambda x: MATE_CHOICE_RANK_WEIGHT * x.current_social_rank + MATE_CHOICE_REPUTATION_WEIGHT * x.reputation)

            # 子供を生成
            sex = random.choice(['male', 'female'])
            child = Agent(next_id, sex, mother=mother, father=father)
            newborns.append(child)
            next_id += 1
            
            # 母親はエネルギーを消費
            mother.energy -= FEMALE_BREEDING_COST

        return newborns, next_id
    
    # 1. 初期個体群の生成
    population = [Agent(i, random.choice(['male', 'female'])) for i in range(INITIAL_POPULATION)]
    next_agent_id = INITIAL_POPULATION

    # 結果記録用のリスト
    history = {
        'generation': [],
        'male_avg_emotion': [],
        'female_avg_emotion': [],
        'population_size': [],
                    'male_avg_reputation': [],
                    'male_avg_helpfulness': [] # 新しく追加
                }
    # 2. 世代ループ
    for generation in range(SIMULATION_GENERATIONS):
        if (generation + 1) % 10 == 0:
            current_population_size = len(population)
            print(f"--- Generation {generation+1} (Population: {current_population_size}) ---")

        # エネルギー獲得 (環境収容力)
        current_population = len(population)
        if current_population > 0:
            energy_per_agent = TOTAL_FOOD_SUPPLY / current_population
            for agent in population:
                agent.energy += energy_per_agent

        # 3. 社会順位の決定
        determine_social_rank(population)
        
        # 4. 感情表現とそれによるインタラクション
        emotional_interaction(population)

        # 5. 繁殖
        new_agents, next_agent_id = reproduce(population, next_agent_id)

        # 6. 生存/死亡判定
        for agent in population:
            agent.aging()
        
        # 7. 世代交代
        population = [p for p in population if p.is_alive] + new_agents
        
        # 8. 結果の記録
        male_agents = [p for p in population if p.sex == 'male' and p.is_alive]
        female_agents = [p for p in population if p.sex == 'female' and p.is_alive]
        
        history['generation'].append(generation)
        history['male_avg_emotion'].append(np.mean([p.emotional_expressiveness for p in male_agents]) if male_agents else 0)
        history['female_avg_emotion'].append(np.mean([p.emotional_expressiveness for p in female_agents]) if female_agents else 0)
        history['population_size'].append(len(population))
        history['male_avg_reputation'].append(np.mean([p.reputation for p in male_agents]) if male_agents else 0)
        history['male_avg_helpfulness'].append(np.mean([p.helpfulness for p in male_agents]) if male_agents else 0) # 新しく追加

        if not population:
            print("Population extinct.")
            break

    return history


# --- 結果の可視化 ---
def plot_history(history):
    """シミュレーション結果をグラフに描画する"""
    fig, ax1 = plt.subplots(figsize=(12, 6))

    # 感情レベルのプロット
    ax1.plot(history['generation'], history['male_avg_emotion'], label='Male Avg Emotion', color='blue')
    ax1.plot(history['generation'], history['female_avg_emotion'], label='Female Avg Emotion', color='red')
    ax1.set_xlabel('Generation')
    ax1.set_ylabel('Average Emotional Expressiveness')
    ax1.set_ylim(0, 1)
    ax1.legend(loc='upper left')
    ax1.grid(True)

    # 個体数と評判、援助性向のプロット (右側のY軸)
    ax2 = ax1.twinx()
    ax2.plot(history['generation'], history['population_size'], label='Population Size', color='green', linestyle='--')
    ax2.plot(history['generation'], history['male_avg_reputation'], label='Male Avg Reputation', color='purple', linestyle=':')
    ax2.plot(history['generation'], history['male_avg_helpfulness'], label='Male Avg Helpfulness', color='orange', linestyle='-.') # 新しく追加
    ax2.set_ylabel('Population Size / Reputation / Helpfulness')
    ax2.legend(loc='upper right')

    plt.title('Evolution of Emotion, Reputation, and Helpfulness')
    plt.tight_layout()
    plt.savefig('simulation_history.png')
    plt.close()


# --- メイン実行ブロック ---
if __name__ == '__main__':
    simulation_history = run_simulation()
    plot_history(simulation_history)
    print("Simulation finished. Check 'simulation_history.png' for results.")
