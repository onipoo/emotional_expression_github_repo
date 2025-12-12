
import random
import matplotlib.pyplot as plt
import numpy as np

# --- シミュレーションパラメータ ---
POPULATION_SIZE = 500  # 個体数
GENOME_LENGTH = 10  # 遺伝子の長さ
MUTATION_RATE = 0.02  # 突然変異率
REPRODUCTION_COST = 0.05  # 有性生殖の追加コスト（エネルギー）
ENVIRONMENTAL_CHANGE_RATE = 0.2  # 環境変化の激しさ
NUM_GENERATIONS = 200  # 世代数
INITIAL_SEXUAL_RATIO = 0.0  # 初期個体群における有性生殖の割合

class Agent:
    """
    生物エージェントを表すクラス
    """
    def __init__(self, genome=None, reproduction_strategy=None):
        # ゲノム: 環境への適応度を決める遺伝子情報
        if genome is None:
            self.genome = [random.random() for _ in range(GENOME_LENGTH)]
        else:
            self.genome = genome

        # 生殖戦略: 0 = 無性生殖, 1 = 有性生殖
        if reproduction_strategy is None:
            self.reproduction_strategy = 1 if random.random() < INITIAL_SEXUAL_RATIO else 0
        else:
            self.reproduction_strategy = reproduction_strategy

    def mutate(self):
        """
        ゲノムに突然変異を起こす
        """
        for i in range(GENOME_LENGTH):
            if random.random() < MUTATION_RATE:
                self.genome[i] += random.gauss(0, 0.1) # 平均0, 標準偏差0.1の正規分布に従うノイズを加える
                self.genome[i] = np.clip(self.genome[i], 0, 1) # 0-1の範囲に収める

        # 生殖戦略自体も稀に変化する
        if random.random() < MUTATION_RATE / 10:
            self.reproduction_strategy = 1 - self.reproduction_strategy

    def reproduce_asexually(self):
        """
        無性生殖（クローン）で子孫を一体作る
        """
        child_genome = self.genome[:]
        child = Agent(child_genome, self.reproduction_strategy)
        child.mutate()
        return child

    def reproduce_sexually(self, partner):
        """
        有性生殖（遺伝子組換え）で子孫を一体作る
        """
        # 遺伝子の交叉（クロスオーバー）
        crossover_point = random.randint(1, GENOME_LENGTH - 1)
        child_genome = self.genome[:crossover_point] + partner.genome[crossover_point:]
        child = Agent(child_genome, self.reproduction_strategy)
        child.mutate()
        return child

def calculate_fitness(agent, environment):
    """
    エージェントの適応度を計算する（環境との近さで評価）
    """
    # ゲノムと環境ベクトルとのユークリッド距離で適応度を計算
    distance = np.linalg.norm(np.array(agent.genome) - np.array(environment))
    # 距離が小さいほど適応度が高い
    fitness = np.exp(-distance)
    return fitness

def run_simulation():
    """
    シミュレーション全体を実行する
    """
    # --- 初期化 ---
    # 環境ベクトル
    environment = [random.random() for _ in range(GENOME_LENGTH)]
    # 個体群
    population = [Agent() for _ in range(POPULATION_SIZE)]

    # データ記録用
    sexual_reproduction_ratio_history = []
    average_fitness_history = []

    # --- 世代ループ ---
    for generation in range(NUM_GENERATIONS):
        # 1. 環境を変化させる（赤の女王仮説）
        for i in range(GENOME_LENGTH):
            if random.random() < ENVIRONMENTAL_CHANGE_RATE:
                environment[i] += random.gauss(0, 0.1)
                environment[i] = np.clip(environment[i], 0, 1)

        # 2. 各個体の適応度を計算
        fitness_scores = []
        for agent in population:
            fitness = calculate_fitness(agent, environment)
            # 有性生殖の場合、パートナーを探すコストを適応度に反映
            if agent.reproduction_strategy == 1:
                fitness -= REPRODUCTION_COST
            fitness_scores.append(max(0, fitness)) # 適応度は0以上

        total_fitness = sum(fitness_scores)
        if total_fitness == 0: # 全員の適応度が0になった場合
            print(f"Generation {generation}: Population collapsed.")
            break

        # 3. 次世代の個体群を生成
        new_population = []
        
        # 適応度に基づいて親を選択し、子を生成
        # 適応度が高い個体ほど多くの子孫を残す可能性が高い（ルーレット選択）
        reproduction_probabilities = [f / total_fitness for f in fitness_scores]

        while len(new_population) < POPULATION_SIZE:
            # 親を選択
            parent1 = random.choices(population, weights=reproduction_probabilities)[0]

            if parent1.reproduction_strategy == 0: # 無性生殖
                child = parent1.reproduce_asexually()
                new_population.append(child)
            else: # 有性生殖
                # パートナーも同様に選択
                sexual_partners = [p for p, prob in zip(population, reproduction_probabilities) if p.reproduction_strategy == 1 and prob > 0]
                if len(sexual_partners) > 1:
                    # パートナーの選択確率は、有性生殖者の中での適応度で重み付け
                    partner_weights = [prob for p, prob in zip(population, reproduction_probabilities) if p in sexual_partners]
                    total_partner_weight = sum(partner_weights)
                    if total_partner_weight > 0:
                        normalized_partner_weights = [w / total_partner_weight for w in partner_weights]
                        parent2 = random.choices(sexual_partners, weights=normalized_partner_weights)[0]
                        child = parent1.reproduce_sexually(parent2)
                        new_population.append(child)
                    else:
                        continue # 適切なパートナーが見つからない
                else: # パートナーが見つからない場合は繁殖失敗
                    continue
        
        population = new_population

        # 4. データを記録
        sexual_count = sum(1 for agent in population if agent.reproduction_strategy == 1)
        sexual_reproduction_ratio_history.append(sexual_count / POPULATION_SIZE)
        
        current_avg_fitness = sum(calculate_fitness(agent, environment) for agent in population) / POPULATION_SIZE
        average_fitness_history.append(current_avg_fitness)

        # 進捗表示
        if (generation + 1) % 10 == 0:
            print(f"Generation {generation + 1}/{NUM_GENERATIONS} - Sexual Ratio: {sexual_count / POPULATION_SIZE:.2f}, Avg Fitness: {current_avg_fitness:.3f}")

    return sexual_reproduction_ratio_history, average_fitness_history

def plot_results(sexual_ratio, avg_fitness):
    """
    結果をグラフにプロットする
    """
    fig, ax1 = plt.subplots(figsize=(12, 6))

    # グラフ1: 有性生殖の割合
    ax1.set_xlabel("Generation")
    ax1.set_ylabel("Proportion of Sexual Reproduction", color="blue")
    ax1.plot(sexual_ratio, color="blue", label="Sexual Reproduction Ratio")
    ax1.tick_params(axis="y", labelcolor="blue")
    ax1.set_ylim(0, 1)

    # グラフ2: 平均適応度（Y軸を共有）
    ax2 = ax1.twinx()
    ax2.set_ylabel("Average Population Fitness", color="green")
    ax2.plot(avg_fitness, color="green", linestyle="--", label="Average Fitness")
    ax2.tick_params(axis="y", labelcolor="green")
    
    fig.suptitle("Evolution of Sexual Reproduction")
    fig.tight_layout()
    plt.savefig("evolution_of_sex_simulation.png")
    plt.show()


if __name__ == "__main__":
    sexual_ratio_history, avg_fitness_history = run_simulation()
    plot_results(sexual_ratio_history, avg_fitness_history)
